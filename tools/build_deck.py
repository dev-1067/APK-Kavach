"""Builds the Round 1 deck:  python tools/build_deck.py  ->  submission/APK_Kavach_TheForge.pptx"""
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "docs" / "deck"
OUT = ROOT / "submission"
OUT.mkdir(exist_ok=True)
M = json.loads((ROOT / "models" / "metrics.json").read_text())
TE = M["test"][M["chosen"]]

INK, INK2, MUTED = RGBColor(0x14, 0x20, 0x1F), RGBColor(0x3D, 0x4B, 0x49), RGBColor(0x6B, 0x78, 0x76)
PAPER, CARD, LINE = RGBColor(0xFB, 0xFA, 0xF7), RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xE6, 0xE3, 0xDC)
TEAL, TEAL2, DEEP = RGBColor(0x0F, 0x6B, 0x5F), RGBColor(0xE3, 0xF2, 0xEF), RGBColor(0x0E, 0x2B, 0x2C)
GOLD, GOLD2, RED, RED2 = RGBColor(0xF0, 0xA5, 0x30), RGBColor(0xFF, 0xF3, 0xDB), RGBColor(0xD9, 0x36, 0x3E), RGBColor(0xFD, 0xEC, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
VIDEO = "https://drive.google.com/file/d/1cjotv9N-IWDgBTTp0pxjBCp9nW5RbZXU/view?usp=sharing"
REPO = "https://github.com/dev-1067/APK-Kavach"
F, FB, FH = "Segoe UI", "Segoe UI Semibold", "Nirmala UI"

P = Presentation()
P.slide_width, P.slide_height = Inches(13.333), Inches(7.5)
BLANK = P.slide_layouts[6]
N = [0]


def rect(s, x, y, w, h, fill=CARD, line=LINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, rad=0.08, lw=1):
    r = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        r.adjustments[0] = rad
    r.fill.solid() if fill is not None else r.fill.background()
    if fill is not None:
        r.fill.fore_color.rgb = fill
    if line is None:
        r.line.fill.background()
    else:
        r.line.color.rgb = line
        r.line.width = Pt(lw)
    r.shadow.inherit = False
    return r


def text(s, x, y, w, h, paras, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=F, gap=6, line=1.1):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, Inches(0.02))
    for i, para in enumerate(paras if isinstance(paras, list) else [paras]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(gap)
        p.line_spacing = line
        for part in (para if isinstance(para, list) else [para]):
            t, o = (part, {}) if isinstance(part, str) else part
            r = p.add_run()
            r.text = t
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.color.rgb = o.get("color", color)
            r.font.name = o.get("font", FB if o.get("bold", bold) else font)
    return tb


def pic(s, path, x, y, w=None, h=None, border=True):
    im = Image.open(path)
    if w and not h:
        h = w * im.height / im.width
    elif h and not w:
        w = h * im.width / im.height
    if border:
        rect(s, x - 0.04, y - 0.04, w + 0.08, h + 0.08, CARD, LINE, rad=0.03)
    s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    return w, h


def crop(name, box, out):
    im = Image.open(D / f"{name}.png")
    W, H = im.size
    im.crop((int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H))).save(D / out)
    return D / out


def slide(title=None, kicker=None, dark=False):
    s = P.slides.add_slide(BLANK)
    N[0] += 1
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = DEEP if dark else PAPER
    if not dark:
        rect(s, 0, 0, 13.333, 0.12, TEAL, None, MSO_SHAPE.RECTANGLE)
        rect(s, 0, 0.12, 13.333, 0.05, GOLD, None, MSO_SHAPE.RECTANGLE)
    if kicker:
        text(s, 0.6, 0.42, 9, 0.35, kicker.upper(), 13, GOLD if dark else TEAL, True)
    if title:
        text(s, 0.6, 0.72, 12.1, 0.9, title, 34, WHITE if dark else INK, True, line=1.0)
    if N[0] > 1:
        text(s, 0.6, 7.02, 8, 0.3, "APK Kavach  ·  The Forge 2026  ·  Team Caffeinated Compilers", 11, MUTED)
        text(s, 12.1, 7.02, 0.65, 0.3, str(N[0]), 11, MUTED, True, PP_ALIGN.RIGHT)
    return s


