"""Static APK reader written for APK Kavach: binary AndroidManifest (AXML), resources.arsc string
lookup, DEX string tables and signing certificates (v1 JAR and v2/v3 signing block).

Nothing here installs or executes the app. The file is only read as a ZIP archive.
"""
import hashlib
import io
import re
import struct
import zipfile
from dataclasses import dataclass, field

MAX_APK = 80 * 1024 * 1024          # refuse larger uploads
MAX_DEX_STRINGS = 400_000
ANDROID_NS = "http://schemas.android.com/apk/res/android"

# android attribute resource ids, used when an obfuscated manifest strips attribute names
ATTR_IDS = {0x01010001: "label", 0x01010002: "icon", 0x01010003: "name", 0x01010006: "permission",
            0x0101000e: "enabled", 0x0101000f: "debuggable", 0x01010010: "exported", 0x0101001c: "priority",
            0x0101020c: "minSdkVersion", 0x01010270: "targetSdkVersion", 0x0101021b: "versionCode",
            0x0101021c: "versionName", 0x01010280: "allowBackup", 0x010104ec: "usesCleartextTraffic"}


class ApkError(ValueError):
    pass


# --------------------------------------------------------------------------- string pools
def _string_pool(buf, off):
    """Parses a ResStringPool chunk at `off`; returns the list of strings."""
    _t, hsize, _size = struct.unpack_from("<HHI", buf, off)
    count, _styles, flags, s_start, _ = struct.unpack_from("<IIIII", buf, off + 8)
    utf8 = bool(flags & 0x100)
    offs = struct.unpack_from(f"<{count}I", buf, off + hsize)
    base = off + s_start
    out = []
    for o in offs:
        p = base + o
        try:
            if utf8:
                n = buf[p]; p += 2 if n & 0x80 else 1                       # utf-16 length (skipped)
                n = buf[p]
                if n & 0x80:
                    n = ((n & 0x7F) << 8) | buf[p + 1]; p += 2
                else:
                    p += 1
                out.append(bytes(buf[p:p + n]).decode("utf-8", "replace"))
            else:
                n = struct.unpack_from("<H", buf, p)[0]; p += 2
                if n & 0x8000:
                    n = ((n & 0x7FFF) << 16) | struct.unpack_from("<H", buf, p)[0]; p += 2
                out.append(bytes(buf[p:p + 2 * n]).decode("utf-16-le", "replace"))
        except (IndexError, struct.error):
            out.append("")
    return out


# --------------------------------------------------------------------------- binary XML
def parse_axml(buf):
    """Decodes a binary Android XML document into nested dicts {tag, attrs, children}."""
    if len(buf) < 8 or struct.unpack_from("<H", buf, 0)[0] != 0x0003:
        raise ApkError("AndroidManifest.xml is not binary XML")
    strings, resmap = [], []
    root = {"tag": "#root", "attrs": {}, "children": []}
    stack = [root]
    off = struct.unpack_from("<H", buf, 2)[0]
    end = min(len(buf), struct.unpack_from("<I", buf, 4)[0] or len(buf))
    while off + 8 <= end:
        ctype, hsize, csize = struct.unpack_from("<HHI", buf, off)
        if csize < 8 or off + csize > len(buf):
            break
        if ctype == 0x0001:
            strings = _string_pool(buf, off)
        elif ctype == 0x0180:
            resmap = list(struct.unpack_from(f"<{(csize - hsize) // 4}I", buf, off + hsize))
        elif ctype == 0x0102:
            ext = off + hsize
            _ns, name, a_start, a_size, a_count = struct.unpack_from("<IIHHH", buf, ext)
            el = {"tag": _s(strings, name), "attrs": {}, "children": []}
            for i in range(a_count):
                a = ext + a_start + i * a_size
                _ans, aname, raw, _vs, _r0, vtype, data = struct.unpack_from("<IIIHBBI", buf, a)
                key = _s(strings, aname)
                if (not key or ":" in key) and aname < len(resmap):
                    key = ATTR_IDS.get(resmap[aname], key)
                el["attrs"][key] = _value(strings, raw, vtype, data)
            stack[-1]["children"].append(el)
            stack.append(el)
        elif ctype == 0x0103 and len(stack) > 1:
            stack.pop()
        off += csize
    kids = root["children"]
    if not kids:
        raise ApkError("manifest has no elements")
    return kids[0]


