"""Safe static URL analysis without performing live HTTP requests."""

from dataclasses import dataclass, field
import ipaddress
import re
from typing import Dict, List, Optional, Set
from urllib.parse import urlparse

from app.services.email_parser import ParsedEmail

DEFAULT_SHORTENERS: Set[str] = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "ow.ly",
    "is.gd",
    "buff.ly",
    "rb.gy",
    "cutt.ly",
}


@dataclass
class URLFinding:
    url: str
    hostname: str
    scheme: str
    signals: List[Dict[str, str]] = field(default_factory=list)


def _is_ip_address(hostname: str) -> bool:
    cleaned = hostname.strip("[]")
    try:
        ipaddress.ip_address(cleaned)
        return True
    except ValueError:
        return False


def _extract_domain_like_text(text: str) -> Optional[str]:
    match = re.search(r"\b([a-z0-9\-]+\.[a-z]{2,}(?:\.[a-z]{2,})?)\b", text.lower())
    return match.group(1) if match else None


def analyze_urls(
    parsed: ParsedEmail,
    shorteners: Optional[Set[str]] = None,
) -> Dict[str, object]:
    """Inspect extracted URLs and anchor mismatches statically (never visits URLs)."""
    shortener_set = shorteners or DEFAULT_SHORTENERS
    anchor_map: Dict[str, List[str]] = {}
    for a in parsed.anchor_links:
        href = a.get("href", "")
        disp = a.get("display_text", "")
        if href and disp:
            anchor_map.setdefault(href, []).append(disp)

    url_reports: List[Dict[str, object]] = []
    all_signals: List[Dict[str, str]] = []

    for url in parsed.raw_urls:
        try:
            u = urlparse(url)
        except Exception:
            continue

        hostname = (u.hostname or "").lower()
        scheme = (u.scheme or "").lower()
        signals: List[Dict[str, str]] = []

        if scheme == "http":
            signals.append({
                "signal_key": "insecure_http_url",
                "kind": "observation",
                "title": "Unencrypted HTTP link",
                "evidence": url,
                "reason": "URL uses HTTP rather than HTTPS; note that legitimate legacy links can also use HTTP.",
                "severity": "low",
            })

        if hostname and _is_ip_address(hostname):
            signals.append({
                "signal_key": "ip_based_url",
                "kind": "suspicious_signal",
                "title": "IP-address hostname in URL",
                "evidence": hostname,
                "reason": "Link points directly to a raw IP address instead of a registered domain name.",
                "severity": "high",
            })

        if hostname in shortener_set:
            signals.append({
                "signal_key": "url_shortener",
                "kind": "suspicious_signal",
                "title": "URL shortener detected",
                "evidence": hostname,
                "reason": "Shortened URLs obscure the final destination domain.",
                "severity": "medium",
            })

        if hostname.startswith("xn--") or ".xn--" in hostname:
            signals.append({
                "signal_key": "punycode_domain",
                "kind": "suspicious_signal",
                "title": "Punycode internationalized domain",
                "evidence": hostname,
                "reason": "Punycode (xn--) can be used for homograph lookalike domains.",
                "severity": "medium",
            })

        labels = [lbl for lbl in hostname.split(".") if lbl]
        if len(labels) >= 4 and not _is_ip_address(hostname):
            signals.append({
                "signal_key": "deep_subdomain_url",
                "kind": "suspicious_signal",
                "title": "Unusually deep subdomain chain",
                "evidence": hostname,
                "reason": f"Hostname has {len(labels)} dot-separated labels, which can disguise the true registrable domain.",
                "severity": "medium",
            })

        if "@" in u.netloc or re.search(r"%[0-9a-fA-F]{2}", u.path + u.query):
            signals.append({
                "signal_key": "suspicious_url_encoding",
                "kind": "suspicious_signal",
                "title": "Suspicious URL encoding or @ userinfo syntax",
                "evidence": url,
                "reason": "Percent-encoding or '@' in authority can obfuscate the true destination.",
                "severity": "medium",
            })

        for disp_text in anchor_map.get(url, []):
            claimed_dom = _extract_domain_like_text(disp_text)
            if claimed_dom and hostname and claimed_dom != hostname and not hostname.endswith("." + claimed_dom):
                signals.append({
                    "signal_key": "displayed_link_mismatch",
                    "kind": "suspicious_signal",
                    "title": "Displayed hyperlink text mismatches destination domain",
                    "evidence": f"Displayed '{disp_text}' -> Destination '{hostname}'",
                    "reason": "Hyperlink text references a different domain than the actual href destination.",
                    "severity": "high",
                })

        url_reports.append({
            "url": url,
            "hostname": hostname,
            "scheme": scheme,
            "signals": signals,
        })
        all_signals.extend(signals)

    return {
        "total_urls": len(url_reports),
        "urls": url_reports,
        "findings": all_signals,
    }