def card(s, x, y, w, h, head, body, fill=CARD, line=LINE, hs=20, bs=15.5, hc=INK, bc=INK2, accent=None):
    rect(s, x, y, w, h, fill, line, rad=0.06)
    if accent:
        rect(s, x, y + 0.18, 0.07, h - 0.36, accent, None, MSO_SHAPE.RECTANGLE)
    text(s, x + 0.25, y + 0.18, w - 0.45, 0.5, head, hs, hc, True)
    text(s, x + 0.25, y + 0.18 + hs / 72 * 1.45, w - 0.45, h - 0.6, body, bs, bc, gap=5)


def stat(s, x, y, w, h, big, label, src, color=TEAL):
    rect(s, x, y, w, h, CARD, LINE, rad=0.07)
    text(s, x + 0.25, y + 0.15, w - 0.4, 0.8, big, 36, color, True)
    text(s, x + 0.25, y + 0.9, w - 0.4, h - 1.3, label, 14, INK2)
    text(s, x + 0.25, y + h - 0.45, w - 0.4, 0.4, src, 10.5, MUTED)


# ---------------------------------------------------------------- 1 title
s = slide(dark=True)
rect(s, 8.3, -1.2, 7, 7, RGBColor(0x13, 0x45, 0x3F), None, MSO_SHAPE.OVAL)
rect(s, -1.5, 5.2, 4, 4, RGBColor(0x3B, 0x2A, 0x10), None, MSO_SHAPE.OVAL)
text(s, 0.75, 0.6, 8, 0.4, "THE FORGE 2026  ·  ROUND 1  ·  OPEN INNOVATION IN CYBERSECURITY", 13, GOLD, True)
text(s, 0.75, 1.35, 7.6, 1.2, "APK Kavach", 66, WHITE, True)
text(s, 0.75, 2.55, 7.4, 1.4, "Know what an APK will do before you install it.", 30, RGBColor(0xD6, 0xEC, 0xE8), False, line=1.05)
text(s, 0.75, 3.8, 7.2, 1.1, ["Checks WhatsApp-shared Android app files without installing them, explains the risk in English, हिंदी and मराठी, and helps warn the sender, family and 1930."],
     18, RGBColor(0xBF, 0xE0, 0xDA), font=FH)
x = 0.75
for c_ in ("Never installs the file", "Rules + trained model", "Family alerts", "1930 evidence"):
    w = 0.28 + 0.083 * len(c_)
    rect(s, x, 4.92, w, 0.4, None, RGBColor(0xF0, 0xA5, 0x30), rad=0.5, lw=1.25)
    text(s, x, 4.96, w, 0.33, c_, 11, GOLD, True, PP_ALIGN.CENTER)
    x += w + 0.12
