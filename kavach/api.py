"""APK Kavach web API.   python run.py  ->  http://127.0.0.1:8300"""
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote, urlparse

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from kavach import db, intel
from kavach.apk import MAX_APK, ApkError
from kavach.scanner import scan_bytes

ROOT = Path(__file__).resolve().parent.parent
WEB, SAMPLES, MODELS = ROOT / "web", ROOT / "samples", ROOT / "models"
COOKIE = "kv_session"
LANGS = ("en", "hi", "mr")

app = FastAPI(title="APK Kavach", docs_url="/api/docs", openapi_url="/api/openapi.json")
db.init()


# ------------------------------------------------------------------ auth
def _hash(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return f"{salt}${hashlib.pbkdf2_hmac('sha256', pw.encode(), salt.encode(), 200_000).hex()}"


def _check(pw, stored):
    salt, _ = stored.split("$", 1)
    return hmac.compare_digest(_hash(pw, salt), stored)


def user(request: Request):
    tok = request.cookies.get(COOKIE) or request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    if tok:
        with db.conn() as c:
            r = c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?", (tok,)).fetchone()
            if r:
                return dict(r)
    raise HTTPException(401, "Please sign in")


def _session(resp, uid):
    tok = secrets.token_urlsafe(32)
    with db.conn() as c:
        c.execute("INSERT INTO sessions VALUES(?,?,?)", (tok, uid, time.time()))
    resp.set_cookie(COOKIE, tok, httponly=True, samesite="lax", max_age=30 * 86400)
    return tok


def _public(u):
    return {k: u[k] for k in ("id", "name", "email", "phone", "lang", "demo")}


EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Signup(BaseModel):
    name: str
    email: str
    password: str
    phone: str = ""
    lang: str = "en"


class Login(BaseModel):
    email: str
    password: str


@app.post("/api/auth/signup")
def signup(b: Signup):
    name, email = b.name.strip(), b.email.strip().lower()
    if len(name) < 2:
        raise HTTPException(422, "Enter your name")
    if not EMAIL.match(email):
        raise HTTPException(422, "Enter a valid email")
    if len(b.password) < 8 or not re.search(r"\d", b.password) or not re.search(r"[A-Za-z]", b.password):
        raise HTTPException(422, "Password needs 8+ characters with letters and numbers")
    phone = re.sub(r"\D", "", b.phone)[-10:]
    if b.phone and len(phone) != 10:
        raise HTTPException(422, "Phone must be a 10-digit mobile number")
    with db.conn() as c:
        if c.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            raise HTTPException(409, "An account with this email already exists")
        uid = c.execute("INSERT INTO users(name,email,phone,pw,lang,created) VALUES(?,?,?,?,?,?)",
                        (name, email, phone, _hash(b.password), b.lang if b.lang in LANGS else "en", time.time())).lastrowid
    resp = JSONResponse({"ok": True})
    _session(resp, uid)
    return resp


@app.post("/api/auth/login")
def login(b: Login):
    with db.conn() as c:
        u = c.execute("SELECT * FROM users WHERE email=?", (b.email.strip().lower(),)).fetchone()
    if not u or not _check(b.password, u["pw"]):
        raise HTTPException(401, "Wrong email or password")
    resp = JSONResponse({"ok": True, "user": _public(dict(u))})
    _session(resp, u["id"])
    return resp


@app.post("/api/auth/logout")
def logout(request: Request):
    tok = request.cookies.get(COOKIE)
    with db.conn() as c:
        c.execute("DELETE FROM sessions WHERE token=?", (tok,))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(COOKIE)
    return resp


@app.get("/api/me")
def me(u=Depends(user)):
    return _public(u)


class Profile(BaseModel):
    name: str | None = None
    phone: str | None = None
    lang: str | None = None


@app.patch("/api/me")
def update_me(b: Profile, u=Depends(user)):
    name = (b.name or u["name"]).strip()
    phone = u["phone"] if b.phone is None else re.sub(r"\D", "", b.phone)[-10:]
    lang = b.lang if b.lang in LANGS else u["lang"]
    if len(name) < 2:
        raise HTTPException(422, "Enter your name")
    if phone and len(phone) != 10:
        raise HTTPException(422, "Phone must be a 10-digit mobile number")
    with db.conn() as c:
        c.execute("UPDATE users SET name=?, phone=?, lang=? WHERE id=?", (name, phone, lang, u["id"]))
    return {**_public(u), "name": name, "phone": phone, "lang": lang}


# ------------------------------------------------------------------ scanning
def _known_bad(sha):
    with db.conn() as c:
        r = c.execute("SELECT reason, reports FROM blocklist WHERE sha256=?", (sha,)).fetchone()
    return f"{r['reason']} ({r['reports']} report{'s' if r['reports'] != 1 else ''})" if r else None


def _hosts(report):
    hs = set()
    for u in report["iocs"]["urls"]:
        h = urlparse(u).hostname or ""
        if h and h not in ("api.telegram.org", "schemas.android.com", "www.w3.org"):
            hs.add(h)
    return sorted(hs)


def _store(uid, report, source, created=None):
    cert = report["certs"][0]["sha256"] if report["certs"] else ""
    with db.conn() as c:
        sid = c.execute("INSERT INTO scans(user_id,created,filename,source,sha256,label,package,verdict,score,cert,tg,hosts,report) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (uid, created or time.time(), report["file"]["name"], source, report["file"]["sha256"], report["app"]["label"],
                         report["app"]["package"], report["verdict"], report["score"], cert, json.dumps(report["iocs"]["telegram_token_hashes"]),
                         json.dumps(_hosts(report)), json.dumps(report))).lastrowid
    return sid


