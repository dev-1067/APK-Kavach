"""Risk rules for APK files shared on WhatsApp and SMS in India.

Each rule looks at facts read from the APK (never by running it) and, when it fires, adds weight and
a plain-language reason in English, Hindi and Marathi. The weights were set by hand from public
reports on 2025 Indian APK campaigns (fake wedding invites, RTO e-challan, bank KYC, PM-Kisan),
not learned from data; the trained permission model is reported separately.
"""
import re

P = "android.permission."
TELEGRAM_TOKEN = re.compile(r"(?<!\d)\d{8,10}:[A-Za-z0-9_-]{35}(?![A-Za-z0-9_-])")
URL = re.compile(r"https?://[^\s\"'<>\\]{4,200}")
IP_URL = re.compile(r"https?://(\d{1,3}\.){3}\d{1,3}")
UPI_ID = re.compile(r"\b[\w.\-]{3,}@(ybl|okaxis|oksbi|okhdfcbank|okicici|paytm|upi|ibl|axl|apl)\b", re.I)
TUNNEL = ("ngrok", "trycloudflare", "serveo", "loca.lt", "000webhost", "firebaseio", "pastebin", "webhook.site", "duckdns")
USSD_FORWARD = ("*21*", "**21*", "*401*", "*61*", "*67*")

# official package names of brands that scam APKs imitate (genuine apps come from the Play Store)
BRANDS = {
    "sbi": ["com.sbi.lotusintouch", "com.sbi.SBIFreedomPlus"], "yono": ["com.sbi.lotusintouch"],
    "hdfc": ["com.snapwork.hdfc"], "icici": ["com.csam.icici.bank.imobile"], "axis": ["com.axis.mobile"],
    "kotak": ["com.msf.kbank.mobile"], "phonepe": ["com.phonepe.app"], "paytm": ["net.one97.paytm"],
    "google pay": ["com.google.android.apps.nbu.paisa.user"], "bhim": ["in.org.npci.upiapp"], "whatsapp": ["com.whatsapp", "com.whatsapp.w4b"],
    "aadhaar": ["in.gov.uidai.maadhaarplus"], "pm kisan": [], "rto": [], "parivahan": [], "income tax": [], "epfo": [], "umang": [],
}
BANK_PACKAGES = {p for v in BRANDS.values() for p in v if not p.startswith("com.whatsapp")}
LURES = ("invite", "invitation", "wedding", "shaadi", "challan", "kyc", "kisan", "aadhaar", "refund", "bill", "electricity", "lottery",
         "reward", "loan", "job", "courier", "delivery", "update", "customer care", "pan card", "gas", "subsidy", "scholarship")
SECRET_WORDS = ("upi pin", "atm pin", "cvv", "card number", "otp", "aadhaar number", "net banking password", "mpin", "expiry date")


def T(en, hi, mr):
    return {"en": en, "hi": hi, "mr": mr}


def _svc(info, perm):
    return any(c["permission"] == P + perm for c in info.components.get("service", []))


def _dex_has(strs, *needles):
    return any(any(n in s for n in needles) for s in strs)


