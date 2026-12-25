"""SSRF-safe domain and infrastructure enrichment (DNS, TLS, RDAP, safe redirects)."""

from datetime import datetime, timezone
import ipaddress
import logging
import socket
import ssl
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

import httpx

logger = logging.getLogger("hackathon_app")

_NON_PUBLIC_SUFFIXES = (".local", ".internal", ".test", ".example", ".invalid", ".localhost")


def _is_public_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip_str.strip("[]"))
        return not (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        )
    except ValueError:
        return False


def _is_safe_public_hostname(hostname: str) -> tuple[bool, str]:
    host = (hostname or "").lower().strip()
    if not host:
        return False, "Empty hostname."
    if host == "localhost" or host.endswith(_NON_PUBLIC_SUFFIXES):
        return False, f"Skipped non-public/reserved hostname '{host}'."
    try:
        ipaddress.ip_address(host.strip("[]"))
        if not _is_public_ip(host):
            return False, f"Blocked non-public IP address '{host}' (SSRF protection)."
        return True, ""
    except ValueError:
        pass

    try:
        infos = socket.getaddrinfo(host, None)
        ips = {item[4][0] for item in infos}
        if not ips:
            return False, f"No DNS resolution for '{host}'."
        for ip in ips:
            if not _is_public_ip(ip):
                return False, f"Hostname '{host}' resolves to non-public IP '{ip}' (SSRF protection)."
        return True, ""
    except Exception as exc:
        return False, f"DNS resolution unavailable for '{host}': {exc}"


def _registrable_domain(hostname: str) -> str:
    parts = [p for p in hostname.lower().split(".") if p]
    return ".".join(parts[-2:]) if len(parts) >= 2 else hostname.lower()


def _fetch_dns_records(hostname: str) -> Dict[str, Any]:
    records: Dict[str, Any] = {"A": [], "AAAA": [], "MX": [], "TXT": [], "error": None}
    try:
        infos = socket.getaddrinfo(hostname, None)
        records["A"] = sorted({i[4][0] for i in infos if i[0] == socket.AF_INET})
        records["AAAA"] = sorted({i[4][0] for i in infos if i[0] == socket.AF_INET6})
    except Exception as exc:
        records["error"] = str(exc)

    # Query MX and TXT via Cloudflare DoH JSON with strict timeout
    try:
        with httpx.Client(timeout=3.0) as client:
            for rtype in ("MX", "TXT"):
                resp = client.get(
                    "https://1.1.1.1/dns-query",
                    params={"name": hostname, "type": rtype},
                    headers={"Accept": "application/dns-json"},
                )
                if resp.status_code == 200:
                    answers = resp.json().get("Answer", [])
                    records[rtype] = [a.get("data", "") for a in answers if a.get("data")]
    except Exception as exc:
        if not records["error"]:
            records["error"] = f"DoH lookup unavailable: {exc}"

    return records


