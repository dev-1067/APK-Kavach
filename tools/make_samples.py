"""Builds INERT test APKs for demos and tests.

Each file is a real APK container (binary manifest, optional resources.arsc, a DEX holding only a
string table, and a JAR signature), but it contains NO executable code, so it cannot run or harm
anything. The permission patterns and strings imitate public reports on 2025 Indian WhatsApp APK
campaigns (fake wedding invites, RTO e-challan, bank KYC, PM-Kisan). All network indicators use
reserved test ranges (203.0.113.0/24, *.example) and a fake, non-working Telegram token.

    python tools/make_samples.py        -> samples/*.apk
"""
import datetime as dt
import hashlib
import io
import struct
import sys
import zipfile
import zlib
from base64 import b64encode
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs7
from cryptography.x509.oid import NameOID

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kavach.apk import ATTR_IDS, ANDROID_NS  # noqa: E402

OUT = ROOT / "samples"
FIXED = dt.datetime(2025, 3, 1, tzinfo=dt.timezone.utc)
FAKE_TOKEN = "7400112233:" + ("AAHkavachDemoNotARealToken" + "0" * 35)[:35]
NAME2ID = {v: k for k, v in ATTR_IDS.items()}


# ------------------------------------------------------------------ binary XML writer
def _pool(strings):
    data, offs = b"", []
    for s in strings:
        offs.append(len(data))
        e = s.encode("utf-16-le")
        data += struct.pack("<H", len(e) // 2) + e + b"\0\0"
    data += b"\0" * (-len(data) % 4)
    hsize = 28
    body = struct.pack(f"<{len(offs)}I", *offs) + data
    start = hsize + 4 * len(offs)
    return struct.pack("<HHIIIIII", 0x0001, hsize, hsize + len(body), len(strings), 0, 0, start, 0) + body


def axml(tree):
    """tree = (tag, {attr: value}, [children]); 'android:x' attributes get the android namespace."""
    attr_names, others = [], []

    def walk(t):
        tag, attrs, kids = t
        others.append(tag)
        for k, v in attrs.items():
            n = k.split(":", 1)[-1]
            if k.startswith("android:") and n not in attr_names:
                attr_names.append(n)
            elif not k.startswith("android:"):
                others.append(n)
            if isinstance(v, str):
                others.append(v)
        for c in kids:
            walk(c)
    walk(tree)
    strings = list(attr_names)
    for s in ["android", ANDROID_NS] + others:
        if s not in strings:
            strings.append(s)
    idx = {s: i for i, s in enumerate(strings)}
    resmap = [NAME2ID.get(n, 0) for n in attr_names]
    chunks = [_pool(strings), struct.pack("<HHI", 0x0180, 8, 8 + 4 * len(resmap)) + struct.pack(f"<{len(resmap)}I", *resmap),
              struct.pack("<HHIIIII", 0x0100, 16, 24, 1, 0xFFFFFFFF, idx["android"], idx[ANDROID_NS])]

    def emit(t):
        tag, attrs, kids = t
        ab = b""
        for k, v in attrs.items():
            n = k.split(":", 1)[-1]
            ns = idx[ANDROID_NS] if k.startswith("android:") else 0xFFFFFFFF
            if isinstance(v, bool):
                raw, typ, data = 0xFFFFFFFF, 0x12, 0xFFFFFFFF if v else 0
            elif isinstance(v, int):
                raw, typ, data = 0xFFFFFFFF, 0x10, v & 0xFFFFFFFF
            elif isinstance(v, str) and v.startswith("@0x"):
                raw, typ, data = 0xFFFFFFFF, 0x01, int(v[3:], 16)
            else:
                raw, typ, data = idx[v], 0x03, idx[v]
            ab += struct.pack("<IIIHBBI", ns, idx[n], raw, 8, 0, typ, data)
        cnt = len(attrs)
        size = 16 + 20 + len(ab)
        chunks.append(struct.pack("<HHIII", 0x0102, 16, size, 1, 0xFFFFFFFF) +
                      struct.pack("<IIHHHHHH", 0xFFFFFFFF, idx[tag], 20, 20, cnt, 0, 0, 0) + ab)
        for c in kids:
            emit(c)
        chunks.append(struct.pack("<HHIIIII", 0x0103, 16, 24, 1, 0xFFFFFFFF, 0xFFFFFFFF, idx[tag]))
    emit(tree)
    chunks.append(struct.pack("<HHIIIII", 0x0101, 16, 24, 1, 0xFFFFFFFF, idx["android"], idx[ANDROID_NS]))
    body = b"".join(chunks)
    return struct.pack("<HHI", 0x0003, 8, 8 + len(body)) + body


# ------------------------------------------------------------------ resources.arsc writer (string resources only)
def arsc(values):
    """values: list of strings -> resource ids 0x7f010000 + i."""
    g = _pool(values)
    tpool, kpool = _pool(["string"]), _pool([f"s{i}" for i in range(len(values))])
    n = len(values)
    spec = struct.pack("<HHIBBHI", 0x0202, 16, 16 + 4 * n, 1, 0, 0, n) + b"\0" * (4 * n)
    cfg = struct.pack("<I", 64) + b"\0" * 60
    hsize = 20 + 64
    offs = struct.pack(f"<{n}I", *[16 * i for i in range(n)])
    entries = b"".join(struct.pack("<HHI", 8, 0, i) + struct.pack("<HBBI", 8, 0, 0x03, i) for i in range(n))
    ty = struct.pack("<HHIBBHII", 0x0201, hsize, hsize + len(offs) + len(entries), 1, 0, 0, n, hsize + len(offs)) + cfg + offs + entries
    phs = 288
    name = "com.kavach.sample".encode("utf-16-le").ljust(256, b"\0")
    pbody = tpool + kpool + spec + ty
    pkg = struct.pack("<HHII", 0x0200, phs, phs + len(pbody), 0x7F) + name + struct.pack("<IIIII", phs, 1, phs + len(tpool), n, 0) + pbody
    body = g + pkg
    return struct.pack("<HHII", 0x0002, 12, 12 + len(body), 1) + body


# ------------------------------------------------------------------ minimal DEX (string table only, no classes)
def _uleb(n):
    out = b""
    while True:
        b = n & 0x7F; n >>= 7
        out += bytes([b | (0x80 if n else 0)])
        if not n:
            return out


def dex(strings):
    strings = sorted(set(strings))
    n = len(strings)
    data_off = 0x70 + 4 * n
    data, ids = b"", []
    for s in strings:
        ids.append(data_off + len(data))
        data += _uleb(len(s)) + s.encode("utf-8") + b"\0"
    size = data_off + len(data)
    hdr = bytearray(0x70)
    hdr[0:8] = b"dex\n035\0"
    struct.pack_into("<IIIIII", hdr, 32, size, 0x70, 0x12345678, 0, 0, 0)
    struct.pack_into("<II", hdr, 0x38, n, 0x70)
    struct.pack_into("<I", hdr, 0x68, len(data))
    struct.pack_into("<I", hdr, 0x6C, data_off)
    body = bytes(hdr) + struct.pack(f"<{n}I", *ids) + data
    body = body[:12] + hashlib.sha1(body[32:]).digest() + body[32:]
    return body[:8] + struct.pack("<I", zlib.adler32(body[12:])) + body[12:]


# ------------------------------------------------------------------ signing
_KEYS = {}


def dev_cert(cn, org, years):
    if cn in _KEYS:
        return _KEYS[cn]
    seed = int(hashlib.sha256(cn.encode()).hexdigest()[:8], 16)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)] + ([x509.NameAttribute(NameOID.ORGANIZATION_NAME, org)] if org else []))
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(seed).not_valid_before(FIXED).not_valid_after(FIXED + dt.timedelta(days=int(365.25 * years)))
            .sign(key, hashes.SHA256()))
    _KEYS[cn] = (key, cert)
    return key, cert