rect(s, 0.75, 5.55, 6.9, 1.15, RGBColor(0x13, 0x3D, 0x3C), RGBColor(0x2A, 0x5E, 0x58), rad=0.12)
text(s, 1.0, 5.68, 6.6, 0.4, "Team Caffeinated Compilers", 20, WHITE, True)
text(s, 1.0, 6.1, 6.6, 0.5, "Thakur College of Engineering and Technology, Mumbai", 15, RGBColor(0xBF, 0xE0, 0xDA))
s.shapes.add_picture(str(D / "kavu.png"), Inches(8.75), Inches(0.9), Inches(3.9), Inches(3.9))
for i, (b, l) in enumerate(((f"{100 * TE['accuracy']:.1f}%", "model accuracy on unseen apps"), ("24", "explainable risk rules"), ("3", "languages, read aloud"))):
    rect(s, 8.3 + i * 1.62, 5.25, 1.5, 1.45, RGBColor(0x13, 0x3D, 0x3C), RGBColor(0x2A, 0x5E, 0x58), rad=0.1)
    text(s, 8.3 + i * 1.62, 5.35, 1.5, 0.6, b, 24, GOLD, True, PP_ALIGN.CENTER)
    text(s, 8.38 + i * 1.62, 5.95, 1.34, 0.7, l, 11.5, RGBColor(0xD6, 0xEC, 0xE8), align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 2 problem
s = slide("A WhatsApp “wedding card” can empty an account", "The problem")
steps = [("1", "WhatsApp hijacked", "Scammers take over a real person’s WhatsApp."),
         ("2", "Contacts get an APK", "“Wedding invitation”, “RTO e-challan”, “SBI KYC”, “PM-Kisan”."),
         ("3", "Trusted, installed", "It comes from mama, a colleague, the society group."),
         ("4", "OTPs stolen", "Reads SMS, hides its icon, abuses Accessibility, reports to a Telegram bot."),
         ("5", "It spreads", "The victim’s WhatsApp now forwards it to their contacts.")]
for i, (n, h, b) in enumerate(steps):
    x = 0.6 + i * 2.48
    rect(s, x, 1.75, 2.3, 2.55, RED2 if i == 3 else CARD, RGBColor(0xF5, 0xC6, 0xC8) if i == 3 else LINE, rad=0.07)
    rect(s, x + 0.22, 1.95, 0.55, 0.55, GOLD, None, MSO_SHAPE.OVAL)
    text(s, x + 0.22, 1.98, 0.55, 0.5, n, 18, DEEP, True, PP_ALIGN.CENTER)
    text(s, x + 0.22, 2.62, 1.95, 0.75, h, 17, RED if i == 3 else INK, True, line=1.0)
    text(s, x + 0.22, 3.35, 1.95, 1.0, b, 13.5, INK2)
    if i < 4:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.3), Inches(2.9), Inches(0.18), Inches(0.28))
        a.fill.solid(); a.fill.fore_color.rgb = GOLD; a.line.fill.background()
stat(s, 0.6, 4.6, 3.0, 2.2, "₹22,495 cr", "reported lost to cyber fraud in India in 2025", "I4C data via ThePrint, Feb 2026", RED)
stat(s, 3.75, 4.6, 3.0, 2.2, "17,960", "devices compromised in one APK campaign on Indian banking users", "Group-IB, “CyberDakait”, 2025")
stat(s, 6.9, 4.6, 3.0, 2.2, "~60", "Indian bank / UPI apps targeted by GhostBat via fake challan apps", "Cyble, Oct 2025")
stat(s, 10.05, 4.6, 2.7, 2.2, "18%", "of money lost was lost by seniors, who filed ~4% of complaints", "MHA, Rajya Sabha, Aug 2026", RED)

# ---------------------------------------------------------------- 3 gap
s = slide("Nobody checks the file before the install button", "The gap")
rows = [("", "Who it is for", "Before install?", "Explains why?", "Indian languages?", "Warns family & sender?"),
        ("MobSF / Androguard", "Security analysts", "Yes", "Technical", "No", "No"),
        ("Google Play Protect", "Everyone", "At install", "No", "Partly", "No"),
        ("Antivirus apps", "Everyone", "After install", "Rarely", "Rarely", "No"),
        ("1930 / cybercrime portal", "Victims", "After the loss", "—", "Yes", "No"),
        ("APK Kavach", "Everyone, esp. elders", "Yes", "Yes, with evidence", "EN · हिं · मरा", "Yes, one tap")]
tbl = s.shapes.add_table(len(rows), 6, Inches(0.6), Inches(1.75), Inches(12.1), Inches(3.6)).table
widths = [2.6, 2.2, 1.7, 1.9, 1.75, 1.95]
for j, w in enumerate(widths):
    tbl.columns[j].width = Inches(w)
for i, r in enumerate(rows):
    tbl.rows[i].height = Inches(0.6)
    for j, v in enumerate(r):
        c = tbl.cell(i, j)
        c.fill.solid()
        c.fill.fore_color.rgb = DEEP if i == 0 else (GOLD2 if i == len(rows) - 1 else (CARD if i % 2 else RGBColor(0xF6, 0xF4, 0xEF)))
        c.margin_left = c.margin_right = Inches(0.12)
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = c.text_frame
        tf.paragraphs[0].text = ""
        run = tf.paragraphs[0].add_run()
        run.text = v
        run.font.size = Pt(15 if i else 13.5)
        run.font.bold = i == 0 or j == 0 or i == len(rows) - 1
        run.font.name = FH if any("ऀ" <= ch <= "ॿ" for ch in v) else (FB if run.font.bold else F)
        run.font.color.rgb = WHITE if i == 0 else (TEAL if i == len(rows) - 1 and j else INK)
