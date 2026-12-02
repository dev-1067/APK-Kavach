"""Records the narrated demo of the running app (python run.py must be running).
   python demo/make_demo.py   ->  submission/APK_Kavach_Demo_1080p.mp4

Frames come from Chrome's screencast (sharp text), the narration from edge-tts (en-IN),
subtitles are burned in. A drawn cursor shows where each click happens."""
import asyncio
import base64
import re
import shutil
import subprocess
import time
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:8300"
ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "demo" / "work"
OUT = ROOT / "submission" / "APK_Kavach_Demo_1080p.mp4"
FF = imageio_ffmpeg.get_ffmpeg_exe()
VOICE = "en-IN-NeerjaNeural"
W, H = 1920, 1080

CURSOR = """
(() => { if (window.__cur) return; const add = () => { if (document.getElementById('__cur')) return;
  const c = document.createElement('div'); c.id = '__cur';
  c.innerHTML = '<svg width="30" height="30" viewBox="0 0 24 24"><path d="M4 2l16 9-7 2-3 7z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  c.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;transition:transform .55s cubic-bezier(.3,.7,.2,1);transform:translate(' + (window.__cx||960) + 'px,' + (window.__cy||600) + 'px)';
  document.documentElement.appendChild(c); };
  window.__cur = true; if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', add); else add();
  window.__move = (x, y) => { window.__cx = x; window.__cy = y; const c = document.getElementById('__cur'); if (c) c.style.transform = `translate(${x}px,${y}px)`; };
  window.__ring = (x, y) => { const r = document.createElement('div'); r.style.cssText = `position:fixed;left:${x - 18}px;top:${y - 18}px;width:36px;height:36px;border-radius:50%;border:3px solid #f0a530;z-index:2147483646;pointer-events:none;transition:all .45s ease-out;opacity:1`;
    document.documentElement.appendChild(r); requestAnimationFrame(() => { r.style.transform = 'scale(1.8)'; r.style.opacity = '0'; }); setTimeout(() => r.remove(), 500); };
})();"""


def tid(p, t):
    return p.locator(f'[data-testid="{t}"]')


def click(p, loc, pause=350):
    loc.scroll_into_view_if_needed()
    b = loc.bounding_box()
    x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
    p.evaluate(f"window.__move && window.__move({x},{y})")
    p.wait_for_timeout(600)
    p.evaluate(f"window.__ring && window.__ring({x},{y})")
    loc.click()
    p.wait_for_timeout(pause)


def scroll(p, y, sel=None):
    target = f"document.querySelector('{sel}')" if sel else "window"
    p.evaluate(f"{target}.scrollTo({{top:{y},behavior:'smooth'}})")


def scroll_to(p, loc, block="center"):
    loc.evaluate(f"e => e.scrollIntoView({{behavior:'smooth', block:'{block}'}})")


# ------------------------------------------------------------------ scenes: (narration, action)
def s_landing(p):
    p.goto(BASE + "/")
    p.wait_for_timeout(5200)
    scroll(p, 620)
    p.wait_for_timeout(2600)
    scroll(p, 1300)


def s_signin(p):
    scroll(p, 0)
    p.wait_for_timeout(900)
    click(p, tid(p, "lp-signin"))
    p.wait_for_timeout(1200)
    click(p, tid(p, "demo-fill"))
    expect(tid(p, "hero")).to_be_visible()


def s_dash(p):
    p.wait_for_timeout(2500)
    p.evaluate("window.__move(700, 640)")
    p.wait_for_timeout(2500)
    p.evaluate("window.__move(1450, 700)")


def s_upload(p):
    click(p, tid(p, "hero-scan"))
    p.wait_for_timeout(1200)
    p.evaluate("const d=document.querySelector('[data-testid=dropzone]'); d.classList.add('over')")
    p.wait_for_timeout(900)
    tid(p, "file-input").set_input_files(str(ROOT / "samples" / "pm_kisan_status.apk"))
    expect(tid(p, "verdict")).to_be_visible(timeout=20000)


def s_verdict(p):
    p.wait_for_timeout(1500)
    p.evaluate("window.__move(270, 230)")
    p.wait_for_timeout(2500)
    p.evaluate("window.__move(1100, 245)")


def s_findings(p):
    scroll_to(p, tid(p, "finding-sms_theft"), "start")
    p.wait_for_timeout(2600)
    scroll_to(p, tid(p, "finding-call_forward"), "center")
    p.wait_for_timeout(2600)
    scroll_to(p, tid(p, "iocs"), "center")