def _fetch_tls_certificate(hostname: str) -> Dict[str, Any]:
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((hostname, 443), timeout=3.0) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
        if not cert:
            return {"available": False, "error": "No TLS certificate returned."}

        issuer_dict = dict(x[0] for x in cert.get("issuer", []))
        subject_dict = dict(x[0] for x in cert.get("subject", []))
        not_after_str = cert.get("notAfter", "")
        days_left: Optional[int] = None
        if not_after_str:
            exp_dt = datetime.strptime(not_after_str, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
            days_left = (exp_dt - datetime.now(timezone.utc)).days

        return {
            "available": True,
            "issuer": issuer_dict.get("organizationName") or issuer_dict.get("commonName", "Unknown"),
            "subject_cn": subject_dict.get("commonName", hostname),
            "not_before": cert.get("notBefore", ""),
            "not_after": not_after_str,
            "days_until_expiry": days_left,
        }
    except Exception as exc:
        return {"available": False, "error": str(exc)}


def _fetch_rdap_info(hostname: str) -> Dict[str, Any]:
    reg_domain = _registrable_domain(hostname)
    try:
        with httpx.Client(timeout=4.0, follow_redirects=True) as client:
            resp = client.get(f"https://rdap.org/domain/{reg_domain}")
            if resp.status_code != 200:
                return {"available": False, "domain": reg_domain, "error": f"RDAP HTTP {resp.status_code}"}
            data = resp.json()

        created_str = ""
        expires_str = ""
        age_days: Optional[int] = None
        for ev in data.get("events", []):
            action = ev.get("eventAction", "")
            date_val = ev.get("eventDate", "")
            if action == "registration" and date_val:
                created_str = date_val
                try:
                    dt = datetime.fromisoformat(date_val.replace("Z", "+00:00"))
                    age_days = (datetime.now(timezone.utc) - dt).days
                except ValueError:
                    pass
            elif action == "expiration" and date_val:
                expires_str = date_val

        registrar = ""
        for ent in data.get("entities", []):
            if "registrar" in ent.get("roles", []):
                vcard = ent.get("vcardArray", [None, []])[1]
                for item in vcard:
                    if len(item) >= 4 and item[0] == "fn":
                        registrar = str(item[3])
                        break

        return {
            "available": True,
            "domain": reg_domain,
            "registrar": registrar or "Unknown",
            "created_at": created_str,
            "expires_at": expires_str,
            "domain_age_days": age_days,
        }
    except Exception as exc:
        return {"available": False, "domain": reg_domain, "error": str(exc)}


def _inspect_safe_redirects(url: str, max_hops: int = 3) -> Dict[str, Any]:
    hops: List[Dict[str, Any]] = []
    current = url
    try:
        with httpx.Client(follow_redirects=False, timeout=3.0) as client:
            for _ in range(max_hops):
                parsed = urlparse(current)
                ok, reason = _is_safe_public_hostname(parsed.hostname or "")
                if not ok:
                    return {"available": False, "hops": hops, "error": reason}

                resp = client.head(current, headers={"User-Agent": "PhishGuard-SafeInspect/1.0"})
                hops.append({"url": current, "status_code": resp.status_code})
                if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
                    nxt = urljoin(current, resp.headers["location"])
                    if not nxt.lower().startswith(("http://", "https://")):
                        break
                    current = nxt
                else:
                    break
        return {"available": True, "hops": hops, "final_url": current, "redirect_count": max(0, len(hops) - 1)}
    except Exception as exc:
        return {"available": False, "hops": hops, "error": str(exc)}


def enrich_domain_infrastructure(
    url: str,
    hostname: str,
    enable_live_lookups: bool = True,
) -> Dict[str, Any]:
    """
    Safely enrich a public domain with DNS, TLS, RDAP, and bounded HEAD redirects.
    Never probes private/reserved/test hostnames.
    """
    if not enable_live_lookups:
        return {
            "performed": False,
            "reason": "Live infrastructure lookups disabled.",
            "dns": {"available": False},
            "tls": {"available": False},
            "rdap": {"available": False},
            "redirects": {"available": False},
        }

    ok, reason = _is_safe_public_hostname(hostname)
    if not ok:
        return {
            "performed": False,
            "reason": reason,
            "dns": {"available": False, "error": reason},
            "tls": {"available": False, "error": reason},
            "rdap": {"available": False, "error": reason},
            "redirects": {"available": False, "error": reason},
        }

    dns_info = _fetch_dns_records(hostname)
    tls_info = _fetch_tls_certificate(hostname) if url.lower().startswith("https://") else {
        "available": False,
        "error": "URL does not use HTTPS.",
    }
    rdap_info = _fetch_rdap_info(hostname)
    redirect_info = _inspect_safe_redirects(url)

    return {
        "performed": True,
        "reason": "",
        "dns": {"available": bool(dns_info["A"] or dns_info["AAAA"] or dns_info["MX"] or dns_info["TXT"]), **dns_info},
        "tls": tls_info,
        "rdap": rdap_info,
        "redirects": redirect_info,
    }