card(s, 0.6, 5.6, 6.0, 1.25, "Why elders lose the most", "1,03,488 senior citizens lost ₹4,005 crore in 2025: about 4% of complaints, about 18% of the money.", GOLD2, RGBColor(0xF2, 0xC6, 0x6D), 17, 14.5)
card(s, 6.75, 5.6, 5.95, 1.25, "Honest limit", "No official count of APK-only losses exists; the totals cover all cyber fraud. We size the problem by documented campaigns.", CARD, LINE, 17, 14.5)

# ---------------------------------------------------------------- 4 solution
s = slide("APK Kavach: a check between “download” and “install”", "Our solution")
for i, (n, h, b) in enumerate([("01", "Share it to Kavach", "From WhatsApp’s Share menu (installable web app) or drag-and-drop on the site. Nothing is installed."),
                               ("02", "Kavach reads it safely", "Our own parser reads the manifest, permissions, certificate and hidden code strings; 24 rules and a trained model score it."),
                               ("03", "Clear answer, then action", "Verdict and reasons in EN / हिं / मरा, read aloud. One tap to warn the sender and family, evidence for 1930.")]):
    rect(s, 0.6 + i * 4.1, 1.75, 3.9, 2.55, CARD, LINE, rad=0.06)
    text(s, 0.85 + i * 4.1, 1.85, 1.5, 0.8, n, 40, GOLD, True)
    text(s, 0.85 + i * 4.1, 2.62, 3.45, 0.5, h, 21, INK, True)
    text(s, 0.85 + i * 4.1, 3.12, 3.45, 1.2, b, 15, INK2, font=FH)
feats = [("Written-from-scratch APK parser", "AXML manifest, resources.arsc, DEX strings, v1/v2/v3 certificates"),
         ("Rules + trained model", f"Explainable rules for 2025 tricks; ensemble model {100 * TE['accuracy']:.1f}% on unseen apps"),
         ("Campaign radar", "Links reports by Telegram bot, signing key, server or hash: one gang, many lures"),
         ("Family circle", "Pre-written WhatsApp alerts to each relative, in their language"),
         ("1930-ready evidence", "Hashes, certificate and indicators as .txt / .json for the complaint"),
         ("Community blocklist", "A file one person reports becomes “known bad” for everyone")]
for i, (h, b) in enumerate(feats):
    r, c = divmod(i, 3)
    card(s, 0.6 + c * 4.1, 4.55 + r * 1.2, 3.9, 1.08, h, b, CARD, LINE, 16.5, 13, accent=TEAL if r == 0 else GOLD)

# ---------------------------------------------------------------- 5 architecture
s = slide("Architecture: from a WhatsApp file to a clear answer", "How it works")
pic(s, ROOT / "docs" / "architecture.png", 0.6, 1.6, h=4.5)
rect(s, 8.85, 1.56, 3.9, 4.58, DEEP, None, rad=0.05)
text(s, 9.1, 1.72, 3.5, 0.4, "ONE SCAN, FIVE STEPS", 12.5, GOLD, True)
flow = [("Share or upload", "WhatsApp Share menu or upload"), ("Parse, never run", "manifest · DEX · certificates"),
        ("Score", "rules × 0.75  +  model × 25"), ("Explain", "EN · हिं · मरा, read aloud"), ("Act", "sender · family · 1930 · campaign")]
for i, (h, b) in enumerate(flow):
    y = 2.15 + i * 0.78
    rect(s, 9.1, y + 0.05, 0.42, 0.42, GOLD, None, MSO_SHAPE.OVAL)
    text(s, 9.1, y + 0.07, 0.42, 0.4, str(i + 1), 15, DEEP, True, PP_ALIGN.CENTER)
    text(s, 9.68, y, 2.95, 0.35, h, 15.5, WHITE, True)
    text(s, 9.68, y + 0.33, 2.95, 0.4, b, 11.5, RGBColor(0xBF, 0xE0, 0xDA), font=FH)
