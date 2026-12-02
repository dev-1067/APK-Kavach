"""Parser, rules, scanner and model tests.   pytest -q"""
import io
import json
import zipfile
from pathlib import Path

import pytest

from kavach import model, rules
from kavach.apk import ApkError, parse_axml, read_apk
from kavach.scanner import combine, scan_bytes, verdict_of

ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "samples"


def load(name):
    return (S / name).read_bytes()


EXPECTED = {"pocket_calculator.apk": "low", "daily_notes.apk": "low", "family_photos.apk": "low", "electricity_bill.apk": "suspicious",
            "wedding_invitation.apk": "dangerous", "pm_kisan_status.apk": "dangerous", "rto_echallan.apk": "dangerous", "sbi_kyc_update.apk": "dangerous"}


@pytest.mark.parametrize("name,verdict", EXPECTED.items())
def test_sample_verdicts(name, verdict):
    r = scan_bytes(load(name), name)
    assert r["verdict"] == verdict, (name, r["score"], [f["id"] for f in r["findings"]])


def test_manifest_fields_and_resource_label():
    i = read_apk(load("daily_notes.apk"))
    assert i.package == "com.shreelabs.notes" and i.label == "Daily Notes"          # label is a resources.arsc reference
    assert i.version_name == "2.3" and i.version_code == 23 and i.min_sdk == 24 and i.target_sdk == 34
    assert i.launcher and "android.permission.INTERNET" in i.permissions
    assert i.schemes == ["v1", "v2"] and i.certs[0]["subject"]["CN"] == "Shree Labs"


def test_hidden_icon_sms_priority_and_unicode_label():
    i = read_apk(load("wedding_invitation.apk"))
    assert not i.launcher and i.sms_receiver_priority == 999 and i.label.startswith("Wedding Invitation")


def test_telegram_token_inside_url_is_found_and_masked():
    r = scan_bytes(load("wedding_invitation.apk"), "wedding_invitation.apk")
    assert len(r["iocs"]["telegram_token_hashes"]) == 1 and "…" in r["iocs"]["telegram_tokens"][0]
    assert any(f["id"] == "telegram" for f in r["findings"])


def test_word_boundaries_for_brands_and_lures():
    class Info:  # minimal stand-in
        permissions, strings, components, launcher, sms_receiver_priority = [], [], {}, True, 0
        nested_apks, certs, debuggable, cleartext = [], [{"debug": False, "subject": {"O": "Acme Ltd", "CN": "Acme Mobile"}, "valid_years": 25, "subject_text": "CN=Acme"}], False, False
        label, package = "Portfolio Tracker", "com.acme.portfolio"
    ids = [f["id"] for f in rules.evaluate(Info(), "portfolio.apk")[0]]
    assert "impersonation" not in ids and "lure" not in ids          # "rto" inside "portfolio" must not match


def test_official_package_is_not_impersonation():
    class Info:
        permissions, strings, components, launcher, sms_receiver_priority = [], [], {}, True, 0
        nested_apks, certs, debuggable, cleartext = [], [{"debug": False, "subject": {"O": "SBI", "CN": "SBI"}, "valid_years": 25, "subject_text": "CN=SBI"}], False, False
        label, package = "YONO SBI", "com.sbi.lotusintouch"
    assert "impersonation" not in [f["id"] for f in rules.evaluate(Info(), "")[0]]


def test_every_finding_has_three_languages():
    for name in EXPECTED:
        for f in scan_bytes(load(name), name)["findings"]:
            for part in ("title", "why"):
                assert set(f[part]) == {"en", "hi", "mr"} and all(f[part].values())


def test_not_a_zip_and_no_manifest_are_rejected():
    with pytest.raises(ApkError, match="not a ZIP"):
        read_apk(b"hello world")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("classes.dex", b"dex\n035\0")
    with pytest.raises(ApkError, match="no AndroidManifest"):
        read_apk(buf.getvalue())


def test_text_manifest_is_rejected():
    with pytest.raises(ApkError):
        parse_axml(b"<manifest package='x'/>")


def test_truncated_manifest_does_not_crash():
    data = load("pocket_calculator.apk")
    z = zipfile.ZipFile(io.BytesIO(data))
    man = z.read("AndroidManifest.xml")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as out:
        out.writestr("AndroidManifest.xml", man[: len(man) // 2])
    try:
        read_apk(buf.getvalue())
    except ApkError:
        pass                                                             # a clean error is fine; an unhandled crash is not


def test_score_combination_and_thresholds():
    assert combine(0, 0) == 0 and combine(100, 1) == 100 and combine(10, 0.2, known_bad=True) == 100
    assert verdict_of(60) == "dangerous" and verdict_of(59) == "suspicious" and verdict_of(25) == "suspicious" and verdict_of(24) == "low"


def test_model_scores_are_probabilities():
    p, known = model.score(["android.permission.READ_SMS", "android.permission.RECEIVE_SMS", "android.permission.SEND_SMS"])
    assert 0 <= p <= 1 and known == 3
    assert model.score([])[1] == 0


def test_reported_metrics_meet_target_and_split_is_grouped():
    m = json.loads((ROOT / "models" / "metrics.json").read_text())
    t = m["test"][m["chosen"]]
    assert t["accuracy"] >= 0.95 and m["dedup_cv"]["mean"] >= 0.95
    assert m["split"]["method"].startswith("grouped")
    assert m["split"]["train"] + m["split"]["val"] + m["split"]["test"] == m["dataset"]["rows"]
