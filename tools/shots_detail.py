"""Close-up element screenshots for the deck (server must be running).   python tools/shots_detail.py"""
from pathlib import Path

import qrcode
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8300"
OUT = Path(__file__).resolve().parent.parent / "docs" / "deck"
OUT.mkdir(parents=True, exist_ok=True)


def tid(p, t):
    return p.locator(f'[data-testid="{t}"]')


def el(loc, name):
    loc.page.wait_for_timeout(700)
    loc.page.evaluate("document.querySelectorAll('.toast').forEach(t=>t.remove())")
    loc.screenshot(path=str(OUT / f"{name}.png"))


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2, color_scheme="light")
    ctx.add_init_script("try{localStorage.setItem('kv_theme','light');localStorage.setItem('kv_lang','en')}catch(e){}")
    p = ctx.new_page()
    p.request.post(BASE + "/api/auth/login", data={"email": "demo@kavach.app", "password": "Kavach@2026"})
    p.request.post(BASE + "/api/demo/reset")
    p.request.patch(BASE + "/api/me", data={"lang": "en"})
    p.goto(BASE + "/app#/scan")
    tid(p, "sample-pm_kisan_status").click()
    tid(p, "verdict").wait_for(timeout=20000)
    p.wait_for_timeout(1300)
    el(tid(p, "verdict"), "el_verdict")
    el(p.locator(".card").filter(has=tid(p, "findings")), "el_findings")
    el(p.locator(".card").filter(has=tid(p, "todo")), "el_todo")
    el(tid(p, "iocs").locator(".."), "el_iocs")
    tid(p, "alert-family").click()
    el(tid(p, "family-modal"), "el_family_modal")
    p.keyboard.press("Escape")
    tid(p, "warn-sender").click()
    tid(p, "sender-name").fill("Sunil mama")
    tid(p, "wl-mr").click()
    el(tid(p, "warn-modal"), "el_warn_modal")
    p.keyboard.press("Escape")
    p.goto(BASE + "/app#/campaigns")
    el(p.locator(".camp").first, "el_campaign")
    p.goto(BASE + "/app#/dashboard")
    tid(p, "hero").wait_for()
    p.wait_for_timeout(900)
    el(p.locator(".kpis"), "el_kpis")
    el(tid(p, "chart").locator(".."), "el_chart")
    p.goto(BASE + "/app#/model")
    tid(p, "curve").wait_for()
    el(tid(p, "confusion").locator("..").locator(".."), "el_confusion")
    b.close()

for name, url in (("qr_github", "https://github.com/dev-1067/APK-Kavach"),):
    q = qrcode.QRCode(border=1, box_size=14, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(url)
    q.make_image(fill_color="#0e2b2c", back_color="white").save(OUT / f"{name}.png")
print("saved to", OUT)