chips = ["Python 3.12", "FastAPI", "scikit-learn", "cryptography", "SQLite", "HTML · CSS · JS", "PWA share target", "Playwright tests"]
x = 0.6
for c_ in chips:
    w = (12.15 - 0.12 * (len(chips) - 1)) * len(c_) / sum(map(len, chips))
    rect(s, x, 6.32, w, 0.45, TEAL2, None, rad=0.5)
    text(s, x, 6.37, w, 0.35, c_, 12.5, TEAL, True, PP_ALIGN.CENTER)
    x += w + 0.12

# ---------------------------------------------------------------- 6 detection
s = slide("What the engine catches, with evidence", "Detection")
rules = [("SMS / OTP theft", "READ/RECEIVE_SMS + INTERNET, SMS receiver priority 999", 30),
         ("Telegram bot exfiltration", "bot token hidden in code: api.telegram.org/bot…", 25),
         ("Screen takeover", "Accessibility service declared", 25),
         ("Brand impersonation", "“SBI YONO KYC” but package ≠ official SBI app", 25),
         ("Call forwarding", "*21* USSD codes: bank calls go to the scammer", 20),
         ("Hidden icon · bank targeting · dropper", "no launcher · banking-app IDs · installs a 2nd app", 15)]
for i, (h, b, w) in enumerate(rules):
    y = 1.6 + i * 0.88
    rect(s, 0.6, y, 5.9, 0.78, CARD, LINE, rad=0.1)
    rect(s, 0.6, y + 0.12, 0.08, 0.54, RED if w >= 25 else GOLD, None, MSO_SHAPE.RECTANGLE)
    text(s, 0.85, y + 0.07, 4.6, 0.35, h, 15.5, INK, True)
    text(s, 0.85, y + 0.41, 4.8, 0.35, b, 11.5, MUTED)
    text(s, 5.6, y + 0.2, 0.8, 0.4, f"+{w}", 17, RED if w >= 25 else RGBColor(0xB4, 0x6A, 0x00), True, PP_ALIGN.RIGHT)
pic(s, D / "el_verdict.png", 6.75, 1.6, w=6.0)
fc = Image.open(D / "el_findings.png"); fc.crop((0, 0, fc.width, 1380)).save(D / "el_findings_top.png")
pic(s, D / "el_findings_top.png", 6.75, 2.85, h=4.0)
rect(s, 10.75, 2.81, 2.0, 4.08, DEEP, None, rad=0.06)
text(s, 10.9, 2.95, 1.75, 0.35, "THIS FILE", 11.5, GOLD, True)
for i, (a, b) in enumerate((("Rules", "100 × 0.75 = 75"), ("Model", "0.32 × 25 = 8"), ("Risk", "83 / 100"))):
    text(s, 10.9, 3.35 + i * 0.78, 1.75, 0.3, a, 11.5, RGBColor(0xBF, 0xE0, 0xDA))
    text(s, 10.9, 3.62 + i * 0.78, 1.75, 0.4, b, 16 if i < 2 else 20, GOLD if i == 2 else WHITE, True)
text(s, 10.9, 5.75, 1.75, 1.0, ["Dangerous ≥ 60", "Suspicious ≥ 25", "Known bad → 100"], 11.5, RGBColor(0xBF, 0xE0, 0xDA), gap=2)

# ---------------------------------------------------------------- 7 model
s = slide(f"Trained model: {100 * TE['accuracy']:.1f}% on apps it never saw", "Machine learning")
for i, (b, l) in enumerate(((f"{100 * TE['accuracy']:.1f}%", "Test accuracy"), (f"{100 * TE['precision']:.1f}%", "Precision"), (f"{100 * TE['recall']:.1f}%", "Recall"),
                            (f"{TE['roc_auc']:.3f}", "ROC-AUC"), (f"{100 * M['dedup_cv']['mean']:.1f}%", "Strictest check*"))):
    rect(s, 0.6 + i * 2.45, 1.7, 2.3, 1.25, GOLD2 if i == 0 else CARD, RGBColor(0xF2, 0xC6, 0x6D) if i == 0 else LINE, rad=0.08)
    text(s, 0.6 + i * 2.45, 1.8, 2.3, 0.6, b, 30, TEAL, True, PP_ALIGN.CENTER)
    text(s, 0.6 + i * 2.45, 2.45, 2.3, 0.4, l, 14, INK2, align=PP_ALIGN.CENTER)
