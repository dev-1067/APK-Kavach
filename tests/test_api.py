"""API tests on a temporary database.   pytest -q"""
import os
import tempfile
from pathlib import Path

import pytest

os.environ["KAVACH_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
from fastapi.testclient import TestClient  # noqa: E402

from kavach import api, db, seed  # noqa: E402

S = Path(__file__).resolve().parent.parent / "samples"


@pytest.fixture(autouse=True)
def fresh():
    with db.conn() as c:
        for tb in ("sessions", "actions", "scans", "family", "blocklist", "users"):
            c.execute(f"DELETE FROM {tb}")
    seed.reset_demo()
    yield


def client(email="demo@kavach.app", pw="Kavach@2026"):
    c = TestClient(api.app)
    assert c.post("/api/auth/login", json={"email": email, "password": pw}).status_code == 200
    return c


def new_user(email="new@user.in"):
    c = TestClient(api.app)
    r = c.post("/api/auth/signup", json={"name": "New User", "email": email, "password": "secret123", "phone": "9876543210", "lang": "hi"})
    assert r.status_code == 200, r.text
    return c


def test_health_and_auth_required():
    c = TestClient(api.app)
    assert c.get("/api/health").json()["model"] is True
    for path in ("/api/me", "/api/scans", "/api/dashboard", "/api/campaigns", "/api/family"):
        assert c.get(path).status_code == 401


def test_signup_validation_and_duplicate():
    c = TestClient(api.app)
    bad = [({"name": "A", "email": "a@b.in", "password": "secret123"}, "name"), ({"name": "Ab", "email": "nope", "password": "secret123"}, "email"),
           ({"name": "Ab", "email": "a@b.in", "password": "short1"}, "Password"), ({"name": "Ab", "email": "a@b.in", "password": "secret123", "phone": "123"}, "Phone")]
    for body, word in bad:
        r = c.post("/api/auth/signup", json=body)
        assert r.status_code == 422 and word in r.json()["detail"]
    new_user()
    assert TestClient(api.app).post("/api/auth/signup", json={"name": "X Y", "email": "NEW@user.in", "password": "secret123"}).status_code == 409


def test_login_wrong_password_and_logout():
    c = TestClient(api.app)
    assert c.post("/api/auth/login", json={"email": "demo@kavach.app", "password": "nope"}).status_code == 401
    c = client()
    assert c.get("/api/me").json()["demo"] == 1
    c.post("/api/auth/logout")
    assert c.get("/api/me").status_code == 401


def test_upload_scan_and_report():
    c = new_user()
    r = c.post("/api/scan", files={"file": ("Wedding_Card.apk", (S / "wedding_invitation.apk").read_bytes())})
    sid = r.json()["id"]
    s = c.get(f"/api/scans/{sid}").json()
    assert s["verdict"] == "dangerous" and s["filename"] == "Wedding_Card.apk" and s["seen_by"] >= 2
    assert c.get("/api/scans?verdict=dangerous").json()[0]["id"] == sid
    assert c.get("/api/scans?q=Wedding").json() and not c.get("/api/scans?q=zzzz").json()


def test_bad_uploads():
    c = new_user()
    assert c.post("/api/scan", files={"file": ("x.apk", b"not a zip")}).status_code == 422
    assert c.post("/api/scan", files={"file": ("x.apk", b"")}).status_code == 422
    assert c.post("/api/scan/sample/../../run.py").status_code in (404, 405)
    assert c.post("/api/scan/sample/nope.apk").status_code == 404


def test_users_cannot_see_each_others_scans():
    a = client()
    sid = a.get("/api/scans").json()[0]["id"]
    b = new_user()
    assert b.get(f"/api/scans/{sid}").status_code == 404
    assert b.delete(f"/api/scans/{sid}").status_code == 404
    assert b.get(f"/api/scans/{sid}/evidence.txt").status_code == 404


def test_actions_and_community_blocklist():
    c = new_user()
    sid = c.post("/api/scan/sample/sbi_kyc_update.apk").json()["id"]
    assert c.post(f"/api/scans/{sid}/actions", json={"action": "marked_safe"}).status_code == 422      # dangerous cannot be trusted
    assert c.post(f"/api/scans/{sid}/actions", json={"action": "bogus"}).status_code == 422
    r = c.post(f"/api/scans/{sid}/actions", json={"action": "reported_1930"}).json()
    assert r["status"] == "reported" and r["actions"][0]["action"] == "reported_1930"
    other = new_user("other@user.in")
    sid2 = other.post("/api/scan/sample/sbi_kyc_update.apk").json()["id"]
    rep = other.get(f"/api/scans/{sid2}").json()["report"]
    assert rep["engine"]["known_bad"] and rep["score"] == 100


def test_messages_in_three_languages_and_family_links():
    c = client()
    sid = c.get("/api/scans?verdict=dangerous").json()[0]["id"]
    for lang, word in (("en", "WhatsApp"), ("hi", "परिवार"), ("mr", "कुटुंबासाठी")):
        m = c.get(f"/api/scans/{sid}/message?to=family&lang={lang}").json()
        assert word in m["text"] and len(m["links"]) == 3 and m["links"][0]["url"].startswith("https://wa.me/91")
    s = c.get(f"/api/scans/{sid}/message?to=sender&who=Sunil").json()
    assert "Sunil" in s["text"] and s["share_url"].startswith("https://wa.me/?text=")
    assert c.get(f"/api/scans/{sid}/message?to=boss").status_code == 422


def test_evidence_files():
    c = client()
    sid = c.get("/api/scans?verdict=dangerous").json()[0]["id"]
    t = c.get(f"/api/scans/{sid}/evidence.txt")
    assert t.status_code == 200 and "SHA-256" in t.text and "attachment" in t.headers["content-disposition"]
    j = c.get(f"/api/scans/{sid}/evidence.json").json()
    assert j["file"]["sha256"] and j["where_to_report"][0].startswith("Call 1930")


def test_family_crud_and_validation():
    c = new_user()
    assert c.post("/api/family", json={"name": "Aai", "phone": "12345"}).status_code == 422
    assert c.post("/api/family", json={"name": "A", "phone": "9876500000"}).status_code == 422
    f = c.post("/api/family", json={"name": "Aai", "phone": "+91 98765 00000", "relation": "Mother"}).json()
    assert f["phone"] == "9876500000"
    assert c.post("/api/family", json={"name": "Aai 2", "phone": "9876500000"}).status_code == 409
    assert len(c.get("/api/family").json()) == 1
    assert c.delete(f"/api/family/{f['id']}").json()["ok"] and c.delete(f"/api/family/{f['id']}").status_code == 404


def test_dashboard_and_campaign_linking():
    c = client()
    d = c.get("/api/dashboard").json()
    assert d["kpi"]["scans"] == 6 and d["kpi"]["dangerous"] == 2 and len(d["days"]) == 14
    camps = c.get("/api/campaigns").json()
    wed = next(x for x in camps if x["name"].startswith("Wedding"))
    assert wed["files"] == 2 and "same Telegram bot" in wed["links"] and "same signing key" in wed["links"]   # wedding + PM-Kisan, one gang


def test_profile_update_and_demo_reset_rules():
    c = new_user()
    assert c.patch("/api/me", json={"phone": "12"}).status_code == 422
    assert c.patch("/api/me", json={"name": "Renamed", "lang": "mr"}).json()["lang"] == "mr"
    assert c.post("/api/demo/reset").status_code == 403
    d = client()
    sid = d.get("/api/scans").json()[0]["id"]
    d.delete(f"/api/scans/{sid}")
    assert d.post("/api/demo/reset").json()["ok"] and len(d.get("/api/scans").json()) == 6


def test_share_target_redirects():
    anon = TestClient(api.app, follow_redirects=False)
    assert anon.post("/share", files={"apk": ("a.apk", b"x")}).headers["location"].startswith("/app#/login")
    c = client()
    c.follow_redirects = False
    ok = c.post("/share", files={"apk": ("w.apk", (S / "wedding_invitation.apk").read_bytes())})
    assert ok.status_code == 303 and ok.headers["location"].startswith("/app#/report/")
    bad = c.post("/share", files={"apk": ("w.apk", b"junk")})
    assert "error=" in bad.headers["location"]


def test_pages_and_model_endpoint():
    c = TestClient(api.app)
    assert "APK Kavach" in c.get("/").text and "app.js" in c.get("/app").text
    assert c.get("/api/model").json()["chosen"]
    assert c.get("/models/training_curve.png").status_code == 200 and c.get("/models/permission_model.joblib").status_code == 404
    assert c.get("/samples/wedding_invitation.apk").status_code == 200