def sign_v1(files, key, cert):
    mf = "Manifest-Version: 1.0\r\nCreated-By: APK Kavach sample builder\r\n\r\n"
    sf_entries = ""
    for n, b in files.items():
        entry = f"Name: {n}\r\nSHA-256-Digest: {b64encode(hashlib.sha256(b).digest()).decode()}\r\n\r\n"
        mf += entry
        sf_entries += f"Name: {n}\r\nSHA-256-Digest: {b64encode(hashlib.sha256(entry.encode()).digest()).decode()}\r\n\r\n"
    sf = ("Signature-Version: 1.0\r\nCreated-By: APK Kavach sample builder\r\n"
          f"SHA-256-Digest-Manifest: {b64encode(hashlib.sha256(mf.encode()).digest()).decode()}\r\n\r\n" + sf_entries)
    sig = (pkcs7.PKCS7SignatureBuilder().set_data(sf.encode()).add_signer(cert, key, hashes.SHA256())
           .sign(serialization.Encoding.DER, [pkcs7.PKCS7Options.DetachedSignature]))
    return {"META-INF/MANIFEST.MF": mf.encode(), "META-INF/CERT.SF": sf.encode(), "META-INF/CERT.RSA": sig}


def v2_block(cert):
    """A structurally valid APK Signing Block carrying the certificate (demo: not a verifiable signature)."""
    def lp(b):
        return struct.pack("<I", len(b)) + b
    der = cert.public_bytes(serialization.Encoding.DER)
    signed = lp(b"") + lp(lp(der)) + lp(b"")
    signer = lp(signed) + lp(b"") + lp(b"")
    val = lp(lp(signer))
    pair = struct.pack("<QI", 4 + len(val), 0x7109871A) + val
    size = len(pair) + 8 + 16
    return struct.pack("<Q", size) + pair + struct.pack("<Q", size) + b"APK Sig Block 42"