def s_engine(p):
    scroll_to(p, tid(p, "rule-score"), "center")
    p.wait_for_timeout(500)
    b = tid(p, "ml-score").bounding_box()
    p.evaluate(f"window.__move({b['x'] + 20},{b['y'] + 10})")


def s_lang(p):
    scroll(p, 0)
    p.wait_for_timeout(700)
    click(p, tid(p, "lang-hi"), 2600)
    click(p, tid(p, "lang-mr"), 2600)
    click(p, tid(p, "lang-en"), 600)


def s_warn(p):
    click(p, tid(p, "warn-sender"), 700)
    tid(p, "sender-name").click()
    tid(p, "sender-name").type("Sunil mama", delay=90)
    p.wait_for_timeout(900)
    click(p, tid(p, "wl-hi"), 600)


def s_family(p):
    p.keyboard.press("Escape")
    p.wait_for_timeout(300)
    click(p, tid(p, "alert-family"), 2400)
    p.evaluate("window.__move(1240, 560)")


def s_report(p):
    p.keyboard.press("Escape")
    scroll_to(p, tid(p, "act-reported"), "center")
    p.wait_for_timeout(900)
    with p.expect_download():
        click(p, tid(p, "evidence-txt"), 400)
    click(p, tid(p, "act-reported"), 900)
    expect(tid(p, "timeline")).to_contain_text("Reported to 1930")


def s_campaigns(p):
    click(p, tid(p, "nav-campaigns"), 1200)
    p.evaluate("window.__move(900, 300)")
    p.wait_for_timeout(2500)
    scroll(p, 420)


def s_low(p):
    click(p, tid(p, "nav-scan"), 900)
    click(p, tid(p, "sample-pocket_calculator"))
    expect(tid(p, "verdict")).to_be_visible(timeout=20000)


def s_model(p):
    click(p, tid(p, "nav-model"), 1500)
    p.wait_for_timeout(2200)
    p.evaluate("window.__move(1120, 650)")
    p.wait_for_timeout(1800)
    scroll(p, 700)


def s_close(p):
    scroll(p, 0)
    click(p, tid(p, "nav-dashboard"), 800)


SCENES = [
    ("This is APK Kavach. Scam gangs hijack a WhatsApp account and send its contacts an Android app file dressed up as a wedding card, "
     "a traffic challan or a bank K Y C update. Kavach checks that file before anyone installs it.", s_landing),
    ("I sign in with the demo account.", s_signin),
    ("The dashboard shows every file this person checked, how many were dangerous, the scam campaigns they ran into, "
     "and the family members Kavach protects.", s_dash),
    ("Now a real check. A relative forwarded a file called P M Kisan status. I drop it in. Kavach reads it as a zip archive. "
     "Nothing is installed or run.", s_upload),
    ("Dangerous, risk 83 out of 100. Kavach also tells me this exact file has already reached three people.", s_verdict),
    ("Every reason comes with evidence. It reads S M S, so it can steal bank O T Ps. It hides a Telegram bot inside its code to send them out. "
     "And it carries call forwarding codes, so the bank's calls would go to the scammer.", s_findings),
    ("The score combines twenty four explainable rules with a machine learning model trained on twenty nine thousand real apps.", s_engine),
    ("Elders lose the most to these scams, so every verdict is also in Hindi and Marathi, and can be read aloud.", s_lang),
    ("The person who sent it is probably hacked too. Kavach writes the warning, in their language, and opens WhatsApp ready to send.", s_warn),
    ("One tap alerts each family member on WhatsApp.", s_family),
    ("For a complaint, I download an evidence file with the hashes, certificate and hidden servers, and mark it reported to nineteen thirty. "
     "From now on, this file is known bad for every Kavach user.", s_report),
    ("Reports from different people are linked into campaigns. The wedding card and the P M Kisan app share one Telegram bot and one signing key, "
     "so it is one gang using two lures.", s_campaigns),
    ("A normal calculator app, for comparison: no red flags, low risk.", s_low),
    ("The model was tested honestly. Apps with identical permissions never appear in both training and test. "
     "On five thousand unseen apps it scores ninety seven point two percent, and ninety five point two on the strictest check.", s_model),
    ("APK Kavach. Know what an app will do, before you install it. Thank you.", s_close),
]


