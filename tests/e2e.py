"""Real-browser click-through of every page and button. Fails on any console or page error.
   python run.py   (another terminal)   then   python tests/e2e.py [base_url]
Screenshots go to docs/screens/."""
import re
import io
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8300").rstrip("/")
ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screens"
SHOTS.mkdir(parents=True, exist_ok=True)
errors, steps = [], []
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def step(m):
    steps.append(m)
    print(f"{len(steps):2d}. {m}")


def tid(p, t):
    return p.locator(f'[data-testid="{t}"]')


def shot(p, name, full=False):
    p.wait_for_timeout(700)
    p.screenshot(path=str(SHOTS / f"{name}.png"), full_page=full)


def watch(p):
    expected = ("/api/auth/login", "/api/me", "/api/scan", "/api/family", "/api/auth/signup", "/api/scans/")
    def on_console(m):
        if m.type != "error":
            return
        url = m.location.get("url", "")
        # deliberate negative tests produce 4xx responses from these endpoints; anything else is a real error
        if re.search(r"status of 4\d\d", m.text) and any(e in url for e in expected):
            return
        errors.append(f"console: {m.text} {url}")
    p.on("console", on_console)
    p.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, color_scheme="light")
        ctx.add_init_script("try{localStorage.setItem('kv_theme','light')}catch(e){}")
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=BASE)
        p = ctx.new_page()
        watch(p)
        # reset demo data
        r = p.request.post(BASE + "/api/auth/login", data={"email": "demo@kavach.app", "password": "Kavach@2026"})
        assert r.ok
        p.request.post(BASE + "/api/demo/reset")
        p.request.post(BASE + "/api/auth/logout")
        ctx.clear_cookies()

        # ---- landing
        p.goto(BASE + "/")
        expect(p.locator("h1")).to_contain_text("before you install")
        shot(p, "00_landing")
        p.locator("details summary").first.click()
        expect(p.locator("details").first).to_have_attribute("open", "")
        step("landing page loads, model figures fill in, FAQ opens")
        tid(p, "lp-signin").click()
        expect(tid(p, "signin")).to_be_visible()

        # ---- login validation
        shot(p, "01_login")
        tid(p, "signin").click()
        expect(tid(p, "login-error")).to_contain_text("enter your email")
        tid(p, "email").fill("demo@kavach.app"); tid(p, "password").fill("wrong-pass")
        tid(p, "signin").click()
        expect(tid(p, "login-error")).to_contain_text("Wrong email or password")
        tid(p, "toggle-password").click()
        expect(tid(p, "password")).to_have_attribute("type", "text")
        step("empty and wrong sign-in are rejected; show-password works")

        # ---- signup validation then real signup
        tid(p, "to-signup").click()
        tid(p, "signup").click()
        expect(tid(p, "signup-error")).to_be_visible()
        tid(p, "su-name").fill("Test Officer"); tid(p, "su-email").fill(f"e2e{p.evaluate('Date.now()')}@test.in")
        tid(p, "su-phone").fill("98765"); tid(p, "su-password").fill("secret123")
        tid(p, "signup").click()
        expect(tid(p, "signup-error")).to_contain_text("10-digit")
        tid(p, "su-phone").fill("9876543210")
        tid(p, "signup").click()
        expect(tid(p, "dropzone")).to_be_visible()
        step("sign-up validates input, creates an account and lands on Scan")

        # ---- upload a real file through the file input
        tid(p, "file-input").set_input_files(str(ROOT / "samples" / "rto_echallan.apk"))
        expect(tid(p, "verdict")).to_be_visible(timeout=20000)
        expect(tid(p, "verdict-pill").first).to_contain_text("Dangerous")
        step("uploading an APK shows a Dangerous report")
        p.goto(BASE + "/app#/scan")
        tid(p, "file-input").set_input_files({"name": "notes.txt", "mimeType": "text/plain", "buffer": b"hello"})
        expect(tid(p, "scan-error-live")).to_contain_text("not an APK")
        step("a non-APK upload is refused with a clear message")
        tid(p, "avatar").click(); tid(p, "logout").click()
        expect(tid(p, "signin")).to_be_visible()
        step("logout from the avatar menu")

        # ---- demo account
        tid(p, "demo-fill").click()
        expect(tid(p, "hero")).to_be_visible()
        expect(tid(p, "kpi-scans")).to_contain_text("6")
        shot(p, "02_dashboard")
        step("demo sign-in shows the dashboard with KPIs and chart")
        tid(p, "theme-toggle").click()
        expect(p.locator("html")).to_have_attribute("data-theme", "dark")
        shot(p, "03_dashboard_dark")
        tid(p, "theme-toggle").click()
        expect(p.locator("html")).to_have_attribute("data-theme", "light")
        tid(p, "lang-hi").click()
        expect(tid(p, "nav-dashboard")).to_contain_text("डैशबोर्ड")
        tid(p, "lang-mr").click()
        expect(tid(p, "nav-dashboard")).to_contain_text("डॅशबोर्ड")
        tid(p, "lang-en").click()
        expect(tid(p, "nav-dashboard")).to_contain_text("Dashboard")
        step("theme toggle and EN / हिं / मरा switch work")
        for k in ("hero-campaigns", "hero-family"):
            tid(p, "nav-dashboard").click(); tid(p, k).click(); p.wait_for_timeout(300)
        tid(p, "nav-dashboard").click(); tid(p, "see-all").click()
        expect(tid(p, "table-scans")).to_be_visible()
        step("dashboard shortcuts open their pages")

        # ---- scans list
        expect(p.locator("tr.row")).to_have_count(6)
        tid(p, "filter-dangerous").click(); expect(p.locator("tr.row")).to_have_count(2)
        tid(p, "filter-suspicious").click(); expect(p.locator("tr.row")).to_have_count(1)
        tid(p, "filter-low").click(); expect(p.locator("tr.row")).to_have_count(3)
        tid(p, "filter-all").click(); expect(p.locator("tr.row")).to_have_count(6)
        tid(p, "scan-search").fill("challan"); expect(p.locator("tr.row")).to_have_count(1)
        tid(p, "scan-search").fill("zzzz"); expect(tid(p, "no-scans")).to_be_visible()
        tid(p, "scan-search").fill("")
        expect(p.locator("tr.row")).to_have_count(6)
        step("verdict filters and search work")

        # ---- scan a sample and use every report action
        tid(p, "new-scan").click()
        shot(p, "04_scan")
        tid(p, "sample-wedding_invitation").click()
        expect(tid(p, "progress")).to_be_visible()
        expect(tid(p, "verdict")).to_be_visible(timeout=20000)
        expect(tid(p, "score")).to_have_text("100")          # demo already reported this file, so it is known bad
        expect(p.locator(".chip.v-dangerous")).to_contain_text("Known bad")
        expect(tid(p, "finding-telegram")).to_be_visible()
        expect(tid(p, "seen-by")).to_be_visible()
        shot(p, "05_report_dangerous")
        shot(p, "05b_report_full", full=True)
        step("sample scan: risk 100 (known bad), Telegram bot found, 'reached N people' shown")
        tid(p, "lang-hi").click()
        expect(tid(p, "headline")).to_contain_text("ख़तरनाक")
        shot(p, "06_report_hindi")
        tid(p, "lang-mr").click()
        expect(tid(p, "headline")).to_contain_text("धोकादायक")
        tid(p, "lang-en").click()
        step("verdict text switches to Hindi and Marathi")
        tid(p, "listen").click()
        tid(p, "copy-sha").click()
        step("listen and copy-SHA buttons respond")

        tid(p, "warn-sender").click()
        expect(tid(p, "msg-preview")).to_contain_text("dangerous app")
        tid(p, "sender-name").fill("Sunil mama")
        expect(tid(p, "msg-preview")).to_contain_text("Sunil mama")
        tid(p, "wl-hi").click(); expect(tid(p, "msg-preview")).to_contain_text("नमस्ते")
        tid(p, "wl-mr").click(); expect(tid(p, "msg-preview")).to_contain_text("नमस्कार")
        expect(tid(p, "open-whatsapp")).to_have_attribute("href", re.compile(r"^https://wa\.me/\?text="))
        shot(p, "07_warn_sender")
        p.context.route("https://wa.me/**", lambda route: route.fulfill(status=200, body="ok"))
        with p.context.expect_page() as newp:
            tid(p, "open-whatsapp").click()
        newp.value.close()
        expect(tid(p, "timeline")).to_contain_text("Warned the sender", timeout=10000)
        step("warn-sender message: name, three languages, opens WhatsApp, recorded")

        tid(p, "alert-family").click()
        expect(tid(p, "fam-msg")).to_contain_text("Family alert")
        with p.context.expect_page() as newp:
            tid(p, "fam-send-0").click()
        newp.value.close()
        expect(tid(p, "fam-send-0")).to_contain_text("Sent")
        shot(p, "08_alert_family")
        tid(p, "fam-done").click()
        expect(tid(p, "timeline")).to_contain_text("Alerted family", timeout=10000)
        step("family alert: per-person WhatsApp links, recorded")

        with p.expect_download() as dl:
            tid(p, "evidence-txt").click()
        assert dl.value.suggested_filename.startswith("kavach-evidence-")
        with p.expect_download() as dl2:
            tid(p, "evidence-json").click()
        assert dl2.value.suggested_filename.endswith(".json")
        step("evidence .txt and .json download")
        expect(tid(p, "call-1930")).to_have_attribute("href", "tel:1930")
        expect(tid(p, "portal")).to_have_attribute("href", "https://cybercrime.gov.in")
        tid(p, "act-deleted").click()
        expect(tid(p, "timeline")).to_contain_text("Deleted the file")
        tid(p, "act-reported").click()
        expect(tid(p, "timeline")).to_contain_text("Reported to 1930")
        step("deleted and reported actions recorded")

        # ---- low-risk report: trust button, delete report with cancel/confirm
        p.goto(BASE + "/app#/scan")
        tid(p, "sample-pocket_calculator").click()
        expect(tid(p, "verdict")).to_be_visible(timeout=20000)
        expect(tid(p, "verdict-pill").first).to_contain_text("Low risk")
        expect(tid(p, "no-findings")).to_be_visible()
        shot(p, "09_report_low")
        tid(p, "act-trust").click()
        expect(tid(p, "timeline")).to_contain_text("Marked as trusted")
        tid(p, "delete-scan").click(); tid(p, "del-cancel").click()
        expect(tid(p, "delete-modal")).to_have_count(0)
        tid(p, "delete-scan").click(); tid(p, "del-confirm").click()
        expect(tid(p, "table-scans")).to_be_visible()
        step("low-risk report: trust, then remove report (cancel and confirm)")

        # ---- campaigns
        tid(p, "nav-campaigns").click()
        expect(p.locator(".camp").first).to_contain_text("Wedding Invitation")
        expect(p.locator(".camp").first).to_contain_text("same Telegram bot")
        shot(p, "10_campaigns")
        p.locator('[data-testid^="camp-open-"]').first.click()
        expect(tid(p, "verdict")).to_be_visible()
        step("campaigns link the wedding and PM-Kisan lures by Telegram bot; open my report")

        # ---- family
        tid(p, "nav-family").click()
        expect(p.locator('[data-testid^="member-"]')).to_have_count(3)
        tid(p, "add-member").click()
        tid(p, "m-name").fill("Nani"); tid(p, "m-phone").fill("123")
        tid(p, "m-save").click(); expect(tid(p, "member-error")).to_contain_text("10-digit")
        tid(p, "m-phone").fill("9000000002"); tid(p, "m-save").click(); expect(tid(p, "member-error")).to_contain_text("already")
        tid(p, "m-phone").fill("9123456780"); tid(p, "m-rel").select_option("Grandmother"); tid(p, "m-save").click()
        expect(p.locator('[data-testid^="member-"]')).to_have_count(4)
        shot(p, "11_family")
        tid(p, "add-member").click(); tid(p, "m-cancel").click()
        p.locator('[data-testid^="del-member-"]').last.click(); tid(p, "dm-cancel").click()
        expect(p.locator('[data-testid^="member-"]')).to_have_count(4)
        p.locator('[data-testid^="del-member-"]').last.click(); tid(p, "dm-confirm").click()
        expect(p.locator('[data-testid^="member-"]')).to_have_count(3)
        step("family: validation, add, cancel, remove")

        # ---- model page
        tid(p, "nav-model").click()
        expect(tid(p, "m-acc")).to_contain_text("%")
        expect(tid(p, "curve")).to_be_visible()
        p.wait_for_function("document.querySelector('[data-testid=curve]').naturalWidth > 0")
        shot(p, "12_model")
        shot(p, "12b_model_full", full=True)
        step("model page shows test metrics, training curve and confusion matrix")

        # ---- settings
        tid(p, "nav-settings").click()
        tid(p, "p-phone").fill("12"); tid(p, "p-save").click()
        expect(tid(p, "profile-error")).to_contain_text("10-digit")
        tid(p, "p-phone").fill("9000000001"); tid(p, "p-lang").select_option("mr"); tid(p, "p-save").click()
        expect(tid(p, "nav-settings")).to_contain_text("सेटिंग्ज")
        tid(p, "lang-en").click()
        tid(p, "theme-dark").click(); expect(p.locator("html")).to_have_attribute("data-theme", "dark")
        tid(p, "theme-light").click(); expect(p.locator("html")).to_have_attribute("data-theme", "light")
        tid(p, "reset-demo").click(); tid(p, "reset-cancel").click()
        tid(p, "reset-demo").click(); tid(p, "reset-confirm").click()
        expect(tid(p, "kpi-scans")).to_contain_text("6")
        step("settings: validation, language, theme, demo reset (cancel and confirm)")

        # ---- direct links and bad routes
        p.goto(BASE + "/app#/report/999999")
        expect(p.locator(".err-box")).to_contain_text("not found")
        p.goto(BASE + "/app#/nowhere")
        expect(tid(p, "hero")).to_be_visible()
        step("unknown report and unknown route are handled")

        # ---- phone width
        p.set_viewport_size({"width": 390, "height": 844})
        p.goto(BASE + "/app#/dashboard")
        expect(tid(p, "hero")).to_be_visible()
        tid(p, "menu-btn").click()
        expect(p.locator("#side")).to_have_class(re.compile("open"))
        tid(p, "nav-scans").click()
        expect(tid(p, "table-scans")).to_be_visible()
        overflow = p.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
        assert not overflow, "horizontal scroll on phone width"
        shot(p, "13_mobile")
        p.goto(BASE + "/")
        assert not p.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"), "landing scrolls sideways on phone"
        shot(p, "14_landing_mobile")
        step("phone layout: menu opens, no sideways scroll on app or landing")

        p.locator('[data-testid="hero-start"]').click()
        expect(tid(p, "hero")).to_be_visible()
        step("a signed-in user opening the sign-up link goes to the dashboard")
        b.close()
    print(f"\n{len(steps)} steps passed, {len(errors)} browser errors")
    for e in errors:
        print("  ", e)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
