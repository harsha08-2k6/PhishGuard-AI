"""Central evidence correlation engine combining all PhishGuard AI analysis layers."""

from typing import Any, Dict, List

from app.services.email_parser import ParsedEmail, extract_domain_from_url

# Heuristic signal weights (0-100 scale; NOT a calibrated probability)
_SIGNAL_WEIGHTS: Dict[str, int] = {
    "displayed_link_mismatch": 30,
    "password_form_on_http": 30,
    "external_form_action": 28,
    "suspicious_attachment_extension": 25,
    "external_phishing_intel_match": 40,
    "urlhaus_malware_match": 25,
    "newly_registered_domain": 20,
    "redirect_cross_domain": 12,
    "display_name_email_spoof": 28,
    "display_name_domain_mismatch": 25,
    "reply_to_mismatch": 22,
    "ip_based_url": 25,
    "auth_spf_failed": 20,
    "auth_dkim_failed": 20,
    "auth_dmarc_failed": 22,
    "punycode_domain": 18,
    "url_shortener": 15,
    "deep_subdomain_url": 12,
    "suspicious_url_encoding": 12,
    "lookalike_domain": 25,  # prefix match for lookalike_domain_*
    "insecure_http_url": 4,
    "external_url_domains": 3,
}

_HIGH_RISK_INTENTS = {
    "credential_collection": 18,
    "password_reset": 14,
    "payment_approval": 16,
    "financial_transaction": 16,
    "account_verification": 12,
    "attachment_execution": 18,
    "personal_information_collection": 18,
    "document_download": 8,
}

_SE_WEIGHT = 6  # per distinct social engineering signal, capped at 18


def _weight_for_signal(signal_key: str, severity: str) -> int:
    if signal_key in _SIGNAL_WEIGHTS:
        return _SIGNAL_WEIGHTS[signal_key]
    if signal_key.startswith("lookalike_domain_"):
        return _SIGNAL_WEIGHTS["lookalike_domain"]
    return {"high": 20, "medium": 12, "low": 4}.get(severity, 0)