def dur(path):
    err = subprocess.run([FF, "-i", str(path)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


async def tts():
    for i, (t, _) in enumerate(SCENES):
        await edge_tts.Communicate(t, VOICE, rate="+3%").save(str(WORK / f"n{i:02d}.mp3"))


def main():
    if WORK.exists():
        shutil.rmtree(WORK)
    (WORK / "frames").mkdir(parents=True)
    asyncio.run(tts())
    durs = [dur(WORK / f"n{i:02d}.mp3") for i in range(len(SCENES))]
    print("narration", round(sum(durs), 1), "s")
    frames, marks = [], []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1, color_scheme="light", accept_downloads=True)
        ctx.add_init_script("try{localStorage.setItem('kv_theme','light');localStorage.setItem('kv_lang','en')}catch(e){}")
        ctx.add_init_script(CURSOR)
        p = ctx.new_page()
        p.request.post(BASE + "/api/auth/login", data={"email": "demo@kavach.app", "password": "Kavach@2026"})
        p.request.post(BASE + "/api/demo/reset")
        p.request.patch(BASE + "/api/me", data={"lang": "en"})
        p.request.post(BASE + "/api/auth/logout")
        ctx.clear_cookies()
        p.goto(BASE + "/")
        cdp = ctx.new_cdp_session(p)
        t0 = [None]

        def on_frame(ev):
            now = time.time()
            if t0[0] is None:
                t0[0] = now
            n = len(frames)
            (WORK / "frames" / f"f{n:05d}.jpg").write_bytes(base64.b64decode(ev["data"]))
            frames.append(now - t0[0])
            try:
                cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
            except Exception:
                pass
        cdp.on("Page.screencastFrame", on_frame)
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 95, "maxWidth": W, "maxHeight": H, "everyNthFrame": 1})
        p.wait_for_timeout(500)
        start = time.time()
        for (text, act), d in zip(SCENES, durs):
            s0 = time.time() - start
            act(p)
            while time.time() - start < s0 + d + 0.5:
                p.wait_for_timeout(100)
            marks.append((s0, d, text))
        p.wait_for_timeout(800)
        cdp.send("Page.stopScreencast")
        offset = start - t0[0]
        b.close()
    total = marks[-1][0] + marks[-1][1] + 1.2
    print("frames", len(frames), "total", round(total, 1))

    # concat list: each frame held until the next one, timeline shifted so 0 = first scene start
    lines = []
    times = [t - offset for t in frames]
    for i, t in enumerate(times):
        nxt = times[i + 1] if i + 1 < len(times) else total
        if nxt <= 0:
            continue
        d = nxt - max(t, 0)
        if d <= 0:
            continue
        lines += [f"file 'frames/f{i:05d}.jpg'", f"duration {d:.4f}"]
    lines.append(lines[-2])
    (WORK / "frames.txt").write_text("\n".join(lines))

    def ts(x):
        ms = int(x * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    (WORK / "demo.srt").write_text("\n".join(f"{i + 1}\n{ts(s)} --> {ts(s + d)}\n{t}\n" for i, (s, d, t) in enumerate(marks)), encoding="utf-8")
    ins, filt, labels = [], [], []
    for i, (s, d, t) in enumerate(marks):
        ins += ["-i", str(WORK / f"n{i:02d}.mp3")]
        filt.append(f"[{i + 1}:a]adelay={int(s * 1000)}|{int(s * 1000)}[a{i}]")
        labels.append(f"[a{i}]")
    filt.append("".join(labels) + f"amix=inputs={len(marks)}:normalize=0,loudnorm=I=-16:TP=-1.5[aout]")
    style = "FontName=Segoe UI Semibold,FontSize=11,PrimaryColour=&H00FFFFFF,BackColour=&H99201010,OutlineColour=&H99201010,BorderStyle=3,Outline=6,Shadow=0,MarginV=22,Alignment=2"
    srt = str(WORK / "demo.srt").replace("\\", "/").replace(":", "\\:")
    vf = f"[0:v]scale={W}:{H}:flags=lanczos:in_range=pc:out_range=tv,fps=30,format=yuv420p,subtitles='{srt}':force_style='{style}'[v]"
    OUT.parent.mkdir(exist_ok=True)
    cmd = [FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(WORK / "frames.txt"), *ins, "-filter_complex", ";".join([vf] + filt),
           "-map", "[v]", "-map", "[aout]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high",
           "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(OUT)]
    subprocess.run(cmd, check=True, cwd=WORK)
    print("wrote", OUT, round(OUT.stat().st_size / 1e6, 1), "MB,", round(total, 1), "s")


if __name__ == "__main__":
    main()
