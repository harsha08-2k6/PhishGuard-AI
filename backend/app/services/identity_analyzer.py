"""Sender identity, authentication header, and domain consistency analysis."""

from difflib import SequenceMatcher
import re
from typing import Dict, List, Optional, Set

from app.services.email_parser import ParsedEmail

# Configurable reference domains for conservative lookalike checks (not an ownership claim)
DEFAULT_REFERENCE_DOMAINS: Set[str] = {
    "microsoft.com",
    "google.com",
    "paypal.com",
    "amazon.com",
    "apple.com",
    "meta.com",
    "facebook.com",
    "chase.com",
    "bankofamerica.com",
    "linkedin.com",
    "docusign.com",
    "dropbox.com",
}


def _registrable_domain(domain: str) -> str:
    parts = [p for p in domain.lower().split(".") if p]
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return domain.lower()


def _normalize_homoglyphs(label: str) -> str:
    return (
        label.lower()
        .replace("0", "o")
        .replace("1", "l")
        .replace("3", "e")
        .replace("5", "s")
        .replace("rn", "m")
        .replace("vv", "w")
    )


def _extract_claimed_org(display_name: str, subject: str, body: str) -> Optional[str]:
    """Extract a *claimed* organisation name from display name or signature cues (treated as unverified claim)."""
    if display_name:
        cleaned = re.sub(r"\b(support|security|team|billing|admin|alerts?|service|helpdesk)\b", "", display_name, flags=re.I).strip(" -|:")
        if len(cleaned) >= 3:
            return cleaned
    match = re.search(r"\b(?:from|regards,?|team at)\s+([A-Z][A-Za-z0-9& ]{2,30})\b", subject + "\n" + body[:400])
    if match:
        return match.group(1).strip()
    return None


