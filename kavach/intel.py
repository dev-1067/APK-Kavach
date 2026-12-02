"""Optional threat-intelligence lookups by file hash only (never the file, never user data).

Off unless keys are set:  MALWAREBAZAAR_KEY (abuse.ch Auth-Key), VIRUSTOTAL_KEY.
"""
import json
import os
import urllib.parse
import urllib.request


def _get(url, headers, data=None, timeout=6):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "apk-kavach/1.0", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def lookup(sha256):
    out = {"enabled": [], "hits": []}
    mb = os.environ.get("MALWAREBAZAAR_KEY")
    if mb:
        out["enabled"].append("MalwareBazaar")
        try:
            r = _get("https://mb-api.abuse.ch/api/v1/", {"Auth-Key": mb},
                     urllib.parse.urlencode({"query": "get_info", "hash": sha256}).encode())
            if r.get("query_status") == "ok" and r.get("data"):
                d = r["data"][0]
                out["hits"].append({"source": "MalwareBazaar", "name": d.get("signature") or "known malware", "first_seen": d.get("first_seen")})
        except Exception as e:  # network errors must never break a scan
            out["error_mb"] = type(e).__name__
    vt = os.environ.get("VIRUSTOTAL_KEY")
    if vt:
        out["enabled"].append("VirusTotal")
        try:
            r = _get(f"https://www.virustotal.com/api/v3/files/{sha256}", {"x-apikey": vt})
            st = r["data"]["attributes"]["last_analysis_stats"]
            if st.get("malicious", 0) > 0:
                out["hits"].append({"source": "VirusTotal", "name": f"{st['malicious']} engines flag it", "first_seen": None})
        except Exception as e:
            out["error_vt"] = type(e).__name__
    return out
