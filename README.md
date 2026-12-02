# APK Kavach — know what an APK will do before you install it

**The Forge 2026 (Hoollow) · Round 1: Open Innovation in Cybersecurity · Team Caffeinated Compilers**

▶ **Demo video (2:47, 1080p):** https://drive.google.com/file/d/1cjotv9N-IWDgBTTp0pxjBCp9nW5RbZXU/view?usp=sharing

Scam gangs in India hijack a WhatsApp account, then send its contacts an Android app file disguised as a **wedding invitation, RTO e-challan, bank KYC update or PM-Kisan status check**. Once installed, the app reads SMS OTPs, hides its icon and forwards everything to a Telegram bot. Because the file comes from a known contact, people trust it.

APK Kavach puts a check between *download* and *install*:

1. **Share the APK to Kavach** (from WhatsApp's Share menu once the web app is installed on Android) or drop it on the website.
2. Kavach **reads the file without installing or running it**: binary manifest, permissions, signing certificate and the strings hidden inside the code. A **trained model** adds its opinion.
3. You get a **verdict with reasons in English, हिंदी or मराठी** (read aloud if you like), plus one-tap WhatsApp warnings for the **sender** and your **family**, and an **evidence file for 1930 / cybercrime.gov.in**.

Reports from many people are linked into **scam campaigns** when they share a Telegram bot, signing key, server or exact file, so one gang behind several lures becomes visible.

![Architecture](docs/architecture.png)

## Why this problem

| Fact | Source |
|---|---|
| ₹22,495 crore reported lost to cyber fraud in India in 2025 | I4C data reported by [ThePrint](https://theprint.in/india/governance/after-465-spike-in-2024-mha-data-shows-digital-arrest-scams-are-on-a-decline-in-india/2857002/), Feb 2026 |
| 1,03,488 senior citizens lost ₹4,005 crore in 2025: about 4% of complaints, about 18% of the money | MHA Rajya Sabha reply, Aug 2026, via [The News Mill](https://thenewsmill.com/2026/08/over-1-lakh-senior-citizens-and-4-63-lakh-women-report-rs-7769-crore-cyber-fraud-in-2025/) |
| 17,960 devices compromised in one APK campaign against Indian banking users | [Group-IB, “CyberDakait”](https://www.group-ib.com/blog/cyberdakait-seven-android-trojans-indian-banking/) |
| GhostBat targets about 60 Indian banking/UPI apps via fake challan apps and Accessibility abuse | Cyble, reported by [Cyber Security News](https://cybersecuritynews.com/?p=167595) |

There is no official count of APK-specific losses; the totals above cover all cyber fraud. Existing tools (MobSF, Androguard, Quark) are built for analysts, and Play Protect works at install time without explaining the risk or warning anyone else.

## What is built

| Part | Status |
|---|---|
| APK reader written from scratch: binary AndroidManifest (AXML), `resources.arsc` string labels, DEX string tables, v1 JAR and v2/v3 signing-block certificates | Built, tested |
| 24 explainable risk rules (SMS/OTP theft, Accessibility, hidden icon, Telegram bot, `*21*` call forwarding, brand impersonation, bank-app targeting, dropper, overlay, …), each with reasons in English, Hindi and Marathi | Built, tested |
| Permission model trained and tested on 29,332 real apps (see below) | Built, 97.2% test accuracy |
| Web app: landing page, sign-up/sign-in, dashboard, scan, report, my scans, campaigns, family circle, model page, settings, dark mode, phone layout | Built, browser-tested |
| WhatsApp sender warning and family alerts (wa.me links, three languages), 1930 evidence `.txt`/`.json`, read-aloud verdicts | Built |
| Community blocklist: a file reported to 1930 by one user is "known bad" for everyone | Built |
| PWA share target (`/share`) so Android shows Kavach in the Share menu | Built; works when served over HTTPS (tested locally through the same endpoint) |
| Optional MalwareBazaar / VirusTotal lookup by SHA-256 only | Built, off unless keys are set |
| 8 inert test APKs (no code) copying 2025 campaign patterns | Built |

**Not claimed:** the scanner was tested on our own inert samples and the model on a public dataset. It has not been tested on a large set of live 2025–2026 malware, because we do not download or handle real malware samples. A "low risk" result means no known red flags, not a guarantee.

## The model, honestly

`python -m kavach.train` trains logistic regression, random forest, gradient boosting and a neural network (trained epoch by epoch, keeping the best validation epoch) on the **UCI NATICUSdroid** dataset ([link](https://archive.ics.uci.edu/dataset/722/naticusdroid+android+permissions+dataset)): 29,332 apps, 86 permission features, about half malware.

The dataset has only **7,395 distinct permission patterns**, so a random split would put identical rows in both train and test. We split **by pattern** (70/15/15), pick the model on validation only, and score the test split once.

| Ensemble (RF + GB + MLP), 5,153 unseen apps | Result |
|---|---|
| Accuracy | **97.2%** |
| Precision / Recall | 98.5% / 97.3% |
| ROC-AUC | 0.994 |
| False-alarm rate | 2.9% |
| Strictest check: one row per distinct pattern, 5-fold CV (random forest) | **95.2% ± 0.5%** |

Limits: the apps date from 2010–2019 and the model sees only 86 permissions, so it misses newer tricks such as Accessibility abuse and Telegram exfiltration. That is why the final risk is **0.75 × rule score + 25 × model probability**, and why each report shows both numbers. Full metrics: `models/metrics.json`; curve: `models/training_curve.png`.

## Run it

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python run.py        # http://127.0.0.1:8300
```

`run.py` builds the test samples, trains the model and seeds demo data if they are missing (training needs `data/raw/data.csv` from the UCI link above; the trained model is already in `models/`).

Demo account: **demo@kavach.app / Kavach@2026** (or press *Use demo* on the sign-in page).

## Tests

```powershell
.\.venv\Scripts\python -m pytest -q          # 34 engine and API tests
.\.venv\Scripts\python run.py                # in another terminal, then:
.\.venv\Scripts\python tests\e2e.py          # 25-step real-browser click-through, fails on any console error
```

Last run: **34 passed; 25 browser steps passed with 0 console errors** (Chromium, 1440×900 and 390×844). The e2e test signs up, uploads files, rejects a non-APK, switches languages and theme, uses every report action (warn sender, alert family, evidence downloads, delete, report, trust), filters and searches, adds and removes family members, opens campaigns and the model page, edits settings and resets demo data. Screenshots: `docs/screens/`.

## Safety and privacy

- The APK is parsed as a ZIP archive and never executed. It is not stored; only the report and hashes are.
- The repository contains **no malware**. Test samples are generated by `tools/make_samples.py`, contain no code, and use reserved test addresses (203.0.113.0/24, `*.example`) and a fake Telegram token.
- Passwords are hashed with PBKDF2-SHA256 (200,000 rounds); sessions use HttpOnly, SameSite=Lax cookies. Users can only read their own reports; campaign views never show who reported a file.
- Optional threat-intel lookups send only the SHA-256.

## Layout

```
kavach/apk.py        APK reader (AXML, ARSC, DEX, certificates)
kavach/rules.py      24 risk rules with EN/HI/MR explanations
kavach/train.py      model training and honest evaluation
kavach/model.py      loads the model, scores permissions
kavach/scanner.py    combines rules + model into a verdict
kavach/api.py        FastAPI backend, campaigns, messages, evidence, PWA share target
web/                 landing page and console (plain HTML/CSS/JS)
tools/make_samples.py  builds the inert test APKs
tests/               test_core.py, test_api.py, e2e.py
docs/                architecture, screenshots, submission text
```

## Disclosure

APK Kavach was built for The Forge Round 1. It reuses no code from the team's earlier projects. Libraries used: FastAPI, scikit-learn, cryptography, Playwright (tests), python-pptx and edge-tts (submission material). The UI's layout ideas were inspired by a SaaS dashboard reference; the code, design system and mascot are our own.

License: MIT.