def _s(strings, i):
    return strings[i] if 0 <= i < len(strings) else ""


def _value(strings, raw, vtype, data):
    if vtype == 0x03:
        return _s(strings, data if raw == 0xFFFFFFFF else raw)
    if vtype == 0x12:
        return data != 0
    if vtype in (0x10, 0x11):
        return data - (1 << 32) if data & 0x80000000 and vtype == 0x10 else data
    if vtype == 0x01:
        return f"@0x{data:08x}"
    if raw != 0xFFFFFFFF:
        return _s(strings, raw)
    return data


# --------------------------------------------------------------------------- resources.arsc
def arsc_strings(buf):
    """Maps resource id -> string value for string resources (default config preferred)."""
    if len(buf) < 12 or struct.unpack_from("<H", buf, 0)[0] != 0x0002:
        return {}
    hsize = struct.unpack_from("<H", buf, 2)[0]
    off, gstrings, out = hsize, [], {}
    while off + 8 <= len(buf):
        ctype, _h, csize = struct.unpack_from("<HHI", buf, off)
        if csize < 8:
            break
        if ctype == 0x0001:
            gstrings = _string_pool(buf, off)
        elif ctype == 0x0200:
            _package(buf, off, csize, gstrings, out)
        off += csize
    return out


def _package(buf, poff, psize, gstrings, out):
    phsize = struct.unpack_from("<H", buf, poff + 2)[0]
    pid = struct.unpack_from("<I", buf, poff + 8)[0]
    off, end = poff + phsize, poff + psize
    while off + 8 <= end:
        ctype, hsize, csize = struct.unpack_from("<HHI", buf, off)
        if csize < 8:
            break
        if ctype == 0x0201:
            tid, flags, _res, count, e_start = struct.unpack_from("<BBHII", buf, off + 8)
            cfg_size = struct.unpack_from("<I", buf, off + 20)[0]
            lang = bytes(buf[off + 20 + 8: off + 20 + 10]) if cfg_size >= 12 else b"\0\0"
            default = lang == b"\0\0"
            idx_base = off + hsize
            pairs = []
            if flags & 0x01:                                           # sparse
                for i in range(count):
                    eidx, eoff = struct.unpack_from("<HH", buf, idx_base + 4 * i)
                    pairs.append((eidx, eoff * 4))
            elif flags & 0x02:                                         # 16-bit offsets
                for i in range(count):
                    o = struct.unpack_from("<H", buf, idx_base + 2 * i)[0]
                    if o != 0xFFFF:
                        pairs.append((i, o * 4))
            else:
                for i in range(count):
                    o = struct.unpack_from("<I", buf, idx_base + 4 * i)[0]
                    if o != 0xFFFFFFFF:
                        pairs.append((i, o))
            for eidx, eoff in pairs:
                p = off + e_start + eoff
                try:
                    esize, eflags = struct.unpack_from("<HH", buf, p)
                    if eflags & 0x0008:                                # compact entry
                        vtype, data = eflags >> 8, struct.unpack_from("<I", buf, p + 4)[0]
                    elif eflags & 0x0001:                              # map entry, not a plain value
                        continue
                    else:
                        _vs, _r0, vtype, data = struct.unpack_from("<HBBI", buf, p + esize)
                except struct.error:
                    continue
                rid = (pid << 24) | (tid << 16) | eidx
                if vtype == 0x03 and 0 <= data < len(gstrings) and (default or rid not in out):
                    out[rid] = gstrings[data]
        off += csize


# --------------------------------------------------------------------------- dex
def _uleb(buf, p):
    r = s = 0
    while True:
        b = buf[p]; p += 1
        r |= (b & 0x7F) << s
        if b < 0x80:
            return r, p
        s += 7


def dex_strings(buf, limit=MAX_DEX_STRINGS):
    if len(buf) < 0x70 or not bytes(buf[:4]) == b"dex\n":
        return []
    n, sid_off = struct.unpack_from("<II", buf, 0x38)
    n = min(n, limit)
    out = []
    for i in range(n):
        try:
            p = struct.unpack_from("<I", buf, sid_off + 4 * i)[0]
            _, p = _uleb(buf, p)
            e = buf.index(b"\0", p)
            out.append(bytes(buf[p:e]).decode("utf-8", "replace"))
        except (ValueError, IndexError, struct.error):
            break
    return out