def correlate_evidence(
    parsed: ParsedEmail,
    semantic_report: Dict[str, Any],
    identity_report: Dict[str, Any],
    url_report: Dict[str, Any],
    graph_report: Dict[str, Any],
    ml_report: Dict[str, Any],
    threat_intel_report: Dict[str, Any] | None = None,
    dom_signals: Dict[str, Any] | None = None,
    infrastructure: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """
    Deduplicate findings across all analyzers, separate observations from hypotheses,
    detect conflicting evidence, and compute an explainable 0-100 heuristic risk score.
    """
    confirmed_observations: List[Dict[str, Any]] = []
    suspicious_signals: List[Dict[str, Any]] = []
    hypotheses: List[Dict[str, Any]] = []
    conflicting_evidence: List[Dict[str, str]] = []
    unavailable_information: List[Dict[str, str]] = []

    seen_keys = set()
    score = 0
    score_breakdown: List[Dict[str, Any]] = []

    def record_finding(source: str, item: Dict[str, Any]) -> None:
        nonlocal score
        skey = item.get("signal_key", "")
        if not skey or skey in seen_keys:
            return
        seen_keys.add(skey)

        kind = item.get("kind", "observation")
        entry = {
            "source": source,
            "signal_key": skey,
            "title": item.get("title", ""),
            "evidence": item.get("evidence", ""),
            "reason": item.get("reason", ""),
            "severity": item.get("severity", "info"),
        }

        if kind == "unavailable":
            unavailable_information.append({
                "source": source,
                "title": entry["title"],
                "reason": entry["reason"],
            })
            return

        if kind == "observation":
            confirmed_observations.append(entry)
            w = _weight_for_signal(skey, entry["severity"])
            if w > 0:
                score += w
                score_breakdown.append({"source": source, "signal": skey, "points": w})
            return

        if kind == "suspicious_signal":
            suspicious_signals.append(entry)
            w = _weight_for_signal(skey, entry["severity"])
            if w > 0:
                score += w
                score_breakdown.append({"source": source, "signal": skey, "points": w})

    # 1. Identity & URL technical findings (stronger weight than model-only opinions)
    for f in identity_report.get("findings", []):
        record_finding("identity_analyzer", f)

    for f in url_report.get("findings", []):
        record_finding("url_analyzer", f)

    # 2. Semantic intent & social engineering hypotheses
    intent = semantic_report.get("intent", "unknown_intent")
    se_signals = semantic_report.get("social_engineering_signals", [])
    if semantic_report.get("limitation"):
        unavailable_information.append({
            "source": "semantic_analyzer",
            "title": "LLM semantic analysis limitation",
            "reason": str(semantic_report["limitation"]),
        })

    if intent in _HIGH_RISK_INTENTS:
        # High-risk intent alone is a hypothesis; stronger when paired with technical signals
        intent_pts = _HIGH_RISK_INTENTS[intent]
        score += intent_pts
        score_breakdown.append({"source": "semantic_analyzer", "signal": f"intent:{intent}", "points": intent_pts})
        hypotheses.append({
            "source": "semantic_analyzer",
            "title": f"Requested action suggests '{intent}'",
            "evidence": semantic_report.get("requested_action", ""),
            "reason": "Intent alone does not prove malice (legitimate emails can request payments or password resets); correlate with identity/URL evidence.",
        })

    if se_signals:
        se_pts = min(len(se_signals) * _SE_WEIGHT, 18)
        score += se_pts
        score_breakdown.append({"source": "semantic_analyzer", "signal": "social_engineering_cues", "points": se_pts})
        hypotheses.append({
            "source": "semantic_analyzer",
            "title": "Social engineering language detected",
            "evidence": ", ".join(se_signals),
            "reason": "Persuasion cues (e.g., urgency or authority) can appear in both phishing and legitimate urgent business emails.",
        })

    # 3. Graph inconsistencies (recorded as context without double-counting already-scored signals)
    for inc in graph_report.get("inconsistencies", []):
        confirmed_observations.append({
            "source": "graph_analyzer",
            "signal_key": f"graph_{inc.get('type', 'inconsistency')}",
            "title": "Entity relationship inconsistency",
            "evidence": inc.get("detail", ""),
            "reason": "Graph correlated conflicting entity relationships.",
            "severity": "medium",
        })

    # 4. External Threat Intelligence (OpenPhish, PhishTank, URLhaus)
    intel = threat_intel_report or {}
    for m in intel.get("phishing_matches", []):
        record_finding("threat_intel_service", {
            "signal_key": "external_phishing_intel_match",
            "kind": "suspicious_signal",
            "title": f"External phishing intelligence match ({m.get('provider')})",
            "evidence": str(m.get("indicator", "")),
            "reason": f"Matched external phishing feed/database ({m.get('provider')}, verified={m.get('verified')}).",
            "severity": "high",
        })
    for m in intel.get("malware_matches", []):
        record_finding("threat_intel_service", {
            "signal_key": "urlhaus_malware_match",
            "kind": "suspicious_signal",
            "title": "URLhaus malware-distribution match (separate from phishing)",
            "evidence": str(m.get("indicator", "")),
            "reason": "URLhaus flagged this URL for malware distribution; does not alone classify as phishing.",
            "severity": "medium",
        })
    for u in intel.get("unavailable_sources", []):
        unavailable_information.append({
            "source": f"threat_intel:{u.get('provider')}",
            "title": f"{str(u.get('provider', '')).upper()} unavailable",
            "reason": str(u.get("reason", "Unavailable")),
        })

    # 4b. Website DOM Signals (only when extracted on user action)
    if dom_signals:
        has_pwd = bool(dom_signals.get("has_password_field"))
        page_url = str(dom_signals.get("page_url", ""))
        page_domain = extract_domain_from_url(page_url) if page_url else parsed.sender_domain
        if has_pwd and page_url.lower().startswith("http://"):
            record_finding("dom_inspector", {
                "signal_key": "password_form_on_http",
                "kind": "suspicious_signal",
                "title": "Password input field on unencrypted HTTP page",
                "evidence": page_url,
                "reason": "Credential forms served over HTTP expose entered passwords in plaintext.",
                "severity": "high",
            })
        elif has_pwd:
            record_finding("dom_inspector", {
                "signal_key": "login_form_observation",
                "kind": "observation",
                "title": "Login / password input detected on page",
                "evidence": page_domain or page_url,
                "reason": "Password fields are normal on login portals; verify domain legitimacy.",
                "severity": "info",
            })

        for action_url in dom_signals.get("form_actions", []):
            action_dom = extract_domain_from_url(str(action_url))
            if action_dom and page_domain and action_dom != page_domain and not action_dom.endswith("." + page_domain):
                record_finding("dom_inspector", {
                    "signal_key": "external_form_action",
                    "kind": "suspicious_signal",
                    "title": "Form submits data to an external domain",
                    "evidence": f"Page '{page_domain}' -> Form action '{action_dom}'",
                    "reason": "Credential or form submissions routed to a different domain can indicate phishing exfiltration.",
                    "severity": "high",
                })
                break

    # 4c. Attachment filename risk check (email)
    risky_exts = (".exe", ".scr", ".js", ".vbs", ".hta", ".iso", ".bat", ".cmd", ".ps1", ".lnk")
    for att in parsed.attachments_metadata:
        fname = str(att.get("filename", "")).lower()
        if fname.endswith(risky_exts):
            record_finding("email_parser", {
                "signal_key": "suspicious_attachment_extension",
                "kind": "suspicious_signal",
                "title": "Potentially dangerous attachment file type",
                "evidence": fname,
                "reason": "Executable or script attachment types are frequently used for malware delivery.",
                "severity": "high",
            })
            break

    # 4d. Infrastructure Enrichment (RDAP domain age, safe redirects, TLS)
    if infrastructure:
        if not infrastructure.get("performed"):
            unavailable_information.append({
                "source": "infra_enrichment",
                "title": "Infrastructure enrichment skipped",
                "reason": str(infrastructure.get("reason", "Not performed")),
            })
        else:
            rdap = infrastructure.get("rdap", {})
            if rdap.get("available") and rdap.get("domain_age_days") is not None and rdap["domain_age_days"] < 30:
                record_finding("infra_enrichment", {
                    "signal_key": "newly_registered_domain",
                    "kind": "suspicious_signal",
                    "title": "Newly registered domain (< 30 days)",
                    "evidence": f"Registered {rdap['domain_age_days']} day(s) ago ({rdap.get('created_at', '')})",
                    "reason": "Very recently registered domains are commonly used in short-lived phishing campaigns.",
                    "severity": "medium",
                })
            elif not rdap.get("available"):
                unavailable_information.append({
                    "source": "infra_enrichment:rdap",
                    "title": "RDAP domain registration unavailable",
                    "reason": str(rdap.get("error", "Lookup failed")),
                })

            tls = infrastructure.get("tls", {})
            if not tls.get("available"):
                unavailable_information.append({
                    "source": "infra_enrichment:tls",
                    "title": "TLS certificate info unavailable",
                    "reason": str(tls.get("error", "Unavailable")),
                })

            redir = infrastructure.get("redirects", {})
            if redir.get("available") and redir.get("redirect_count", 0) > 0:
                final_dom = extract_domain_from_url(str(redir.get("final_url", "")))
                if final_dom and parsed.sender_domain and final_dom != parsed.sender_domain:
                    record_finding("infra_enrichment", {
                        "signal_key": "redirect_cross_domain",
                        "kind": "suspicious_signal",
                        "title": "URL redirects to a different domain",
                        "evidence": f"{parsed.sender_domain} -> {final_dom}",
                        "reason": "Cross-domain HTTP redirects can obscure the final landing page.",
                        "severity": "medium",
                    })

    # 5. ML Classifier (when available)
    if not ml_report.get("available"):
        unavailable_information.append({
            "source": "ml_classifier",
            "title": "ML classifier unavailable",
            "reason": str(ml_report.get("reason", "No trained model loaded.")),
        })
    else:
        prob = float(ml_report.get("phishing_probability") or 0.0)
        if prob >= 0.7:
            score += 15
            score_breakdown.append({"source": "ml_classifier", "signal": "ml_high_prob", "points": 15})
        hypotheses.append({
            "source": "ml_classifier",
            "title": f"ML model predicted {ml_report.get('predicted_label')}",
            "evidence": f"phishing_probability={prob:.2f}",
            "reason": "Statistical text classification signal; subordinate to direct technical evidence.",
        })

    # 5. Detect conflicting evidence (e.g., all auth headers passed yet high-severity spoofing/link mismatch exists)
    auth = parsed.auth_headers
    auth_passed = any(auth.get(k) == "pass" for k in ("spf", "dkim", "dmarc"))
    high_tech_signals = [s for s in suspicious_signals if s.get("severity") == "high"]
    if auth_passed and high_tech_signals:
        conflicting_evidence.append({
            "title": "Passing mail authentication alongside high-severity spoofing/URL signals",
            "detail": (
                f"Auth headers include pass ({auth}), yet high-severity suspicious signals were detected: "
                f"{', '.join(s['signal_key'] for s in high_tech_signals)}. Could indicate a compromised legitimate account or forwarded mail."
            ),
        })

    # Clamp heuristic risk score to 0..100
    risk_score = max(0, min(100, score))

    # Determine classification without assuming "no signals == legitimate" when context is missing
    missing_critical_context = (not parsed.sender_email) or (not parsed.plain_text_body)
    if missing_critical_context and risk_score < 35:
        classification = "INCONCLUSIVE"
    elif conflicting_evidence and risk_score < 65:
        classification = "SUSPICIOUS"
    elif risk_score >= 65 and (len(high_tech_signals) >= 1 or len(suspicious_signals) >= 2):
        classification = "PHISHING"
    elif risk_score >= 30 or len(high_tech_signals) >= 1:
        classification = "SUSPICIOUS"
    elif parsed.sender_email and parsed.plain_text_body:
        classification = "LIKELY_LEGITIMATE"
    else:
        classification = "INCONCLUSIVE"

    return {
        "classification": classification,
        "risk_score": risk_score,
        "score_note": "Heuristic evidence score (0-100), NOT a calibrated probability.",
        "score_breakdown": score_breakdown,
        "confirmed_observations": confirmed_observations,
        "suspicious_signals": suspicious_signals,
        "hypotheses": hypotheses,
        "conflicting_evidence": conflicting_evidence,
        "unavailable_information": unavailable_information,
    }