def analyze_identity(
    parsed: ParsedEmail,
    reference_domains: Optional[Set[str]] = None,
) -> Dict[str, object]:
    """Analyze sender, reply-to, display name, URL domains, and auth headers."""
    ref_domains = reference_domains or DEFAULT_REFERENCE_DOMAINS
    findings: List[Dict[str, str]] = []
    claimed_org = _extract_claimed_org(parsed.display_name, parsed.subject, parsed.plain_text_body)

    # 1. Missing sender observation
    if not parsed.sender_email:
        findings.append({
            "signal_key": "missing_sender",
            "kind": "unavailable",
            "title": "Sender address unavailable or malformed",
            "evidence": parsed.sender_email or "(empty)",
            "reason": "Cannot verify sender identity without a valid From email address.",
            "severity": "medium",
        })

    # 2. Sender vs Reply-To mismatch
    if parsed.sender_email and parsed.reply_to_email:
        if parsed.reply_to_email != parsed.sender_email:
            diff_domain = parsed.reply_to_domain != parsed.sender_domain
            findings.append({
                "signal_key": "reply_to_mismatch",
                "kind": "suspicious_signal" if diff_domain else "observation",
                "title": "Sender and Reply-To addresses differ",
                "evidence": f"From: {parsed.sender_email} | Reply-To: {parsed.reply_to_email}",
                "reason": (
                    "Replies are routed to a different domain than the From address."
                    if diff_domain
                    else "Reply-To differs from From address within the same domain (common in automated mailers)."
                ),
                "severity": "high" if diff_domain else "low",
            })

    # 3. Display name vs sender domain inconsistency (conservative check)
    if parsed.display_name and parsed.sender_domain:
        # Check if display name itself contains an email address from another domain
        embedded_email = re.search(r"[A-Za-z0-9._%+\-]+@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})", parsed.display_name)
        if embedded_email and embedded_email.group(1).lower() != parsed.sender_domain:
            findings.append({
                "signal_key": "display_name_email_spoof",
                "kind": "suspicious_signal",
                "title": "Display name embeds a different email domain",
                "evidence": f"Display: '{parsed.display_name}' | Sender domain: '{parsed.sender_domain}'",
                "reason": "Embedding a different email address inside the display name is a common impersonation tactic.",
                "severity": "high",
            })

        # Check if claimed org strongly resembles a known reference domain while sender_domain does not match
        org_slug = re.sub(r"[^a-z0-9]", "", (claimed_org or "").lower())
        sender_base = _registrable_domain(parsed.sender_domain)
        if org_slug and len(org_slug) >= 4:
            for ref in ref_domains:
                ref_brand = ref.split(".")[0]
                if ref_brand in org_slug and sender_base != ref:
                    findings.append({
                        "signal_key": "display_name_domain_mismatch",
                        "kind": "suspicious_signal",
                        "title": "Claimed brand in display name differs from sender domain",
                        "evidence": f"Claimed: '{claimed_org}' | Sender domain: '{parsed.sender_domain}'",
                        "reason": f"Sender claims '{claimed_org}' while sending from '{parsed.sender_domain}' rather than '{ref}'.",
                        "severity": "high",
                    })
                    break

    # 4. Conservative lookalike domain check on sender_domain and url_domains
    domains_to_check = list(dict.fromkeys([d for d in [parsed.sender_domain] + parsed.url_domains if d]))
    for dom in domains_to_check:
        base = _registrable_domain(dom)
        label = base.split(".")[0]
        norm_label = _normalize_homoglyphs(label)
        for ref in ref_domains:
            if base == ref:
                continue
            ref_label = ref.split(".")[0]
            ratio = SequenceMatcher(None, label, ref_label).ratio()
            norm_ratio = SequenceMatcher(None, norm_label, ref_label).ratio()
            if max(ratio, norm_ratio) >= 0.80:
                findings.append({
                    "signal_key": f"lookalike_domain_{base}",
                    "kind": "suspicious_signal",
                    "title": "Potential lookalike domain pattern",
                    "evidence": f"Observed '{base}' (similar to '{ref}')",
                    "reason": "Domain name closely resembles a well-known domain via character similarity or digit substitution.",
                    "severity": "high",
                })
                break

    # 5. URL domain vs sender domain observation (do NOT assume external = malicious)
    if parsed.sender_domain and parsed.url_domains:
        sender_base = _registrable_domain(parsed.sender_domain)
        external_domains = [d for d in parsed.url_domains if _registrable_domain(d) != sender_base]
        if external_domains:
            findings.append({
                "signal_key": "external_url_domains",
                "kind": "observation",
                "title": "Email links to external domain(s)",
                "evidence": f"Sender: {sender_base} | External URLs: {', '.join(external_domains)}",
                "reason": "External links are an observation only; legitimate emails often link to third-party services.",
                "severity": "low",
            })

    # 6. SPF / DKIM / DMARC header inspection (never infer failure if unavailable)
    for proto in ("spf", "dkim", "dmarc"):
        status = parsed.auth_headers.get(proto)
        if status is None:
            findings.append({
                "signal_key": f"auth_{proto}_unavailable",
                "kind": "unavailable",
                "title": f"{proto.upper()} authentication result unavailable",
                "evidence": "No header provided",
                "reason": f"{proto.upper()} status was not present in supplied headers; cannot infer pass or fail.",
                "severity": "info",
            })
        elif status in ("fail", "softfail", "permerror"):
            findings.append({
                "signal_key": f"auth_{proto}_failed",
                "kind": "suspicious_signal",
                "title": f"{proto.upper()} authentication reported '{status}'",
                "evidence": f"{proto}={status}",
                "reason": f"Mail server recorded {proto.upper()}={status}, indicating potential sender spoofing or misconfiguration.",
                "severity": "high" if status == "fail" else "medium",
            })
        else:
            findings.append({
                "signal_key": f"auth_{proto}_pass",
                "kind": "observation",
                "title": f"{proto.upper()} authentication reported '{status}'",
                "evidence": f"{proto}={status}",
                "reason": f"Mail server recorded {proto.upper()}={status}.",
                "severity": "info",
            })

    return {
        "claimed_organisation": claimed_org,
        "sender_domain": parsed.sender_domain,
        "reply_to_domain": parsed.reply_to_domain,
        "auth_headers": parsed.auth_headers,
        "findings": findings,
    }