def build(path, manifest, dex_strings=(), arsc_values=None, extra=None, signer=("Shree Labs", "Shree Labs", 25), v2=False):
    files = {"AndroidManifest.xml": axml(manifest)}
    if arsc_values:
        files["resources.arsc"] = arsc(arsc_values)
    files["classes.dex"] = dex(list(dex_strings) + ["Lcom/kavach/sample/Inert;", "INERT TEST SAMPLE - NO CODE"])
    files.update(extra or {})
    key, cert = dev_cert(*signer)
    files.update(sign_v1(files, key, cert))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items():
            zi = zipfile.ZipInfo(n, date_time=(2025, 3, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, b)
    data = buf.getvalue()
    if v2:                                         # splice a signing block before the central directory
        e = data.rfind(b"PK\x05\x06")
        cd = struct.unpack_from("<I", data, e + 16)[0]
        blk = v2_block(cert)
        data = data[:cd] + blk + data[cd:e] + data[e:e + 16] + struct.pack("<I", cd + len(blk)) + data[e + 20:]
    path.write_bytes(data)


# ------------------------------------------------------------------ manifests
P = "android.permission."


def man(pkg, label, perms, comps, vname="1.0", vcode=1, app_extra=None):
    return ("manifest", {"android:versionCode": vcode, "android:versionName": vname, "package": pkg},
            [("uses-sdk", {"android:minSdkVersion": 24, "android:targetSdkVersion": 34}, [])] +
            [("uses-permission", {"android:name": p if "." in p else P + p}, []) for p in perms] +
            [("application", {"android:label": label, **(app_extra or {})}, comps)])


def launcher(name):
    return ("activity", {"android:name": name, "android:exported": True},
            [("intent-filter", {}, [("action", {"android:name": "android.intent.action.MAIN"}, []),
                                    ("category", {"android:name": "android.intent.category.LAUNCHER"}, [])])])


def activity(name):
    return ("activity", {"android:name": name, "android:exported": False}, [])


def sms_receiver(name, prio=999):
    return ("receiver", {"android:name": name, "android:exported": True, "android:permission": P + "BROADCAST_SMS"},
            [("intent-filter", {"android:priority": prio}, [("action", {"android:name": "android.provider.Telephony.SMS_RECEIVED"}, [])])])


def boot_receiver(name):
    return ("receiver", {"android:name": name, "android:exported": True},
            [("intent-filter", {}, [("action", {"android:name": "android.intent.action.BOOT_COMPLETED"}, [])])])


def service(name, perm, action):
    return ("service", {"android:name": name, "android:exported": True, "android:permission": P + perm},
            [("intent-filter", {}, [("action", {"android:name": action}, [])])])


SMS_API = ["Landroid/telephony/SmsManager;", "sendTextMessage", "Landroid/telephony/SmsMessage;", "createFromPdu", "getMessageBody",
           "getOriginatingAddress"]
GANG = ("Android", "", 30)                         # same throwaway certificate across two lures -> one campaign


SAMPLES = {
    "pocket_calculator.apk": dict(manifest=man("com.shreelabs.calc", "Pocket Calculator", [], [launcher(".Main")]),
                                  dex_strings=["Lcom/shreelabs/calc/Main;", "Calculator", "evaluate"]),
    "daily_notes.apk": dict(manifest=man("com.shreelabs.notes", "@0x7f010000", ["INTERNET", "POST_NOTIFICATIONS"], [launcher(".Notes")], "2.3", 23),
                            arsc_values=["Daily Notes"], dex_strings=["https://notes.shreelabs.example/sync", "Lcom/shreelabs/notes/Notes;"], v2=True),
    "family_photos.apk": dict(manifest=man("com.parivar.photos", "Parivar Photos", ["READ_MEDIA_IMAGES", "CAMERA", "INTERNET"], [launcher(".Gallery")]),
                              dex_strings=["Lcom/parivar/photos/Gallery;", "https://photos.parivar.example/upload"],
                              signer=("Parivar Apps", "Parivar Apps LLP", 27)),
    "wedding_invitation.apk": dict(
        manifest=man("com.invite.card.view", "@0x7f010000", ["RECEIVE_SMS", "READ_SMS", "SEND_SMS", "INTERNET", "READ_PHONE_STATE", "RECEIVE_BOOT_COMPLETED",
                                                             "READ_CONTACTS"],
                     [activity(".Card"), sms_receiver(".SmsIn"), boot_receiver(".Boot")]),
        arsc_values=["Wedding Invitation 💌"],
        dex_strings=SMS_API + ["https://api.telegram.org/bot" + FAKE_TOKEN + "/sendMessage", "chat_id", "setComponentEnabledSetting",
                               "Landroid/content/pm/PackageManager;", "getLine1Number", "You are invited! Open the card"],
        signer=GANG),
    "pm_kisan_status.apk": dict(
        manifest=man("com.kisan.status.check", "PM Kisan Status", ["RECEIVE_SMS", "READ_SMS", "CALL_PHONE", "READ_PHONE_STATE", "INTERNET"],
                     [launcher(".Status"), sms_receiver(".SmsIn", 1000)]),
        dex_strings=SMS_API + ["https://api.telegram.org/bot" + FAKE_TOKEN + "/sendMessage", "tel:*21*", "Enter Aadhaar number",
                               "Enter OTP", "PM Kisan 2000 instalment"],
        signer=GANG),
    "rto_echallan.apk": dict(
        manifest=man("com.echallan.pay.online", "RTO E-Challan", ["RECEIVE_SMS", "READ_SMS", "INTERNET", "SYSTEM_ALERT_WINDOW",
                                                                  "REQUEST_INSTALL_PACKAGES", "FOREGROUND_SERVICE"],
                     [launcher(".Pay"), sms_receiver(".SmsIn")]),
        dex_strings=SMS_API + ["https://challan-pay-7f3a.firebaseio.example/victims.json", "Ldalvik/system/DexClassLoader;",
                               "Enter card number", "CVV", "ATM PIN", "Pay fine Rs 500"],
        extra={"assets/update.apk": b"PK\x05\x06" + b"\0" * 18},
        signer=("challan", "", 2)),
    "sbi_kyc_update.apk": dict(
        manifest=man("com.sbi.kyc.update2", "SBI YONO KYC Update", ["INTERNET", "SYSTEM_ALERT_WINDOW", "QUERY_ALL_PACKAGES", "READ_SMS",
                                                                     "RECEIVE_SMS", "FOREGROUND_SERVICE"],
                     [launcher(".Kyc"),
                      service(".Acc", "BIND_ACCESSIBILITY_SERVICE", "android.accessibilityservice.AccessibilityService"),
                      service(".Notif", "BIND_NOTIFICATION_LISTENER_SERVICE", "android.service.notification.NotificationListenerService")],
                     app_extra={"android:usesCleartextTraffic": True, "android:debuggable": True}),
        dex_strings=["Landroid/accessibilityservice/AccessibilityService;", "performGlobalAction", "getInstalledPackages",
                     "http://203.0.113.45:8080/panel/upload", "Enter UPI PIN", "Enter ATM PIN", "Your KYC is pending, account will be blocked",
                     "com.sbi.lotusintouch", "com.csam.icici.bank.imobile", "com.snapwork.hdfc", "com.axis.mobile", "com.phonepe.app",
                     "net.one97.paytm", "com.google.android.apps.nbu.paisa.user"],
        signer=("Android Debug", "Android", 30)),
    "electricity_bill.apk": dict(
        manifest=man("com.bill.update.mseb", "Electricity Bill Update", ["INTERNET", "READ_CONTACTS", "READ_PHONE_STATE", "CAMERA"],
                     [launcher(".Bill")]),
        dex_strings=["https://bill-update.example/api/contacts", "Your electricity will be cut tonight", "getLine1Number"],
        signer=("bill", "", 5)),
}


def main():
    OUT.mkdir(exist_ok=True)
    for name, spec in SAMPLES.items():
        build(OUT / name, **spec)
        print("built", name, (OUT / name).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
