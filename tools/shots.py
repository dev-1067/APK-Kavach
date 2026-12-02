"""Clean 2x screenshots for the deck and README (server must be running).   python tools/shots.py"""
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8300"
OUT = Path(__file__).resolve().parent.parent / "docs" / "deck"
OUT.mkdir(parents=True, exist_ok=True)


def tid(p, t):
    return p.locator(f'[data-testid="{t}"]')


def snap(p, name, wait=600):
    p.wait_for_timeout(wait)
    p.evaluate("document.querySelectorAll('.toast').forEach(t=>t.remove())")
    p.screenshot(path=str(OUT / f"{name}.png"))


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2, color_scheme="light")
    ctx.add_init_script("try{localStorage.setItem('kv_theme','light');localStorage.setItem('kv_lang','en')}catch(e){}")
    p = ctx.new_page()
    p.request.post(BASE + "/api/auth/login", data={"email": "demo@kavach.app", "password": "Kavach@2026"})
    p.request.post(BASE + "/api/demo/reset")
    p.request.patch(BASE + "/api/me", data={"lang": "en"})
    p.goto(BASE + "/")
    snap(p, "landing", 2600)
    p.goto(BASE + "/app#/dashboard")
    tid(p, "hero").wait_for()
    snap(p, "dashboard", 1200)
    p.goto(BASE + "/app#/scan")
    tid(p, "dropzone").wait_for()
    snap(p, "scan")
    tid(p, "sample-sbi_kyc_update").click()
    tid(p, "verdict").wait_for(timeout=20000)
    snap(p, "report", 1400)
    p.evaluate("document.querySelector('[data-testid=todo]').scrollIntoView({block:'center'})")
    snap(p, "report_actions")
    p.evaluate("scrollTo(0,0)")
    tid(p, "lang-hi").click()
    tid(p, "verdict").wait_for()
    snap(p, "report_hindi", 1400)
    tid(p, "lang-en").click()
    tid(p, "warn-sender").wait_for()
    tid(p, "warn-sender").click()
    tid(p, "sender-name").fill("Sunil mama")
    tid(p, "wl-hi").click()
    snap(p, "warn_sender", 900)
    p.keyboard.press("Escape")
    p.goto(BASE + "/app#/campaigns")
    p.locator(".camp").first.wait_for()
    snap(p, "campaigns")
    p.goto(BASE + "/app#/model")
    tid(p, "curve").wait_for()
    snap(p, "model", 1200)
    p.goto(BASE + "/app#/family")
    p.locator('[data-testid^="member-"]').first.wait_for()
    snap(p, "family")
    p.goto(BASE + "/app#/login")
    p.request.post(BASE + "/api/auth/logout")
    ctx.clear_cookies()
    p.goto(BASE + "/app#/login")
    tid(p, "signin").wait_for()
    snap(p, "login")
    m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, color_scheme="light", is_mobile=True, has_touch=True)
    m.add_init_script("try{localStorage.setItem('kv_theme','light');localStorage.setItem('kv_lang','hi')}catch(e){}")
    q = m.new_page()
    q.request.post(BASE + "/api/auth/login", data={"email": "demo@kavach.app", "password": "Kavach@2026"})
    q.goto(BASE + "/app#/scans")
    q.locator("tr.row").first.wait_for()
    q.locator("tr.row").first.click()
    q.locator('[data-testid="verdict"]').wait_for()
    snap(q, "mobile_report", 1500)
    q.request.patch(BASE + "/api/me", data={"lang": "en"})
    b.close()
print("saved to", OUT)