pic(s, ROOT / "models" / "training_curve.png", 0.6, 3.25, w=6.3)
c = TE["confusion"]
text(s, 7.25, 3.2, 5.4, 0.4, f"Confusion matrix · {TE['n']:,} unseen apps", 17, INK, True)
for i, (v, l, col) in enumerate(((c["tn"], "benign, correct", TEAL2), (c["fp"], "false alarms", GOLD2), (c["fn"], "malware missed", GOLD2), (c["tp"], "malware caught", TEAL2))):
    r_, c_ = divmod(i, 2)
    rect(s, 7.25 + c_ * 2.7, 3.7 + r_ * 1.0, 2.55, 0.9, col, None, rad=0.1)
    text(s, 7.25 + c_ * 2.7, 3.72 + r_ * 1.0, 2.55, 0.5, f"{v:,}", 22, INK, True, PP_ALIGN.CENTER)
    text(s, 7.25 + c_ * 2.7, 4.2 + r_ * 1.0, 2.55, 0.4, l, 12.5, INK2, align=PP_ALIGN.CENTER)
text(s, 7.25, 5.75, 5.5, 1.2, [f"Dataset: UCI NATICUSdroid, {M['dataset']['rows']:,} apps, 86 permissions. Only {M['dataset']['distinct_vectors']:,} distinct patterns, so we split by pattern (no leakage).",
                              "Ensemble of random forest, gradient boosting and a neural net trained epoch by epoch; picked on validation.",
                              "*One row per pattern, 5-fold CV. Data is 2010–2019, so rules cover newer tricks."], 11.5, INK2, gap=2)

# ---------------------------------------------------------------- 8 product
s = slide("The working product", "Prototype")
pic(s, D / "dashboard.png", 0.6, 1.6, w=6.0)
pic(s, D / "report.png", 6.75, 1.6, w=6.0)
text(s, 0.6, 5.48, 6.0, 0.5, [[("Dashboard  ", {"bold": True, "color": TEAL}), "KPIs, 14-day verdict chart, the tricks seen most, recent checks."]], 14.5, INK2)
text(s, 6.75, 5.48, 6.0, 0.5, [[("Report  ", {"bold": True, "color": TEAL}), "risk ring, reasons with evidence, permissions, what to do now."]], 14.5, INK2)
card(s, 0.6, 6.0, 12.15, 0.82, "Live, not mock-ups", "Real screenshots of the running app on inert test files: sign-up, scan, report, campaigns, family, model, settings.", TEAL2, None, 15, 13)

# ---------------------------------------------------------------- 9 product 2
s = slide("Built for the people who lose the most", "Prototype")
pic(s, D / "report_hindi.png", 0.6, 1.6, w=3.7)
pic(s, D / "el_warn_modal.png", 4.55, 1.6, h=2.31)
pic(s, D / "el_family_modal.png", 7.4, 1.6, h=2.31)
text(s, 0.6, 4.0, 3.7, 0.7, [[("Hindi & Marathi  ", {"bold": True, "color": TEAL}), "verdicts, read aloud"]], 13.5, INK2)
text(s, 4.55, 4.0, 2.65, 0.7, [[("Warn the sender  ", {"bold": True, "color": TEAL}), "in their language"]], 13.5, INK2)
text(s, 7.4, 4.0, 2.7, 0.7, [[("Family circle  ", {"bold": True, "color": TEAL}), "one tap per relative"]], 13.5, INK2)
pic(s, D / "el_campaign.png", 0.6, 4.85, w=6.4)
rect(s, 7.25, 4.81, 2.85, 1.68, GOLD2, RGBColor(0xF2, 0xC6, 0x6D), rad=0.08)
text(s, 7.42, 4.92, 2.55, 1.5, [[("Campaign radar", {"bold": True, "color": TEAL, "size": 15})],
                                "Wedding card + PM-Kisan: same Telegram bot, same signing key, so one gang."], 12.5, INK2, gap=3)