# --------------------------------------------------------------------------- certificates
def _lp(buf, p):
    n = struct.unpack_from("<I", buf, p)[0]
    return buf[p + 4:p + 4 + n], p + 4 + n


def signing_block_certs(data):
    """DER certificates from the APK Signature Scheme v2/v3 block, if present."""
    tail = data[-65557:]
    i = tail.rfind(b"PK\x05\x06")
    if i < 0:
        return [], []
    cd = struct.unpack_from("<I", tail, i + 16)[0]
    if cd < 32 or data[cd - 16:cd] != b"APK Sig Block 42":
        return [], []
    size = struct.unpack_from("<Q", data, cd - 24)[0]
    start = cd - (size + 8)
    if start < 0:
        return [], []
    p, end, certs, schemes = start + 8, cd - 24, [], []
    while p + 12 <= end:
        ln, bid = struct.unpack_from("<QI", data, p)
        val = data[p + 12:p + 8 + ln]
        if bid in (0x7109871A, 0xF05368C0, 0x1B93AD61):
            schemes.append({0x7109871A: "v2", 0xF05368C0: "v3", 0x1B93AD61: "v3.1"}[bid])
            try:
                signers, _ = _lp(val, 0)
                signer, _ = _lp(signers, 0)
                signed, _ = _lp(signer, 0)
                _digests, q = _lp(signed, 0)
                cseq, _ = _lp(signed, q)
                cert, _ = _lp(cseq, 0)
                if cert:
                    certs.append(bytes(cert))
            except struct.error:
                pass
        p += 8 + ln
    return certs, schemes


def cert_info(der):
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    c = x509.load_der_x509_certificate(der)

    def name(n):
        g = lambda oid: (n.get_attributes_for_oid(oid) or [None])[0]  # noqa: E731
        return {k: (g(o).value if g(o) else "") for k, o in (("CN", NameOID.COMMON_NAME), ("O", NameOID.ORGANIZATION_NAME),
                                                              ("C", NameOID.COUNTRY_NAME))}
    nb, na = c.not_valid_before_utc, c.not_valid_after_utc
    return {"subject": name(c.subject), "issuer": name(c.issuer), "subject_text": c.subject.rfc4514_string(),
            "sha256": hashlib.sha256(der).hexdigest(), "not_before": nb.date().isoformat(), "not_after": na.date().isoformat(),
            "valid_years": round((na - nb).days / 365.25, 1), "self_signed": c.subject == c.issuer,
            "debug": "Android Debug" in c.subject.rfc4514_string()}


def v1_certs(z):
    from cryptography.hazmat.primitives.serialization import Encoding, pkcs7
    out = []
    for n in z.namelist():
        if n.upper().startswith("META-INF/") and n.upper().rsplit(".", 1)[-1] in ("RSA", "DSA", "EC"):
            try:
                out += [c.public_bytes(Encoding.DER) for c in pkcs7.load_der_pkcs7_certificates(z.read(n))]
            except Exception:
                pass
    return out


# --------------------------------------------------------------------------- top level
@dataclass
class ApkInfo:
    sha256: str
    md5: str
    size: int
    package: str = ""
    label: str = ""
    version_name: str = ""
    version_code: int = 0
    min_sdk: int = 0
    target_sdk: int = 0
    permissions: list = field(default_factory=list)
    components: dict = field(default_factory=dict)
    launcher: bool = False
    debuggable: bool = False
    cleartext: bool = False
    sms_receiver_priority: int = 0
    certs: list = field(default_factory=list)
    schemes: list = field(default_factory=list)
    dex_count: int = 0
    strings: list = field(default_factory=list)
    files: int = 0
    native_libs: list = field(default_factory=list)
    nested_apks: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