def evaluate(info, filename=""):
    """Returns (findings, iocs). A finding: {id, weight, severity, title{en,hi,mr}, why{en,hi,mr}, evidence}."""
    perms = set(info.permissions)
    strs = info.strings
    joined = "\n".join(strs)
    low = joined.lower()
    f = []

    def add(rid, w, title, why, evidence):
        sev = "critical" if w >= 25 else "high" if w >= 15 else "medium" if w >= 8 else "low"
        f.append({"id": rid, "weight": w, "severity": sev, "title": title, "why": why, "evidence": evidence})

    # ---- indicators of compromise (attacker infrastructure)
    tokens = sorted(set(TELEGRAM_TOKEN.findall(joined)))
    urls = sorted(set(u.rstrip(".,;)") for u in URL.findall(joined)))
    ip_urls = [u for u in urls if IP_URL.match(u)]
    tunnel = [u for u in urls if any(t in u.lower() for t in TUNNEL)]
    upi = sorted(set(m.group(0) for m in UPI_ID.finditer(joined)))
    tg_api = [u for u in urls if "api.telegram.org" in u]
    iocs = {"telegram_tokens": [t[:14] + "…" + t[-4:] for t in tokens], "telegram_token_hashes": tokens, "urls": urls[:40],
            "ip_urls": ip_urls, "upi_ids": upi}

    # ---- SMS / OTP theft
    reads_sms = bool({P + "RECEIVE_SMS", P + "READ_SMS"} & perms)
    if reads_sms and P + "INTERNET" in perms:
        add("sms_theft", 30, T("Can read your SMS and send them out", "आपके SMS पढ़कर बाहर भेज सकता है", "तुमचे SMS वाचून बाहेर पाठवू शकते"),
            T("It asks to read incoming SMS and to use the internet. Bank OTPs arrive by SMS, so this is how OTP-stealing apps work.",
              "यह आने वाले SMS पढ़ने और इंटरनेट की अनुमति माँगता है। बैंक OTP SMS से आते हैं, OTP चुराने वाले ऐप ऐसे ही काम करते हैं।",
              "हे येणारे SMS वाचण्याची आणि इंटरनेटची परवानगी मागते. बँकेचे OTP SMS ने येतात, OTP चोरणारी ॲप्स अशीच काम करतात."),
            sorted(p.replace(P, "") for p in perms & {P + "RECEIVE_SMS", P + "READ_SMS", P + "INTERNET"}))
    if P + "SEND_SMS" in perms or _dex_has(strs, "sendTextMessage"):
        add("sms_send", 10, T("Can send SMS from your number", "आपके नंबर से SMS भेज सकता है", "तुमच्या नंबरवरून SMS पाठवू शकते"),
            T("Scam apps use this to spread the same file to your contacts or to register your number elsewhere.",
              "धोखेबाज़ ऐप इससे यही फ़ाइल आपके संपर्कों में फैलाते हैं या आपका नंबर कहीं और रजिस्टर करते हैं।",
              "फसवी ॲप्स याचा वापर करून तीच फाइल तुमच्या संपर्कांना पाठवतात किंवा तुमचा नंबर इतरत्र नोंदवतात."),
            ["SEND_SMS" if P + "SEND_SMS" in perms else "sendTextMessage in code"])
    if info.sms_receiver_priority >= 999:
        add("sms_priority", 8, T("Grabs SMS before your messaging app", "आपके मैसेज ऐप से पहले SMS पकड़ता है", "तुमच्या मेसेज ॲपआधी SMS पकडते"),
            T(f"It registers to receive SMS with priority {info.sms_receiver_priority}, so it sees (and can hide) OTPs first.",
              f"यह {info.sms_receiver_priority} प्राथमिकता से SMS लेता है, ताकि OTP सबसे पहले देखे (और छिपा सके)।",
              f"हे {info.sms_receiver_priority} प्राधान्याने SMS घेते, त्यामुळे OTP आधी पाहते (आणि लपवू शकते)."),
            [f"SMS_RECEIVED priority {info.sms_receiver_priority}"])

    # ---- control of the phone
    if _svc(info, "BIND_ACCESSIBILITY_SERVICE"):
        add("accessibility", 25, T("Wants to control your screen", "आपकी स्क्रीन पर नियंत्रण चाहता है", "तुमच्या स्क्रीनवर नियंत्रण हवे आहे"),
            T("It declares an Accessibility service. Once switched on, it can read everything on screen and tap buttons for you, including in bank apps.",
              "इसमें Accessibility सेवा है। चालू होते ही यह स्क्रीन की हर चीज़ पढ़ सकता है और बैंक ऐप में भी आपकी जगह बटन दबा सकता है।",
              "यात Accessibility सेवा आहे. चालू केल्यावर हे स्क्रीनवरचे सर्व वाचू शकते आणि बँक ॲपमध्येही तुमच्याऐवजी बटणे दाबू शकते."),
            ["BIND_ACCESSIBILITY_SERVICE"])
    if _svc(info, "BIND_NOTIFICATION_LISTENER_SERVICE"):
        add("notif_listener", 15, T("Reads all your notifications", "आपकी सारी सूचनाएँ पढ़ता है", "तुमच्या सर्व सूचना वाचते"),
            T("It can read every notification, including OTPs and WhatsApp messages.",
              "यह हर सूचना पढ़ सकता है, OTP और WhatsApp संदेश भी।", "हे प्रत्येक सूचना वाचू शकते, OTP आणि WhatsApp संदेशही."),
            ["BIND_NOTIFICATION_LISTENER_SERVICE"])
    if any(c["permission"] == P + "BIND_DEVICE_ADMIN" for c in info.components.get("receiver", [])):
        add("device_admin", 15, T("Asks to become device administrator", "डिवाइस एडमिन बनना चाहता है", "डिव्हाइस ॲडमिन बनू इच्छिते"),
            T("Device admin apps can lock the phone and are hard to uninstall.", "डिवाइस एडमिन ऐप फ़ोन लॉक कर सकते हैं और आसानी से हटते नहीं।",
              "डिव्हाइस ॲडमिन ॲप्स फोन लॉक करू शकतात आणि सहज काढता येत नाहीत."), ["BIND_DEVICE_ADMIN"])
    if P + "SYSTEM_ALERT_WINDOW" in perms:
        add("overlay", 10, T("Can draw fake screens over other apps", "दूसरे ऐप के ऊपर नकली स्क्रीन दिखा सकता है", "इतर ॲप्सवर बनावट स्क्रीन दाखवू शकते"),
            T("Used to show a fake bank login over the real app.", "असली ऐप के ऊपर नकली बैंक लॉगिन दिखाने के लिए इस्तेमाल होता है।",
              "खऱ्या ॲपवर बनावट बँक लॉगिन दाखवण्यासाठी वापरले जाते."), ["SYSTEM_ALERT_WINDOW"])
    if not info.launcher or _dex_has(strs, "setComponentEnabledSetting"):
        add("hidden_icon", 15 if not info.launcher else 10, T("Hides its icon after install", "इंस्टॉल के बाद अपना आइकन छिपाता है", "इन्स्टॉलनंतर स्वतःचा आयकॉन लपवते"),
            T("You would not see it on the home screen, so you would not know to remove it.",
              "होम स्क्रीन पर नहीं दिखेगा, इसलिए आपको हटाने का पता नहीं चलेगा।", "होम स्क्रीनवर दिसणार नाही, त्यामुळे काढायचे लक्षात येणार नाही."),
            ["no launcher activity" if not info.launcher else "setComponentEnabledSetting in code"])
    if P + "REQUEST_INSTALL_PACKAGES" in perms or info.nested_apks:
        add("dropper", 12, T("Installs other apps", "दूसरे ऐप इंस्टॉल करता है", "इतर ॲप्स इन्स्टॉल करते"),
            T("It can install a second, hidden app. Many campaigns use a harmless-looking first app to drop the real malware.",
              "यह दूसरा छिपा ऐप इंस्टॉल कर सकता है। कई अभियानों में पहला ऐप सिर्फ़ असली मैलवेयर डालने के लिए होता है।",
              "हे दुसरे लपलेले ॲप इन्स्टॉल करू शकते. अनेक मोहिमांत पहिले ॲप फक्त खरे मालवेअर टाकण्यासाठी असते."),
            (["REQUEST_INSTALL_PACKAGES"] if P + "REQUEST_INSTALL_PACKAGES" in perms else []) + info.nested_apks)
    if _dex_has(strs, "DexClassLoader", "InMemoryDexClassLoader"):
        add("dynamic_code", 10, T("Loads hidden code later", "बाद में छिपा कोड लोड करता है", "नंतर लपलेला कोड लोड करते"),
            T("What it does can change after you install it, which hides it from scanners.",
              "इंस्टॉल के बाद इसका काम बदल सकता है, जिससे यह स्कैनर से छिपता है।", "इन्स्टॉलनंतर याचे काम बदलू शकते, त्यामुळे स्कॅनरपासून लपते."),
            ["DexClassLoader"])
    calls = perms & {P + "CALL_PHONE", P + "PROCESS_OUTGOING_CALLS", P + "READ_CALL_LOG"}
    fwd = [u for u in USSD_FORWARD if u in joined]
    if fwd:
        add("call_forward", 20, T("Can forward your calls to the scammer", "आपकी कॉल धोखेबाज़ को फ़ॉरवर्ड कर सकता है", "तुमचे कॉल फसवणूक करणाऱ्याकडे वळवू शकते"),
            T("It contains call-forwarding codes. Banks then call or send voice OTPs to the scammer instead of you.",
              "इसमें कॉल फ़ॉरवर्डिंग कोड हैं। फिर बैंक की कॉल या वॉइस OTP आपकी जगह धोखेबाज़ को जाती है।",
              "यात कॉल फॉरवर्डिंग कोड आहेत. मग बँकेचे कॉल किंवा व्हॉइस OTP तुमच्याऐवजी फसवणूक करणाऱ्याकडे जातात."),
            fwd + sorted(p.replace(P, "") for p in calls))
    elif calls:
        add("calls", 5, T("Can make or watch phone calls", "कॉल कर या देख सकता है", "कॉल करू किंवा पाहू शकते"),
            T("Rarely needed by an invitation, bill or status app.", "निमंत्रण, बिल या स्टेटस ऐप को इसकी शायद ही ज़रूरत होती है।",
              "निमंत्रण, बिल किंवा स्टेटस ॲपला याची क्वचितच गरज असते."), sorted(p.replace(P, "") for p in calls))

    if P + "READ_CONTACTS" in perms and P + "INTERNET" in perms:
        add("contacts", 8, T("Can copy your contact list", "आपकी संपर्क सूची कॉपी कर सकता है", "तुमची संपर्क यादी कॉपी करू शकते"),
            T("Your contacts can be uploaded and then targeted with the same scam.", "आपके संपर्क अपलोड होकर उसी धोखे का निशाना बन सकते हैं।",
              "तुमचे संपर्क अपलोड होऊन त्याच फसवणुकीचे लक्ष्य बनू शकतात."), ["READ_CONTACTS", "INTERNET"])
    if P + "READ_PHONE_STATE" in perms or _dex_has(strs, "getLine1Number", "getSimSerialNumber", "getDeviceId"):
        add("phone_identity", 5, T("Reads your phone number and SIM details", "आपका फ़ोन नंबर और SIM जानकारी पढ़ता है", "तुमचा फोन नंबर आणि SIM माहिती वाचते"),
            T("Used to tie stolen OTPs to your number and bank account.", "चोरी के OTP को आपके नंबर और खाते से जोड़ने के लिए।",
              "चोरलेले OTP तुमच्या नंबर आणि खात्याशी जोडण्यासाठी."),
            ["READ_PHONE_STATE" if P + "READ_PHONE_STATE" in perms else "getLine1Number in code"])

    # ---- attacker infrastructure
    if tokens or tg_api:
        add("telegram", 25, T("Sends data to a Telegram bot", "डेटा Telegram बॉट को भेजता है", "डेटा Telegram बॉटला पाठवते"),
            T("A Telegram bot address is built into the app. Indian APK gangs commonly receive stolen SMS and OTPs this way.",
              "ऐप में Telegram बॉट का पता है। भारत के APK गिरोह चोरी के SMS और OTP अक्सर इसी तरह लेते हैं।",
              "ॲपमध्ये Telegram बॉटचा पत्ता आहे. भारतातील APK टोळ्या चोरलेले SMS आणि OTP बहुधा असेच घेतात."),
            iocs["telegram_tokens"] or ["api.telegram.org"])
    if ip_urls or tunnel:
        add("raw_server", 10, T("Talks to a hidden or throwaway server", "छिपे या अस्थायी सर्वर से बात करता है", "लपलेल्या किंवा तात्पुरत्या सर्व्हरशी बोलते"),
            T("It contacts a bare IP address or a free hosting/tunnel service instead of a company website.",
              "यह कंपनी वेबसाइट की जगह सीधे IP पते या मुफ़्त होस्टिंग से जुड़ता है।", "हे कंपनीच्या वेबसाइटऐवजी थेट IP पत्त्याशी किंवा मोफत होस्टिंगशी जोडते."),
            (ip_urls + tunnel)[:4])

    # ---- social engineering
    label = (info.label or "").lower()
    name_text = re.sub(r"[._\-]+", " ", f"{label} {filename.lower()} {info.package.lower()}")
    claimed = [b for b in BRANDS if re.search(r"\b" + re.escape(b) + r"\b", name_text)]
    official = {p for b in claimed for p in BRANDS[b]}
    if claimed and info.package not in official:
        add("impersonation", 25, T(f"Pretends to be {claimed[0].upper()}", f"{claimed[0].upper()} होने का दिखावा करता है", f"{claimed[0].upper()} असल्याचे भासवते"),
            T("Its name uses a bank or government brand, but it is not that brand's official app. Real bank and government apps come from the Play Store, never as a file on WhatsApp.",
              "इसके नाम में बैंक या सरकारी ब्रांड है, पर यह उनका आधिकारिक ऐप नहीं है। असली बैंक और सरकारी ऐप Play Store से आते हैं, WhatsApp पर फ़ाइल बनकर कभी नहीं।",
              "याच्या नावात बँक किंवा सरकारी ब्रँड आहे, पण हे त्यांचे अधिकृत ॲप नाही. खरी बँक व सरकारी ॲप्स Play Store वरून येतात, WhatsApp वर फाइल म्हणून कधीच नाही."),
            [f"name: {info.label}", f"package: {info.package}"] + ([f"official: {', '.join(sorted(official))}"] if official else []))
    lures = [w for w in LURES if re.search(r"\b" + re.escape(w) + r"s?\b", name_text)]
    if lures:
        add("lure", 10, T("Uses a common scam lure", "आम धोखाधड़ी वाला लालच/डर इस्तेमाल करता है", "नेहमीचे फसवणुकीचे आमिष वापरते"),
            T("Wedding invites, traffic challans, KYC, bills and subsidies are the most common names for scam APKs sent on WhatsApp.",
              "शादी का निमंत्रण, चालान, KYC, बिल और सब्सिडी WhatsApp पर भेजे जाने वाले धोखे वाले APK के सबसे आम नाम हैं।",
              "लग्नाचे निमंत्रण, चलान, KYC, बिल आणि अनुदान ही WhatsApp वर पाठवल्या जाणाऱ्या फसव्या APK ची सर्वात सामान्य नावे आहेत."),
            lures[:4])
    targets = sorted(p for p in BANK_PACKAGES if p in joined)
    if len(targets) >= 3 or (P + "QUERY_ALL_PACKAGES" in perms and targets):
        add("bank_targets", 15, T("Looks for your banking apps", "आपके बैंकिंग ऐप ढूँढता है", "तुमची बँकिंग ॲप्स शोधते"),
            T(f"It contains the IDs of {len(targets)} Indian banking/UPI apps, a sign it waits for you to open them.",
              f"इसमें {len(targets)} भारतीय बैंक/UPI ऐप की पहचान है, यानी यह उनके खुलने का इंतज़ार करता है।",
              f"यात {len(targets)} भारतीय बँक/UPI ॲप्सची ओळख आहे, म्हणजे ते उघडण्याची वाट पाहते."), targets[:6])
    secrets = [w for w in SECRET_WORDS if w in low]
    if len(secrets) >= 2:
        add("asks_secrets", 12, T("Asks for PINs, card or OTP", "PIN, कार्ड या OTP माँगता है", "PIN, कार्ड किंवा OTP मागते"),
            T("Its screens ask for secrets no genuine invite, bill or KYC app needs.", "इसकी स्क्रीन ऐसी गुप्त जानकारी माँगती हैं जो किसी असली ऐप को नहीं चाहिए।",
              "याच्या स्क्रीन अशी गुप्त माहिती मागतात जी कोणत्याही खऱ्या ॲपला लागत नाही."), secrets[:5])
    if upi:
        add("upi_id", 8, T("Has a UPI ID built in", "इसमें UPI ID लिखा है", "यात UPI ID लिहिलेला आहे"),
            T("A payment address inside an app can be where money is collected.", "ऐप के अंदर भुगतान पता पैसा लेने की जगह हो सकता है।",
              "ॲपमधील पेमेंट पत्ता पैसे गोळा करण्याचे ठिकाण असू शकतो."), upi[:3])

    # ---- packaging and signing
    if not info.certs:
        add("unsigned", 15, T("Not signed", "हस्ताक्षरित नहीं", "स्वाक्षरी नाही"),
            T("Android will not install it as-is; someone may be testing or repacking it.", "Android इसे ऐसे इंस्टॉल नहीं करेगा।",
              "Android हे असे इन्स्टॉल करणार नाही."), ["no certificate"])
    else:
        c = info.certs[0]
        weak = c["debug"] or (not c["subject"]["O"] and len(c["subject"]["CN"]) <= 10) or c["valid_years"] < 3
        if weak:
            add("weak_signer", 6, T("Signed by an unnamed developer", "बिना पहचान वाले डेवलपर का हस्ताक्षर", "ओळख नसलेल्या डेव्हलपरची स्वाक्षरी"),
                T("The signing certificate names no real company (or is a debug or short-lived key).",
                  "हस्ताक्षर प्रमाणपत्र में कोई असली कंपनी नहीं है (या यह डिबग/कम समय की चाबी है)।",
                  "स्वाक्षरी प्रमाणपत्रात कोणतीही खरी कंपनी नाही (किंवा ही डीबग/कमी काळाची की आहे)."),
                [c["subject_text"] or "(empty subject)", f"valid {c['valid_years']} years"])
    if info.debuggable or info.cleartext:
        add("hygiene", 3, T("Careless build settings", "लापरवाह बिल्ड सेटिंग", "निष्काळजी बिल्ड सेटिंग"),
            T("Debug mode or unencrypted traffic is on; real store apps rarely ship like this.",
              "डिबग मोड या बिना एन्क्रिप्शन ट्रैफ़िक चालू है।", "डीबग मोड किंवा एन्क्रिप्शनशिवाय ट्रॅफिक चालू आहे."),
            [x for x, on in (("debuggable", info.debuggable), ("cleartext traffic", info.cleartext)) if on])
    return f, iocs


def rules_score(findings):
    return min(100, sum(x["weight"] for x in findings))