def scan_and_store(uid, data, filename, source, created=None):
    try:
        rep = scan_bytes(data, filename, _known_bad)
    except ApkError as e:
        raise HTTPException(422, str(e))
    except Exception:
        raise HTTPException(422, "This file could not be read as an Android app (APK)")
    rep["intel"] = intel.lookup(rep["file"]["sha256"]) if source != "seed" else {"enabled": [], "hits": []}
    return _store(uid, rep, source, created)


@app.post("/api/scan")
async def scan_upload(file: UploadFile = File(...), u=Depends(user)):
    data = await file.read(MAX_APK + 1)
    if not data:
        raise HTTPException(422, "The file is empty")
    if len(data) > MAX_APK:
        raise HTTPException(413, "The file is larger than 80 MB")
    name = Path(file.filename or "shared.apk").name[:120]
    return {"id": scan_and_store(u["id"], data, name, "upload")}


@app.get("/api/samples")
def samples():
    return [{"name": p.name, "size": p.stat().st_size} for p in sorted(SAMPLES.glob("*.apk"))]


@app.post("/api/scan/sample/{name}")
def scan_sample(name: str, u=Depends(user)):
    p = SAMPLES / Path(name).name
    if p.suffix != ".apk" or not p.exists():
        raise HTTPException(404, "No such sample")
    return {"id": scan_and_store(u["id"], p.read_bytes(), p.name, "sample")}


@app.get("/samples/{name}")
def sample_file(name: str):
    p = SAMPLES / Path(name).name
    if p.suffix != ".apk" or not p.exists():
        raise HTTPException(404, "No such sample")
    return FileResponse(p, media_type="application/vnd.android.package-archive", filename=p.name)


def _seen(sha):
    with db.conn() as c:
        return c.execute("SELECT COUNT(DISTINCT user_id) FROM scans WHERE sha256=?", (sha,)).fetchone()[0]


def _row(r, full=False):
    d = {k: r[k] for k in ("id", "created", "filename", "source", "sha256", "label", "package", "verdict", "score", "status")}
    if full:
        d["report"] = json.loads(r["report"])
        d["seen_by"] = _seen(r["sha256"])
        with db.conn() as c:
            d["actions"] = [dict(a) for a in c.execute("SELECT action, detail, created FROM actions WHERE scan_id=? ORDER BY created", (r["id"],))]
    return d


@app.get("/api/scans")
def list_scans(verdict: str = "", q: str = "", u=Depends(user)):
    sql, args = "SELECT * FROM scans WHERE user_id=?", [u["id"]]
    if verdict in ("dangerous", "suspicious", "low"):
        sql += " AND verdict=?"; args.append(verdict)
    if q.strip():
        sql += " AND (filename LIKE ? OR label LIKE ? OR package LIKE ? OR sha256 LIKE ?)"
        args += [f"%{q.strip()}%"] * 4
    with db.conn() as c:
        return [_row(r) for r in c.execute(sql + " ORDER BY created DESC LIMIT 500", args)]


def _own(sid, u):
    with db.conn() as c:
        r = c.execute("SELECT * FROM scans WHERE id=? AND user_id=?", (sid, u["id"])).fetchone()
    if not r:
        raise HTTPException(404, "Scan not found")
    return r