def read_apk(data: bytes) -> ApkInfo:
    if len(data) > MAX_APK:
        raise ApkError("file is larger than 80 MB")
    info = ApkInfo(sha256=hashlib.sha256(data).hexdigest(), md5=hashlib.md5(data).hexdigest(), size=len(data))
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = z.namelist()
    except zipfile.BadZipFile:
        raise ApkError("not an APK (the file is not a ZIP archive)")
    if "AndroidManifest.xml" not in names:
        raise ApkError("not an APK (no AndroidManifest.xml inside)")
    info.files = len(names)
    m = parse_axml(z.read("AndroidManifest.xml"))
    res = arsc_strings(z.read("resources.arsc")) if "resources.arsc" in names else {}

    def resolve(v):
        if isinstance(v, str) and v.startswith("@0x"):
            return res.get(int(v[3:], 16), "")
        return v if isinstance(v, str) else ""

    a = m["attrs"]
    info.package = str(a.get("package", ""))
    info.version_name = resolve(a.get("versionName", "")) or str(a.get("versionName", ""))
    info.version_code = a.get("versionCode", 0) if isinstance(a.get("versionCode"), int) else 0
    perms, comps = [], {"activity": [], "service": [], "receiver": [], "provider": []}
    for el in m["children"]:
        t = el["tag"]
        if t in ("uses-permission", "uses-permission-sdk-23", "uses-permission-sdk-m"):
            if el["attrs"].get("name"):
                perms.append(str(el["attrs"]["name"]))
        elif t == "uses-sdk":
            info.min_sdk = _int(el["attrs"].get("minSdkVersion"))
            info.target_sdk = _int(el["attrs"].get("targetSdkVersion"))
        elif t == "application":
            aa = el["attrs"]
            info.label = resolve(aa.get("label", "")) or ""
            info.debuggable = aa.get("debuggable") is True
            info.cleartext = aa.get("usesCleartextTraffic") is True
            for c in el["children"]:
                kind = "activity" if c["tag"] == "activity-alias" else c["tag"]
                if kind not in comps:
                    continue
                actions, cats, prio = [], [], 0
                for f in c["children"]:
                    if f["tag"] == "intent-filter":
                        prio = max(prio, _int(f["attrs"].get("priority")))
                        for x in f["children"]:
                            if x["tag"] == "action":
                                actions.append(str(x["attrs"].get("name", "")))
                            elif x["tag"] == "category":
                                cats.append(str(x["attrs"].get("name", "")))
                name = str(c["attrs"].get("name", ""))
                comps[kind].append({"name": name, "permission": str(c["attrs"].get("permission", "") or ""),
                                    "exported": c["attrs"].get("exported"), "actions": actions, "categories": cats, "priority": prio})
                if kind == "activity" and "android.intent.action.MAIN" in actions and "android.intent.category.LAUNCHER" in cats \
                        and c["attrs"].get("enabled") is not False:
                    info.launcher = True
                if "android.provider.Telephony.SMS_RECEIVED" in actions:
                    info.sms_receiver_priority = max(info.sms_receiver_priority, prio)
    if not info.label:
        info.label = info.package
    info.permissions = sorted(set(perms))
    info.components = comps

    strs = []
    for n in names:
        if re.fullmatch(r"classes\d*\.dex", n):
            info.dex_count += 1
            strs += dex_strings(z.read(n))
        elif n.startswith("lib/") and n.endswith(".so"):
            info.native_libs.append(n)
        elif n.lower().endswith((".apk", ".jar", ".dex")) and n.startswith("assets/"):
            info.nested_apks.append(n)
        elif n.startswith("assets/") and n.lower().endswith((".json", ".txt", ".xml", ".properties", ".js", ".html")) \
                and z.getinfo(n).file_size < 512 * 1024:
            strs += z.read(n).decode("utf-8", "replace").split()
    info.strings = strs

    ders, info.schemes = signing_block_certs(data)
    v1 = v1_certs(z)
    if v1:
        info.schemes = ["v1"] + info.schemes
    seen = set()
    for der in v1 + ders:
        try:
            ci = cert_info(der)
        except Exception:
            continue
        if ci["sha256"] not in seen:
            seen.add(ci["sha256"])
            info.certs.append(ci)
    if not info.certs:
        info.warnings.append("unsigned")
    return info


def _int(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    try:
        return int(str(v), 0)
    except ValueError:
        return 0
