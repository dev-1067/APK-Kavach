# The Forge · Round 1 submission text (copy into Unstop)

**Team:** Caffeinated Compilers · Thakur College of Engineering and Technology, Mumbai
**Project:** APK Kavach

---

## Problem Statement

Scam gangs in India hijack a person's WhatsApp, then send their contacts an Android app file (APK) disguised as a wedding invitation, an RTO e-challan, a bank KYC update or a PM-Kisan status check. Because it comes from a known contact, people install it. The app then reads SMS OTPs, hides its icon, can take over the screen through Accessibility, and forwards everything to a Telegram bot, so bank accounts are emptied and the same file spreads to the victim's contacts.

India reported ₹22,495 crore lost to cyber fraud in 2025 (I4C data). Senior citizens filed about 4% of complaints but lost about 18% of the money (₹4,005 crore). One documented APK campaign (Group-IB, "CyberDakait") compromised 17,960 devices.

The gap: existing APK tools (MobSF, Androguard) are built for security analysts, and Play Protect acts at install time without explaining the risk in the user's language or warning anyone else. Ordinary users, especially elders, have no simple way to ask "what will this file do if I install it?" before tapping install.

## Your solution

APK Kavach is a web app (installable on Android, appears in WhatsApp's Share menu) that checks an APK before it is installed and explains the risk in English, Hindi or Marathi.

- **Safe static analysis, written from scratch:** our own parser reads the binary AndroidManifest, resources, DEX string tables and v1/v2/v3 signing certificates. The file is never installed or executed.
- **24 explainable rules** for the tricks used by Indian APK gangs: SMS/OTP theft, Accessibility abuse, hidden icon, Telegram-bot exfiltration, *21* call forwarding, impersonation of SBI/RTO/PM-Kisan, bank-app targeting, droppers and overlays. Every finding shows its evidence and a plain-language reason in three languages, and can be read aloud.
- **Trained ML model:** an ensemble (random forest, gradient boosting, neural network) trained on 29,332 real apps (UCI NATICUSdroid). With a leakage-free split by permission pattern it scores 97.2% accuracy on 5,153 unseen apps (precision 98.5%, recall 97.3%, ROC-AUC 0.994); the strictest de-duplicated 5-fold check gives 95.2%.
- **Act, not just detect:** one-tap WhatsApp warnings to the sender ("your WhatsApp may be hacked") and to each family member, plus a downloadable evidence file (hashes, certificate, indicators) for a 1930 / cybercrime.gov.in complaint.
- **Campaign radar:** reports from different people are linked when they share a Telegram bot, signing key, server or exact file, revealing one gang behind several lures. A file reported to 1930 by one user becomes "known bad" for everyone.

Tech: Python (FastAPI, scikit-learn, cryptography), SQLite, hand-written HTML/CSS/JS. Tested with 34 automated API and engine tests and a 25-step real-browser click-through with zero console errors.

## GitHub repo link

https://github.com/dev-1067/APK-Kavach

## Demo link

(paste the Google Drive link to `APK_Kavach_Demo_1080p.mp4`, shared as "Anyone with the link")

## PPT upload

`APK_Kavach_TheForge.pptx` (a PDF copy is in the same folder)