@app.get("/api/scans/{sid}")
def get_scan(sid: int, u=Depends(user)):
    return _row(_own(sid, u), full=True)


@app.delete("/api/scans/{sid}")
def delete_scan(sid: int, u=Depends(user)):
    _own(sid, u)
    with db.conn() as c:
        c.execute("DELETE FROM actions WHERE scan_id=?", (sid,))
        c.execute("DELETE FROM scans WHERE id=?", (sid,))
    return {"ok": True}


ACTIONS = {"deleted_file": "Deleted the file from the phone", "reported_1930": "Reported to 1930 / cybercrime.gov.in",
           "warned_sender": "Warned the sender", "alerted_family": "Alerted family", "marked_safe": "Marked as trusted by me"}


class Act(BaseModel):
    action: str
    detail: str = ""


@app.post("/api/scans/{sid}/actions")
def add_action(sid: int, b: Act, u=Depends(user)):
    r = _own(sid, u)
    if b.action not in ACTIONS:
        raise HTTPException(422, "Unknown action")
    if b.action == "marked_safe" and r["verdict"] == "dangerous":
        raise HTTPException(422, "A dangerous file cannot be marked as trusted")
    with db.conn() as c:
        c.execute("INSERT INTO actions(scan_id,user_id,created,action,detail) VALUES(?,?,?,?,?)", (sid, u["id"], time.time(), b.action, b.detail[:200]))
        status = {"deleted_file": "deleted", "reported_1930": "reported", "marked_safe": "trusted"}.get(b.action)
        if status:
            c.execute("UPDATE scans SET status=? WHERE id=?", (status, sid))
        if b.action == "reported_1930" and r["verdict"] in ("dangerous", "suspicious"):
            c.execute("INSERT INTO blocklist(sha256,reason,created) VALUES(?,?,?) ON CONFLICT(sha256) DO UPDATE SET reports=reports+1",
                      (r["sha256"], "Reported by APK Kavach users", time.time()))
    return _row(_own(sid, u), full=True)


# ------------------------------------------------------------------ messages and evidence
MSG = {
    "sender": {
        "en": "Hi {who}, the file \"{file}\" you sent me on WhatsApp is a dangerous app (APK Kavach: {verdict}, risk {score}/100). "
              "Your WhatsApp may be hacked and sending it to everyone. Please: 1) do not open it, 2) log out of WhatsApp Web devices, "
              "3) turn on two-step verification, 4) call 1930 if money is lost.",
        "hi": "नमस्ते {who}, आपने WhatsApp पर जो फ़ाइल \"{file}\" भेजी है वह ख़तरनाक ऐप है (APK Kavach: {verdict}, जोखिम {score}/100)। "
              "शायद आपका WhatsApp हैक होकर सबको यह भेज रहा है। कृपया: 1) इसे न खोलें, 2) WhatsApp Web के सभी डिवाइस से लॉग आउट करें, "
              "3) टू-स्टेप वेरिफ़िकेशन चालू करें, 4) पैसे गए हों तो 1930 पर कॉल करें।",
        "mr": "नमस्कार {who}, तुम्ही WhatsApp वर पाठवलेली \"{file}\" फाइल धोकादायक ॲप आहे (APK Kavach: {verdict}, धोका {score}/100). "
              "कदाचित तुमचे WhatsApp हॅक होऊन सर्वांना हे पाठवत आहे. कृपया: 1) ती उघडू नका, 2) WhatsApp Web च्या सर्व डिव्हाइसवरून लॉग आउट करा, "
              "3) टू-स्टेप व्हेरिफिकेशन चालू करा, 4) पैसे गेले असल्यास 1930 वर कॉल करा.",
    },
    "family": {
        "en": "Family alert from {me}: a fake app named \"{label}\" is going around on WhatsApp (file \"{file}\"). It {reason}. "
              "If you get it, do NOT install it. Real bank and government apps only come from the Play Store. Fraud helpline: 1930.",
        "hi": "{me} की ओर से परिवार को सूचना: WhatsApp पर \"{label}\" नाम का नकली ऐप घूम रहा है (फ़ाइल \"{file}\")। यह {reason}। "
              "अगर आपको मिले तो इंस्टॉल न करें। असली बैंक और सरकारी ऐप सिर्फ़ Play Store से आते हैं। धोखाधड़ी हेल्पलाइन: 1930।",
        "mr": "{me} कडून कुटुंबासाठी सूचना: WhatsApp वर \"{label}\" नावाचे बनावट ॲप फिरत आहे (फाइल \"{file}\"). हे {reason}. "
              "तुम्हाला आले तर इन्स्टॉल करू नका. खरी बँक व सरकारी ॲप्स फक्त Play Store वरून येतात. फसवणूक हेल्पलाइन: 1930.",
    },
}
VERDICT_WORD = {"en": {"dangerous": "DANGEROUS", "suspicious": "SUSPICIOUS", "low": "LOW RISK"},
                "hi": {"dangerous": "ख़तरनाक", "suspicious": "संदिग्ध", "low": "कम जोखिम"},
                "mr": {"dangerous": "धोकादायक", "suspicious": "संशयास्पद", "low": "कमी धोका"}}


