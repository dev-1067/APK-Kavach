"""Demo data: a demo account and a few community accounts whose scans of the inert sample APKs are
spread over the last two weeks, so the dashboard and campaign views have something to show.
Everything created here is labelled demo data; the scans are real scans of the sample files."""
import time
from pathlib import Path

from kavach import db

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
DEMO = {"name": "Riya Mehta", "email": "demo@kavach.app", "password": "Kavach@2026", "phone": "9000000001"}
COMMUNITY = [("Community member A", "a@community.kavach.app"), ("Community member B", "b@community.kavach.app"),
             ("Community member C", "c@community.kavach.app")]
DAY = 86400

# (sample, days ago, actions) for the demo user
DEMO_SCANS = [("pocket_calculator.apk", 12, []), ("wedding_invitation.apk", 9, ["deleted_file", "reported_1930", "warned_sender"]),
              ("daily_notes.apk", 8, []), ("electricity_bill.apk", 6, ["deleted_file"]), ("family_photos.apk", 4, []),
              ("rto_echallan.apk", 2, ["deleted_file", "alerted_family"])]
COMMUNITY_SCANS = {0: [("wedding_invitation.apk", 11), ("sbi_kyc_update.apk", 5)], 1: [("pm_kisan_status.apk", 7), ("wedding_invitation.apk", 3)],
                   2: [("rto_echallan.apk", 6), ("pm_kisan_status.apk", 1)]}


def _user(c, name, email, pw, phone="", demo=0):
    from kavach.api import _hash
    r = c.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    if r:
        return r["id"]
    return c.execute("INSERT INTO users(name,email,phone,pw,lang,created,demo) VALUES(?,?,?,?,?,?,?)",
                     (name, email, phone, _hash(pw), "en", time.time() - 20 * DAY, demo)).lastrowid


def _wipe(c, uid):
    ids = [r["id"] for r in c.execute("SELECT id FROM scans WHERE user_id=?", (uid,))]
    for sid in ids:
        c.execute("DELETE FROM actions WHERE scan_id=?", (sid,))
    c.execute("DELETE FROM scans WHERE user_id=?", (uid,))
    c.execute("DELETE FROM family WHERE user_id=?", (uid,))


def reset_demo():
    from kavach.api import scan_and_store
    now = time.time()
    with db.conn() as c:
        uid = _user(c, DEMO["name"], DEMO["email"], DEMO["password"], DEMO["phone"], demo=1)
        c.execute("UPDATE users SET name=?, phone=?, lang='en' WHERE id=?", (DEMO["name"], DEMO["phone"], uid))
        _wipe(c, uid)
        c.execute("DELETE FROM blocklist")
        for rel, name, phone in (("Mother", "Aai", "9000000002"), ("Father", "Baba", "9000000003"), ("Grandfather", "Ajoba", "9000000004")):
            c.execute("INSERT INTO family(user_id,name,phone,relation,created) VALUES(?,?,?,?,?)", (uid, name, phone, rel, now))
        cids = []
        for i, (n, e) in enumerate(COMMUNITY):
            cid = _user(c, n, e, "community-" + str(i) + "x9")
            _wipe(c, cid)
            cids.append(cid)
    for i, rows in COMMUNITY_SCANS.items():
        for name, ago in rows:
            scan_and_store(cids[i], (SAMPLES / name).read_bytes(), name, "seed", now - ago * DAY - 3600 * (i + 2))
    for name, ago, acts in DEMO_SCANS:
        sid = scan_and_store(uid, (SAMPLES / name).read_bytes(), name, "seed", now - ago * DAY - 5400)
        with db.conn() as c:
            for k, a in enumerate(acts):
                c.execute("INSERT INTO actions(scan_id,user_id,created,action,detail) VALUES(?,?,?,?,?)", (sid, uid, now - ago * DAY + 60 * (k + 1), a, ""))
                st = {"deleted_file": "deleted", "reported_1930": "reported"}.get(a)
                if st:
                    c.execute("UPDATE scans SET status=? WHERE id=?", (st, sid))
                if a == "reported_1930":
                    sha = c.execute("SELECT sha256 FROM scans WHERE id=?", (sid,)).fetchone()[0]
                    c.execute("INSERT OR IGNORE INTO blocklist(sha256,reason,created) VALUES(?,?,?)", (sha, "Reported by APK Kavach users", now))
    return uid


if __name__ == "__main__":
    db.init()
    print("demo user id", reset_demo())
