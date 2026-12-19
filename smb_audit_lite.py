#!/usr/bin/env python3
"""
SMB Website Defect & Redesign Urgency Auditor — Open-Source Lite CLI (Zero Dependencies)
Full commercial batch kit (concurrent workers, DNS MX verification, CSV export):
https://stylefuse.top/store/
"""
from __future__ import annotations

import json
import re
import ssl
import sys
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; QuantEdgeSMBAuditor/1.0)"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
COPY_RE = re.compile(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(19\d{2}|20\d{2})", re.I)


def audit_url(url: str) -> dict:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    host = urllib.parse.urlparse(url).netloc
    https_ok = False
    html = ""
    try:
        req = urllib.request.Request(f"https://{host}/", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=12) as r:
            html = r.read(250_000).decode("utf-8", errors="ignore")
            https_ok = True
    except Exception:
        try:
            req = urllib.request.Request(f"http://{host}/", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=12) as r:
                html = r.read(250_000).decode("utf-8", errors="ignore")
        except Exception as e:
            return {"url": url, "reachable": False, "error": str(e)}

    score = 0
    flaws = []
    if not https_ok:
        score += 35
        flaws.append("HTTPS/SSL broken — browsers show 'Not Secure'")
    if not re.search(r'<meta[^>]+name=["\']viewport["\']', html, re.I):
        score += 25
        flaws.append("Missing mobile viewport tag")
    years = [int(y) for y in COPY_RE.findall(html)]
    cyear = max(years) if years else None
    if cyear and cyear <= 2021:
        score += 18
        flaws.append(f"Stale copyright year ({cyear})")
    if re.search(r"(Parse error:|Fatal error:|Warning:|Lorem ipsum|\[GEOTITLE\])", html, re.I):
        score += 25
        flaws.append("Live PHP/CMS error or unrendered template text")
    if len(re.findall(r"<font\b", html, re.I)) >= 3:
        score += 12
        flaws.append("Deprecated <font> layout tags")

    emails = sorted(set(e for e in EMAIL_RE.findall(html) if not e.lower().endswith((".png", ".jpg", ".gif", ".svg"))))
    return {
        "url": url,
        "domain": host,
        "https_ok": https_ok,
        "copyright_year": cyear,
        "urgency_score": min(100, score),
        "flaws": flaws,
        "emails": emails[:5],
    }


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 smb_audit_lite.py <url>")
        sys.exit(1)
    print(json.dumps(audit_url(sys.argv[1]), indent=2))


if __name__ == "__main__":
    main()