@app.get("/api/scans/{sid}/message")
def message(sid: int, to: str = "family", lang: str = "", who: str = "", u=Depends(user)):
    r = _own(sid, u)
    rep = json.loads(r["report"])
    lang = lang if lang in LANGS else u["lang"]
    if to not in MSG:
        raise HTTPException(422, "to must be sender or family")
    top = rep["findings"][0]["title"][lang].lower() if rep["findings"] else ""
    reason = top if lang != "en" else (top[0].lower() + top[1:] if top else "asks for risky permissions")
    text = MSG[to][lang].format(who=who.strip()[:40] or {"en": "there", "hi": "जी", "mr": "जी"}[lang], file=r["filename"], verdict=VERDICT_WORD[lang][r["verdict"]],
                                score=r["score"], me=u["name"], label=r["label"], reason=reason or "—")
    links = []
    if to == "family":
        with db.conn() as c:
            for f in c.execute("SELECT name, phone, relation FROM family WHERE user_id=? ORDER BY id", (u["id"],)):
                links.append({"name": f["name"], "relation": f["relation"], "url": f"https://wa.me/91{f['phone']}?text={quote(text)}"})
    return {"text": text, "share_url": f"https://wa.me/?text={quote(text)}", "links": links, "lang": lang}


def _evidence(r, u):
    rep = json.loads(r["report"])
    return {"generated_by": "APK Kavach (static analysis; the app was never installed or run)",
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "reported_by": {"name": u["name"], "phone": u["phone"]},
            "file": rep["file"], "app": rep["app"], "verdict": rep["verdict"], "risk_score": rep["score"],
            "signing_certificates": [{k: c[k] for k in ("subject_text", "sha256", "not_before", "not_after")} for c in rep["certs"]],
            "indicators": {"telegram_bot_tokens_masked": rep["iocs"]["telegram_tokens"], "urls": rep["iocs"]["urls"],
                           "ip_urls": rep["iocs"]["ip_urls"], "upi_ids": rep["iocs"]["upi_ids"]},
            "findings": [{"title": f["title"]["en"], "evidence": f["evidence"]} for f in rep["findings"]],
            "permissions": [p["full"] for p in rep["permissions"]],
            "where_to_report": ["Call 1930 (National Cyber Crime Helpline)", "https://cybercrime.gov.in", "Chakshu on https://sancharsaathi.gov.in"]}