mw, mh = pic(s, D / "mobile_report.png", 10.32, 1.6, h=5.25)
rect(s, 10.5, 6.33, 1.45, 0.38, DEEP, None, rad=0.5)
text(s, 10.5, 6.37, 1.45, 0.3, "Phone layout", 11.5, WHITE, True, PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 9b walkthrough
s = slide("A 60-second walkthrough", "Demo flow")
story = [("landing", "Land on the site"), ("scan", "Drop the APK, no install"), ("report", "Verdict + evidence"),
         ("report_hindi", "Same answer in Hindi"), ("warn_sender", "Warn the sender"), ("campaigns", "See the whole gang")]
for i, (img, cap) in enumerate(story):
    r_, c_ = divmod(i, 3)
    x, y = 0.6 + c_ * 4.08, 1.6 + r_ * 2.66
    pic(s, D / f"{img}.png", x, y, w=3.94)
    rect(s, x + 0.12, y + 1.95, 0.42, 0.42, GOLD, None, MSO_SHAPE.OVAL)
    text(s, x + 0.12, y + 1.98, 0.42, 0.38, str(i + 1), 14, DEEP, True, PP_ALIGN.CENTER)
    rect(s, x + 0.6, y + 1.95, 0.25 + 0.115 * len(cap), 0.42, DEEP, None, rad=0.5)
    text(s, x + 0.6, y + 1.99, 0.25 + 0.115 * len(cap), 0.35, cap, 12.5, WHITE, True, PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 10 testing & safety
s = slide("Tested end to end, safe by design", "Quality")
stat(s, 0.6, 1.7, 2.9, 1.9, "34", "automated engine and API tests, all passing", "pytest")
stat(s, 3.65, 1.7, 2.9, 1.9, "25", "browser steps over every button, 0 errors", "Playwright, desktop + phone")
stat(s, 6.7, 1.7, 2.9, 1.9, "8 / 8", "test APKs get the expected verdict", "4 dangerous · 1 suspicious · 3 low")
stat(s, 9.75, 1.7, 2.95, 1.9, "<0.1 s", "typical scan time after the model loads", "measured per report")
card(s, 0.6, 3.85, 6.0, 2.95, "What the tests cover", ["Sign-up and sign-in validation, wrong password, logout", "Upload, non-APK refusal, 80 MB limit, path traversal",
     "Users cannot read each other’s reports", "Every report action, WhatsApp links, evidence downloads", "Language switch, dark mode, phone width with no sideways scroll", "Unknown routes and missing reports handled cleanly"], CARD, LINE, 18, 14.5, accent=TEAL)
card(s, 6.75, 3.85, 5.95, 2.95, "Safety and privacy", ["The APK is parsed as a ZIP, never executed, never stored", "No malware in the repo: test APKs contain no code and use reserved addresses",
     "PBKDF2 passwords, HttpOnly cookies, per-user data", "Threat-intel lookups (optional) send only the SHA-256", "Campaign views never show who reported a file", "80 MB upload cap; bad files get a clear error"], CARD, LINE, 18, 14.5, accent=GOLD)

# ---------------------------------------------------------------- 11 impact & next
s = slide("Why it matters, and what comes next", "Impact and roadmap")
card(s, 0.6, 1.7, 6.0, 2.5, "What is new here", ["Explains an APK before install, in the user’s language", "Turns one victim’s check into a warning for sender, family and everyone else",
     "Links lures into campaigns that police and banks can act on"], GOLD2, RGBColor(0xF2, 0xC6, 0x6D), 19, 15)
card(s, 6.75, 1.7, 5.95, 2.5, "Real-world fit", ["Works in a browser; installable on Android with no app store", "Free tools only: FastAPI, scikit-learn, SQLite",
     "Evidence format ready for a 1930 / cybercrime.gov.in complaint"], CARD, LINE, 19, 15)
road = [("Next 1", "Native Android share extension and on-device scan"), ("Next 2", "More languages: Tamil, Bengali, Gujarati, Telugu"),
        ("Next 3", "Retrain on fresh 2025–26 samples with partners (CERT-In, banks)"), ("Next 4", "Campaign feed for police cyber cells and telecoms")]
for i, (h, b) in enumerate(road):
    rect(s, 0.6 + i * 3.05, 4.45, 2.9, 1.55, CARD, LINE, rad=0.07)
    text(s, 0.85 + i * 3.05, 4.6, 2.5, 0.4, h.upper(), 12.5, TEAL, True)
    text(s, 0.85 + i * 3.05, 4.95, 2.5, 1.0, b, 15, INK, True)

rect(s, 0.6, 6.15, 12.15, 0.72, DEEP, None, rad=0.25)
text(s, 0.6, 6.25, 12.15, 0.5, [[("Goal:  ", {"bold": True, "color": GOLD}), ("a 10-second check before any APK from WhatsApp is installed, in every family, in their language.", {"color": WHITE})]], 16, WHITE, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 12 team & links
s = slide("Team and links", "Caffeinated Compilers")
team = [("Devaansh Sharma", "Team lead", "devaanshsharma55@gmail.com", "9372888423"), ("Vaibhav Dohare", "Member", "vaibhavdohare2050@gmail.com", "7020357949"),
        ("Nitin Ramchandra Singh", "Member", "nitinrsingh123@gmail.com", "7498516482")]
for i, (n, r, e, ph) in enumerate(team):
    rect(s, 0.6 + i * 4.1, 1.6, 3.9, 1.85, CARD, LINE, rad=0.07)
    rect(s, 0.85 + i * 4.1, 1.83, 0.7, 0.7, TEAL2, None, MSO_SHAPE.OVAL)
    text(s, 0.85 + i * 4.1, 1.91, 0.7, 0.55, n[0], 22, TEAL, True, PP_ALIGN.CENTER)
    text(s, 1.7 + i * 4.1, 1.83, 2.7, 0.4, n, 17, INK, True)
    text(s, 1.7 + i * 4.1, 2.23, 2.7, 0.35, f"{r} · 3rd year", 13, MUTED)
    text(s, 0.85 + i * 4.1, 2.7, 3.5, 0.7, [e, ph], 13.5, INK2, gap=2)
rect(s, 0.6, 3.6, 12.15, 0.5, TEAL2, None, rad=0.5)
text(s, 0.6, 3.66, 12.15, 0.4, "Thakur College of Engineering and Technology, Mumbai  ·  The Forge 2026 by Hoollow  ·  Round 1: Open Innovation in Cybersecurity", 14, TEAL, True, PP_ALIGN.CENTER)
rect(s, 0.6, 4.3, 6.0, 2.55, CARD, LINE, rad=0.06)
s.shapes.add_picture(str(D / "qr_github.png"), Inches(0.8), Inches(4.48), Inches(2.2), Inches(2.2))
text(s, 3.2, 4.5, 3.3, 0.4, "GITHUB REPOSITORY", 12, TEAL, True)
gt = text(s, 3.2, 4.85, 3.3, 0.7, "github.com/dev-1067/APK-Kavach", 15.5, INK, True)
gt.click_action.hyperlink.address = REPO
text(s, 3.2, 5.55, 3.3, 1.2, ["Code, README, tests, model metrics", "python run.py  →  127.0.0.1:8300", "Demo: demo@kavach.app / Kavach@2026"], 12, INK2, gap=3)
rect(s, 6.75, 4.3, 6.0, 2.55, DEEP, None, rad=0.06)
rect(s, 6.93, 4.48, 2.2, 2.2, WHITE, None, rad=0.04)
s.shapes.add_picture(str(D / "qr_video.png"), Inches(6.98), Inches(4.53), Inches(2.1), Inches(2.1))
text(s, 9.35, 4.5, 3.3, 0.4, "DEMO VIDEO  ·  SCAN TO WATCH", 12, GOLD, True)
text(s, 9.35, 4.85, 3.3, 0.7, "2 min 47 s · 1080p", 20, WHITE, True)
vt = text(s, 9.35, 5.42, 3.3, 0.5, "Watch on Google Drive ▸", 14, GOLD, True)
vt.click_action.hyperlink.address = VIDEO
text(s, 9.35, 5.9, 3.3, 0.9, ["English voice-over and subtitles", "Real app, real clicks, inert test files"], 12, RGBColor(0xBF, 0xE0, 0xDA), gap=2)

P.save(OUT / "APK_Kavach_TheForge_v2.pptx")
print("saved", OUT / "APK_Kavach_TheForge_v2.pptx", N[0], "slides")
