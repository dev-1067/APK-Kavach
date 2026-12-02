"""Scans one APK: reads it, runs the rules and the trained permission model, and returns a verdict
with reasons in English, Hindi and Marathi."""
import time

from kavach import model, rules
from kavach.apk import read_apk

VERDICT = {
    "dangerous": {"en": "Dangerous. Do not install. Delete this file.", "hi": "ख़तरनाक। इंस्टॉल न करें। यह फ़ाइल हटा दें।",
                  "mr": "धोकादायक. इन्स्टॉल करू नका. ही फाइल हटवा."},
    "suspicious": {"en": "Suspicious. Do not install unless you are sure who made it.", "hi": "संदिग्ध। जब तक बनाने वाले का पक्का पता न हो, इंस्टॉल न करें।",
                   "mr": "संशयास्पद. बनवणाऱ्याची खात्री नसेल तर इन्स्टॉल करू नका."},
    "low": {"en": "No major red flags found. Still, install apps only from the Play Store.",
            "hi": "कोई बड़ा ख़तरा नहीं मिला। फिर भी ऐप सिर्फ़ Play Store से इंस्टॉल करें।",
            "mr": "मोठा धोका आढळला नाही. तरीही ॲप्स फक्त Play Store वरूनच इन्स्टॉल करा."},
}
P = "android.permission."
DANGEROUS_PERMS = {"READ_SMS", "RECEIVE_SMS", "SEND_SMS", "READ_CALL_LOG", "CALL_PHONE", "PROCESS_OUTGOING_CALLS", "READ_CONTACTS",
                   "READ_PHONE_STATE", "SYSTEM_ALERT_WINDOW", "REQUEST_INSTALL_PACKAGES", "QUERY_ALL_PACKAGES", "RECORD_AUDIO", "CAMERA",
                   "ACCESS_FINE_LOCATION", "READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE", "RECEIVE_BOOT_COMPLETED", "GET_ACCOUNTS"}


def combine(rule_score, ml_p, known_bad=False):
    """Final 0-100 risk: mostly the explainable rules, nudged by the trained model."""
    if known_bad:
        return 100
    return int(round(min(100, 0.75 * rule_score + 25 * ml_p)))


def verdict_of(score):
    return "dangerous" if score >= 60 else "suspicious" if score >= 25 else "low"


def scan_bytes(data: bytes, filename: str = "", known_bad=None):
    t0 = time.perf_counter()
    info = read_apk(data)
    findings, iocs = rules.evaluate(info, filename)
    rs = rules.rules_score(findings)
    ml_p, ml_known = model.score(info.permissions)
    kb = (known_bad or (lambda h: None))(info.sha256)
    score = combine(rs, ml_p, bool(kb))
    v = verdict_of(score)
    findings.sort(key=lambda x: -x["weight"])
    perms = [{"name": p.replace(P, "") if p.startswith(P) else p, "full": p,
              "risky": p.startswith(P) and p.replace(P, "") in DANGEROUS_PERMS} for p in info.permissions]
    return {
        "file": {"name": filename, "size": info.size, "sha256": info.sha256, "md5": info.md5},
        "app": {"package": info.package, "label": info.label, "version": info.version_name, "version_code": info.version_code,
                "min_sdk": info.min_sdk, "target_sdk": info.target_sdk, "launcher": info.launcher, "dex": info.dex_count,
                "files": info.files, "native_libs": len(info.native_libs), "components": {k: len(v) for k, v in info.components.items()}},
        "permissions": perms, "certs": info.certs, "schemes": info.schemes, "warnings": info.warnings,
        "findings": findings, "iocs": iocs,
        "score": score, "verdict": v, "headline": VERDICT[v],
        "engine": {"rules": rs, "model_probability": round(ml_p, 4), "model_known_permissions": ml_known,
                   "known_bad": kb, "ms": round((time.perf_counter() - t0) * 1000, 1)},
    }