@app.get("/api/scans/{sid}/evidence.json")
def evidence_json(sid: int, u=Depends(user)):
    r = _own(sid, u)
    return Response(json.dumps(_evidence(r, u), indent=2, ensure_ascii=False), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="kavach-evidence-{r["sha256"][:12]}.json"'})


@app.get("/api/scans/{sid}/evidence.txt")
def evidence_txt(sid: int, u=Depends(user)):
    r = _own(sid, u)
    e = _evidence(r, u)
    L = ["APK KAVACH - EVIDENCE FOR CYBER CRIME COMPLAINT", "=" * 52, f"Generated: {e['generated_at']}  ({e['generated_by']})",
         f"Reported by: {e['reported_by']['name']}  {e['reported_by']['phone']}", "",
         f"File name : {e['file']['name']}", f"SHA-256   : {e['file']['sha256']}", f"MD5       : {e['file']['md5']}", f"Size      : {e['file']['size']} bytes",
         f"App name  : {e['app']['label']}", f"Package   : {e['app']['package']}", f"Verdict   : {e['verdict'].upper()}  (risk {e['risk_score']}/100)", "",
         "Signing certificate(s):"] + [f"  - {c['subject_text']}  sha256 {c['sha256']}" for c in e["signing_certificates"]] + ["", "Indicators found inside the app:"]
    for k, v in e["indicators"].items():
        for x in v:
            L.append(f"  - {k}: {x}")
    L += ["", "Why it is dangerous:"] + [f"  - {f['title']}: {', '.join(map(str, f['evidence']))}" for f in e["findings"]]
    L += ["", "Requested permissions:"] + [f"  - {p}" for p in e["permissions"]] + ["", "Report at:"] + [f"  - {w}" for w in e["where_to_report"]]
    return PlainTextResponse("\n".join(L), headers={"Content-Disposition": f'attachment; filename="kavach-evidence-{r["sha256"][:12]}.txt"'})


# ------------------------------------------------------------------ family
class Member(BaseModel):
    name: str
    phone: str
    relation: str = ""


@app.get("/api/family")
def family(u=Depends(user)):
    with db.conn() as c:
        return [dict(r) for r in c.execute("SELECT id, name, phone, relation FROM family WHERE user_id=? ORDER BY id", (u["id"],))]


@app.post("/api/family")
def add_family(b: Member, u=Depends(user)):
    phone = re.sub(r"\D", "", b.phone)[-10:]
    if len(b.name.strip()) < 2:
        raise HTTPException(422, "Enter a name")
    if len(phone) != 10 or phone[0] not in "6789":
        raise HTTPException(422, "Enter a valid 10-digit Indian mobile number")
    with db.conn() as c:
        if c.execute("SELECT COUNT(*) FROM family WHERE user_id=?", (u["id"],)).fetchone()[0] >= 20:
            raise HTTPException(422, "You can add up to 20 family members")
        if c.execute("SELECT 1 FROM family WHERE user_id=? AND phone=?", (u["id"], phone)).fetchone():
            raise HTTPException(409, "This number is already in your family list")
        fid = c.execute("INSERT INTO family(user_id,name,phone,relation,created) VALUES(?,?,?,?,?)",
                        (u["id"], b.name.strip()[:40], phone, b.relation.strip()[:30], time.time())).lastrowid
    return {"id": fid, "name": b.name.strip()[:40], "phone": phone, "relation": b.relation.strip()[:30]}


@app.delete("/api/family/{fid}")
def del_family(fid: int, u=Depends(user)):
    with db.conn() as c:
        n = c.execute("DELETE FROM family WHERE id=? AND user_id=?", (fid, u["id"])).rowcount
    if not n:
        raise HTTPException(404, "Not found")
    return {"ok": True}


# ------------------------------------------------------------------ dashboard, campaigns, model
@app.get("/api/dashboard")
def dashboard(u=Depends(user)):
    now = time.time()
    with db.conn() as c:
        rows = [dict(r) for r in c.execute("SELECT id, created, verdict, score, label, filename, status, report FROM scans WHERE user_id=? ORDER BY created DESC", (u["id"],))]
        fam = c.execute("SELECT COUNT(*) FROM family WHERE user_id=?", (u["id"],)).fetchone()[0]
        acts = Counter(a["action"] for a in c.execute("SELECT action FROM actions WHERE user_id=?", (u["id"],)))
    days = []
    for i in range(13, -1, -1):
        t0 = time.mktime(time.localtime(now - i * 86400)[:3] + (0, 0, 0, 0, 0, -1))
        day = [r for r in rows if t0 <= r["created"] < t0 + 86400]
        days.append({"date": time.strftime("%d %b", time.localtime(t0)), **{v: sum(r["verdict"] == v for r in day) for v in ("dangerous", "suspicious", "low")}})
    tricks = Counter()
    for r in rows:
        for f in json.loads(r["report"])["findings"]:
            tricks[f["title"]["en"]] += 1
    return {"kpi": {"scans": len(rows), "dangerous": sum(r["verdict"] == "dangerous" for r in rows),
                    "suspicious": sum(r["verdict"] == "suspicious" for r in rows), "family": fam,
                    "reported": acts["reported_1930"], "warned": acts["warned_sender"] + acts["alerted_family"],
                    "campaigns": len([c for c in campaigns(u) if any(m["mine"] for m in c["members"])])},
            "days": days, "tricks": tricks.most_common(6),
            "recent": [{k: r[k] for k in ("id", "created", "verdict", "score", "label", "filename", "status")} for r in rows[:6]]}


def _campaigns(uid):
    with db.conn() as c:
        rows = [dict(r) for r in c.execute("SELECT id, user_id, created, filename, label, package, verdict, cert, tg, hosts, sha256 FROM scans "
                                           "WHERE verdict IN ('dangerous','suspicious')")]
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    by = defaultdict(list)
    for i, r in enumerate(rows):
        keys = [("sha", r["sha256"])] + [("tg", t) for t in json.loads(r["tg"])] + [("host", h) for h in json.loads(r["hosts"])]
        if r["cert"]:
            keys.append(("cert", r["cert"]))
        for k in keys:
            by[k].append(i)
    for idx in by.values():
        for j in idx[1:]:
            parent[find(j)] = find(idx[0])
    groups, links = defaultdict(list), defaultdict(set)
    for i, r in enumerate(rows):
        groups[find(i)].append(r)
    names = {"tg": "same Telegram bot", "cert": "same signing key", "host": "same server", "sha": "same file"}
    for k, idx in by.items():
        if len(idx) > 1:
            links[find(idx[0])].add(names[k[0]])
    out = []
    for root, g in groups.items():
        labels = Counter(r["label"] for r in g)
        cid = hashlib.sha1(min(r["sha256"] for r in g).encode()).hexdigest()[:6].upper()
        out.append({"id": f"KV-{cid}", "name": labels.most_common(1)[0][0], "lures": sorted(labels), "files": len({r["sha256"] for r in g}),
                    "reports": len(g), "people": len({r["user_id"] for r in g}), "first_seen": min(r["created"] for r in g),
                    "last_seen": max(r["created"] for r in g), "links": sorted(links[root]) or ["single report"],
                    "worst": "dangerous" if any(r["verdict"] == "dangerous" for r in g) else "suspicious",
                    "members": [{"label": r["label"], "file": r["filename"], "sha": r["sha256"][:12], "mine": r["user_id"] == uid,
                                 "scan_id": r["id"] if r["user_id"] == uid else None} for r in sorted(g, key=lambda x: x["created"])]})
    return sorted(out, key=lambda x: (-x["files"], -x["people"], -x["last_seen"]))


def campaigns(u):
    return _campaigns(u["id"])


@app.get("/api/campaigns")
def campaigns_api(u=Depends(user)):
    return campaigns(u)


@app.get("/api/model")
def model_metrics():
    p = MODELS / "metrics.json"
    if not p.exists():
        raise HTTPException(404, "Model not trained yet: run python -m kavach.train")
    m = json.loads(p.read_text())
    m.pop("mlp_history_full", None)
    return m


@app.get("/api/health")
def health():
    return {"ok": True, "model": (MODELS / "permission_model.joblib").exists(),
            "intel": [k for k in ("MALWAREBAZAAR_KEY", "VIRUSTOTAL_KEY") if os.environ.get(k)]}


@app.post("/api/demo/reset")
def demo_reset(u=Depends(user)):
    if not u["demo"]:
        raise HTTPException(403, "Only the demo account can be reset")
    from kavach import seed
    seed.reset_demo()
    return {"ok": True}


# ------------------------------------------------------------------ PWA share target and pages
@app.post("/share")
async def share_target(request: Request, apk: UploadFile = File(None), title: str = Form(""), text: str = Form("")):
    try:
        u = user(request)
    except HTTPException:
        return RedirectResponse("/app#/login?next=scan", status_code=303)
    if not apk:
        return RedirectResponse("/app#/scan", status_code=303)
    data = await apk.read(MAX_APK + 1)
    try:
        sid = scan_and_store(u["id"], data, Path(apk.filename or "shared.apk").name[:120], "share")
    except HTTPException as e:
        return RedirectResponse(f"/app#/scan?error={quote(str(e.detail))}", status_code=303)
    return RedirectResponse(f"/app#/report/{sid}", status_code=303)


@app.exception_handler(HTTPException)
async def http_err(_req, exc):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


@app.get("/app")
def app_page():
    return FileResponse(WEB / "app.html")


@app.get("/")
def landing():
    return FileResponse(WEB / "index.html")


@app.get("/models/{name}")
def model_chart(name: str):
    p = MODELS / Path(name).name
    if p.suffix != ".png" or not p.exists():
        raise HTTPException(404, "Not found")
    return FileResponse(p)


app.mount("/", StaticFiles(directory=WEB), name="web")
