"""Repository queries for organisational reports, campaigns, alerts, and dashboard charts."""

from difflib import SequenceMatcher
import json
import re
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.org_models import (
    AnalysisPreview,
    AnalysisResult,
    Campaign,
    CampaignReport,
    EmailReport,
    ExtractedIndicator,
    SecurityAlert,
    User,
)
from app.services.email_parser import extract_domain_from_url
from app.services.identity_analyzer import (
    DEFAULT_REFERENCE_DOMAINS,
    _normalize_homoglyphs,
    _registrable_domain,
)

VALID_CAMPAIGN_STATUSES = {"NEW", "UNDER_INVESTIGATION", "CONFIRMED", "FALSE_POSITIVE", "RESOLVED"}
VALID_ALERT_STATUSES = {"ACTIVE", "ACKNOWLEDGED", "RESOLVED"}


def ensure_demo_users(db: Session) -> List[User]:
    """Seed default Employee and Security Administrator demo users if empty."""
    existing = db.query(User).all()
    if existing:
        return existing

    demo_users = [
        User(name="Employee A (Finance)", email="employee.a@meridian.local", role="employee", department="Finance"),
        User(name="Employee B (Operations)", email="employee.b@meridian.local", role="employee", department="Operations"),
        User(name="Security Admin", email="soc.admin@meridian.local", role="admin", department="IT Security"),
    ]
    for u in demo_users:
        db.add(u)
    db.commit()
    return db.query(User).all()


def serialize_report_summary(report: EmailReport) -> Dict[str, Any]:
    analysis = report.analysis
    return {
        "report_id": report.id,
        "reported_by_user_id": report.reported_by_user_id,
        "reporter_name": report.reporter.name if report.reporter else "Anonymous Employee",
        "source_channel": report.source_channel,
        "report_type": report.report_type,
        "reported_url": report.reported_url,
        "page_title": report.page_title,
        "sender_address": report.sender_address,
        "sender_domain": report.sender_domain,
        "display_name": report.display_name,
        "subject": report.subject,
        "classification": analysis.classification if analysis else "PENDING",
        "risk_score": analysis.risk_score if analysis else 0,
        "intent": analysis.intent if analysis else "unknown_intent",
        "investigation_status": report.investigation_status,
        "created_at": report.created_at,
    }


def serialize_campaign(campaign: Campaign, db: Session) -> Dict[str, Any]:
    links = db.query(CampaignReport).filter(CampaignReport.campaign_id == campaign.id).all()
    report_ids = [lnk.report_id for lnk in links]
    return {
        "campaign_id": campaign.id,
        "title": campaign.title,
        "status": campaign.status,
        "risk_level": campaign.risk_level,
        "report_count": len(report_ids),
        "report_ids": report_ids,
        "shared_indicators": json.loads(campaign.shared_indicators_json),
        "related_sender_domains": json.loads(campaign.related_sender_domains_json),
        "related_url_domains": json.loads(campaign.related_url_domains_json),
        "supporting_evidence": json.loads(campaign.supporting_evidence_json),
        "first_reported_at": campaign.first_reported_at,
        "latest_reported_at": campaign.latest_reported_at,
        "created_at": campaign.created_at,
    }


def serialize_alert(alert: SecurityAlert) -> Dict[str, Any]:
    return {
        "alert_id": alert.id,
        "campaign_id": alert.campaign_id,
        "title": alert.title,
        "message": alert.message,
        "severity": alert.severity,
        "status": alert.status,
        "shared_indicators": json.loads(alert.shared_indicators_json),
        "recommended_steps": json.loads(alert.recommended_steps_json),
        "created_by": alert.created_by,
        "created_at": alert.created_at,
    }


def get_dashboard_summary(db: Session) -> Dict[str, Any]:
    total = db.query(func.count(EmailReport.id)).scalar() or 0
    awaiting = (
        db.query(func.count(EmailReport.id))
        .filter(EmailReport.investigation_status == "PENDING")
        .scalar()
        or 0
    )
    active_campaigns = (
        db.query(func.count(Campaign.id))
        .filter(Campaign.status.in_(("NEW", "UNDER_INVESTIGATION", "CONFIRMED")))
        .scalar()
        or 0
    )
    active_alerts = (
        db.query(func.count(SecurityAlert.id))
        .filter(SecurityAlert.status == "ACTIVE")
        .scalar()
        or 0
    )
    browser_reports = (
        db.query(func.count(EmailReport.id))
        .filter(EmailReport.source_channel.in_(("browser_extension", "gmail", "outlook")))
        .scalar()
        or 0
    )

    rows = (
        db.query(AnalysisResult.classification, func.count(AnalysisResult.id))
        .group_by(AnalysisResult.classification)
        .all()
    )
    counts = {cls: cnt for cls, cnt in rows}
    return {
        "total_reported_emails": int(total),
        "phishing_reports": counts.get("PHISHING", 0),
        "suspicious_reports": counts.get("SUSPICIOUS", 0),
        "likely_legitimate_reports": counts.get("LIKELY_LEGITIMATE", 0),
        "inconclusive_reports": counts.get("INCONCLUSIVE", 0),
        "active_campaigns": int(active_campaigns),
        "reports_awaiting_investigation": int(awaiting),
        "active_alerts": int(active_alerts),
        "browser_extension_reports": int(browser_reports),
    }


def get_dashboard_trends(db: Session) -> Dict[str, Any]:
    """Return real time-series report counts and classification breakdown."""
    reports = (
        db.query(EmailReport, AnalysisResult)
        .outerjoin(AnalysisResult, EmailReport.id == AnalysisResult.report_id)
        .order_by(EmailReport.created_at.asc())
        .all()
    )
    by_date: Dict[str, Dict[str, Any]] = {}
    for rep, ana in reports:
        day = rep.created_at.strftime("%Y-%m-%d")
        bucket = by_date.setdefault(day, {"date": day, "total": 0, "phishing": 0, "suspicious": 0, "legitimate": 0})
        bucket["total"] += 1
        cls = ana.classification if ana else ""
        if cls == "PHISHING":
            bucket["phishing"] += 1
        elif cls == "SUSPICIOUS":
            bucket["suspicious"] += 1
        elif cls == "LIKELY_LEGITIMATE":
            bucket["legitimate"] += 1

    campaigns = db.query(Campaign).all()
    campaign_activity = [
        {"name": c.title[:28], "reports": db.query(func.count(CampaignReport.report_id)).filter(CampaignReport.campaign_id == c.id).scalar() or 0}
        for c in campaigns
    ]
    return {
        "reports_over_time": list(by_date.values()),
        "campaign_activity": campaign_activity,
    }


def get_top_indicators(db: Session, limit: int = 10) -> List[Dict[str, Any]]:
    rows = (
        db.query(
            ExtractedIndicator.indicator_value,
            ExtractedIndicator.indicator_type,
            ExtractedIndicator.is_suspicious,
            func.count(ExtractedIndicator.report_id.distinct()).label("report_count"),
        )
        .group_by(
            ExtractedIndicator.indicator_value,
            ExtractedIndicator.indicator_type,
            ExtractedIndicator.is_suspicious,
        )
        .order_by(func.count(ExtractedIndicator.report_id.distinct()).desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "indicator": val,
            "type": itype,
            "is_suspicious": bool(susp),
            "report_count": int(cnt),
        }
        for val, itype, susp, cnt in rows
    ]


def _describe_char_diff(observed: str, reference: str) -> str:
    """Summarize character substitutions, insertions, and deletions between two labels."""
    obs = observed.lower()
    ref = reference.lower()
    if obs == ref:
        return "Exact label match after homoglyph normalization"
    sm = SequenceMatcher(None, ref, obs)
    ops: List[str] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "replace":
            ops.append(f"replace '{ref[i1:i2]}' -> '{obs[j1:j2]}'")
        elif tag == "insert":
            ops.append(f"insert '{obs[j1:j2]}'")
        elif tag == "delete":
            ops.append(f"delete '{ref[i1:i2]}'")
    return "; ".join(ops) if ops else "Minor lexical variation"


def _risk_level_from(classification: str, risk_score: int, severity: str = "") -> str:
    sev = severity.upper()
    if classification == "PHISHING" or risk_score >= 80 or sev == "CRITICAL":
        return "CRITICAL" if risk_score >= 80 or sev == "CRITICAL" else "HIGH"
    if sev == "HIGH" or risk_score >= 65:
        return "HIGH"
    if classification == "SUSPICIOUS" or risk_score >= 30 or sev == "MEDIUM":
        return "MEDIUM"
    return "LOW"


def _match_reference_domain(domain: str, evidence_text: str = "") -> Optional[str]:
    """Identify a reference domain mentioned in evidence or closely matching the observed domain."""
    ev_lower = evidence_text.lower()
    for ref in sorted(DEFAULT_REFERENCE_DOMAINS):
        if ref in ev_lower:
            return ref
    base = _registrable_domain(domain)
    label = base.split(".")[0] if base else ""
    norm = _normalize_homoglyphs(label)
    best_ref = None
    best_ratio = 0.0
    for ref in DEFAULT_REFERENCE_DOMAINS:
        if base == ref:
            continue
        ref_label = ref.split(".")[0]
        r = max(
            SequenceMatcher(None, label, ref_label).ratio(),
            SequenceMatcher(None, norm, ref_label).ratio(),
        )
        if r >= 0.72 and r > best_ratio:
            best_ratio = r
            best_ref = ref
    return best_ref


def _extract_brandshield_from_findings(
    *,
    record_source: str,
    record_id: str,
    detail_path: str,
    source_channel: str,
    submitted_at: Any,
    primary_domain: str,
    classification: str,
    risk_score: int,
    findings: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Extract normalized BrandShield records from stored analysis findings_json."""
    records: List[Dict[str, Any]] = []
    identity_signals = (
        findings.get("identity_analysis", {}).get("findings")
        or findings.get("identity_analysis", {}).get("signals")
        or []
    )
    url_entries = findings.get("url_analysis", {}).get("urls", []) or []
    intel_matches = findings.get("threat_intelligence", {}).get("matches", []) or []
    recommended_actions = findings.get("explanation", {}).get("recommended_actions", []) or []

    # Collect suspicious keywords / subdomains across URL findings
    suspicious_keywords: List[str] = []
    for u in url_entries:
        host = (u.get("hostname") or "").lower()
        for kw in ("login", "signin", "verify", "secure", "account", "update", "billing", "invoice", "auth"):
            if kw in host and kw not in suspicious_keywords:
                suspicious_keywords.append(kw)

    seen_keys = set()

    def add_record(
        *,
        detected_domain: str,
        detection_type: str,
        evidence_summary: str,
        severity: str,
        trusted_domain: Optional[str] = None,
        suspected_brand: Optional[str] = None,
    ) -> None:
        dom = (detected_domain or primary_domain or "unknown").lower()
        dedup_key = (record_id, dom, detection_type)
        if dedup_key in seen_keys:
            return
        seen_keys.add(dedup_key)

        ref = trusted_domain or _match_reference_domain(dom, evidence_summary)
        base = _registrable_domain(dom) if "." in dom else dom
        label = base.split(".")[0] if base else dom
        norm_label = _normalize_homoglyphs(label)
        norm_domain = f"{norm_label}.{'.'.join(base.split('.')[1:])}" if "." in base else norm_label

        similarity_score: Optional[float] = None
        char_differences = "N/A"
        if ref:
            ref_label = ref.split(".")[0]
            similarity_score = round(
                max(
                    SequenceMatcher(None, label, ref_label).ratio(),
                    SequenceMatcher(None, norm_label, ref_label).ratio(),
                ),
                2,
            )
            char_differences = _describe_char_diff(label, ref_label)

        has_punycode = "xn--" in dom or "xn--" in evidence_summary.lower()
        has_unicode = any(ord(ch) > 127 for ch in dom)
        unicode_punycode = (
            "Punycode (xn--)"
            if has_punycode
            else "Non-ASCII Unicode"
            if has_unicode
            else "ASCII"
        )

        brand_name = suspected_brand or (ref.split(".")[0].capitalize() if ref else "Unverified Claim")
        risk_level = _risk_level_from(classification, risk_score, severity)
        parts = [p for p in dom.split(".") if p]
        subdomains = parts[:-2] if len(parts) > 2 else []

        records.append(
            {
                "id": f"{record_id}-{len(records)}",
                "record_source": record_source,
                "report_id": record_id if record_source == "report" else None,
                "analysis_id": record_id if record_source == "preview" else None,
                "detail_path": detail_path,
                "suspected_brand": brand_name,
                "detected_domain": dom,
                "normalized_domain": norm_domain,
                "trusted_domain": ref or "No reference domain matched",
                "similarity_score": similarity_score,
                "char_differences": char_differences,
                "detection_type": detection_type,
                "risk_level": risk_level,
                "classification": classification,
                "risk_score": risk_score,
                "unicode_punycode": unicode_punycode,
                "suspicious_keywords": suspicious_keywords,
                "subdomains": subdomains,
                "evidence_summary": evidence_summary,
                "threat_intel_matches": intel_matches,
                "recommended_actions": recommended_actions
                or [
                    "Verify the domain against official organisation bookmarks before entering credentials.",
                    "Avoid classifying a domain as malicious solely on lexical similarity without corroborating evidence.",
                ],
                "source_channel": source_channel,
                "submitted_at": submitted_at,
            }
        )

    for sig in identity_signals:
        skey = (sig.get("signal_key") or "").lower()
        title = sig.get("title") or ""
        evidence = sig.get("evidence") or sig.get("reason") or ""
        sev = sig.get("severity") or "medium"

        if skey.startswith("lookalike_domain_"):
            dom = skey.replace("lookalike_domain_", "", 1)
            add_record(
                detected_domain=dom,
                detection_type="Lookalike Domain",
                evidence_summary=evidence or title,
                severity=sev,
            )
        elif skey == "display_name_domain_mismatch":
            m_brand = re.search(r"Claimed:\s*'([^']+)'", evidence)
            add_record(
                detected_domain=primary_domain,
                detection_type="Display-Name Impersonation",
                evidence_summary=evidence or title,
                severity=sev,
                suspected_brand=m_brand.group(1) if m_brand else None,
            )
        elif skey == "display_name_email_spoof":
            add_record(
                detected_domain=primary_domain,
                detection_type="Embedded Domain Spoof",
                evidence_summary=evidence or title,
                severity=sev,
            )

    for u in url_entries:
        host = (u.get("hostname") or "").lower()
        for f in u.get("signals") or u.get("findings") or []:
            ftype = (f.get("signal_key") or f.get("type") or "").lower()
            reason = f.get("reason") or f.get("title") or f.get("evidence") or ""
            if "punycode" in ftype or "xn--" in host or "unicode" in ftype:
                add_record(
                    detected_domain=host or primary_domain,
                    detection_type="Punycode / Unicode Homograph",
                    evidence_summary=reason or f"IDN/Punycode domain observed: {host}",
                    severity=f.get("severity") or "high",
                )

    return records


def get_brandshield_intelligence(
    db: Session,
    *,
    brand: Optional[str] = None,
    detection_type: Optional[str] = None,
    risk_level: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """Build BrandShield KPIs, evidence records, and inspected submission list from SQLite."""
    reports = (
        db.query(EmailReport)
        .order_by(EmailReport.created_at.desc())
        .all()
    )
    previews = (
        db.query(AnalysisPreview)
        .filter(AnalysisPreview.promoted_report_id.is_(None))
        .order_by(AnalysisPreview.created_at.desc())
        .all()
    )

    inspected_submissions: List[Dict[str, Any]] = []
    all_records: List[Dict[str, Any]] = []

    for rep in reports:
        try:
            findings = json.loads(rep.analysis.findings_json) if rep.analysis else {}
        except (json.JSONDecodeError, TypeError):
            findings = {}

        classification = rep.analysis.classification if rep.analysis else "INCONCLUSIVE"
        risk_score = rep.analysis.risk_score if rep.analysis else 0
        url_dom = extract_domain_from_url(rep.reported_url) if rep.reported_url else ""
        primary_dom = rep.sender_domain or url_dom or ""
        target = rep.reported_url or rep.sender_address or rep.subject or "(submission)"

        inspected_submissions.append(
            {
                "id": rep.id,
                "record_source": "report",
                "report_type": rep.report_type,
                "source_channel": rep.source_channel,
                "target": target,
                "domain": primary_dom or "—",
                "classification": classification,
                "risk_score": risk_score,
                "submitted_at": rep.created_at,
                "detail_path": f"/reports/{rep.id}",
            }
        )

        all_records.extend(
            _extract_brandshield_from_findings(
                record_source="report",
                record_id=rep.id,
                detail_path=f"/reports/{rep.id}",
                source_channel=rep.source_channel,
                submitted_at=rep.created_at,
                primary_domain=primary_dom,
                classification=classification,
                risk_score=risk_score,
                findings=findings,
            )
        )

    for prev in previews:
        try:
            findings = json.loads(prev.findings_json) if prev.findings_json else {}
        except (json.JSONDecodeError, TypeError):
            findings = {}

        classification = findings.get("classification", "INCONCLUSIVE")
        risk_score = int(findings.get("risk_score", 0) or 0)
        analyzed_url = findings.get("analyzed_url") or prev.target_label or ""
        primary_dom = (
            findings.get("parsed_email", {}).get("sender_domain")
            or (extract_domain_from_url(analyzed_url) if analyzed_url.startswith(("http://", "https://")) else "")
        )
        mode = "website" if prev.report_type == "WEBSITE" else "email"
        detail_path = f"/analysis/{mode}/{prev.id}"

        inspected_submissions.append(
            {
                "id": prev.id,
                "record_source": "preview",
                "report_type": prev.report_type,
                "source_channel": prev.source,
                "target": analyzed_url or "(extension analysis)",
                "domain": primary_dom or "—",
                "classification": classification,
                "risk_score": risk_score,
                "submitted_at": prev.created_at,
                "detail_path": detail_path,
            }
        )

        all_records.extend(
            _extract_brandshield_from_findings(
                record_source="preview",
                record_id=prev.id,
                detail_path=detail_path,
                source_channel=prev.source,
                submitted_at=prev.created_at,
                primary_domain=primary_dom,
                classification=classification,
                risk_score=risk_score,
                findings=findings,
            )
        )

    summary = {
        "submissions_inspected": len(inspected_submissions),
        "brand_lookalike_signals": len(all_records),
        "high_severity_impersonations": sum(
            1 for r in all_records if r["risk_level"] in ("HIGH", "CRITICAL")
        ),
        "punycode_unicode_hits": sum(
            1 for r in all_records if r["unicode_punycode"] != "ASCII"
        ),
    }

    available_brands = sorted({r["suspected_brand"] for r in all_records if r["suspected_brand"]})
    available_detection_types = sorted({r["detection_type"] for r in all_records if r["detection_type"]})

    filtered = all_records
    if brand:
        filtered = [r for r in filtered if r["suspected_brand"].lower() == brand.lower()]
    if detection_type:
        filtered = [r for r in filtered if r["detection_type"].lower() == detection_type.lower()]
    if risk_level:
        filtered = [r for r in filtered if r["risk_level"].upper() == risk_level.upper()]
    if search:
        q = search.strip().lower()
        filtered = [
            r
            for r in filtered
            if any(
                q in str(v).lower()
                for v in (
                    r["suspected_brand"],
                    r["detected_domain"],
                    r["trusted_domain"],
                    r["detection_type"],
                    r["evidence_summary"],
                )
            )
        ]

    return {
        "summary": summary,
        "records": filtered,
        "inspected_submissions": inspected_submissions,
        "available_brands": available_brands,
        "available_detection_types": available_detection_types,
    }


def get_active_shield_summary(db: Session) -> Dict[str, Any]:
    """Return real Active Shield background scan and extension website protection telemetry."""
    shield_previews = (
        db.query(AnalysisPreview)
        .filter(AnalysisPreview.source == "active_shield")
        .order_by(AnalysisPreview.created_at.desc())
        .limit(100)
        .all()
    )
    ext_reports = (
        db.query(EmailReport)
        .filter(EmailReport.source_channel == "browser_extension")
        .order_by(EmailReport.created_at.desc())
        .limit(100)
        .all()
    )

    recent_scans: List[Dict[str, Any]] = []
    risk_dist = {"PHISHING": 0, "SUSPICIOUS": 0, "LIKELY_LEGITIMATE": 0, "INCONCLUSIVE": 0}
    brand_impersonations = 0

    for prev in shield_previews:
        try:
            findings = json.loads(prev.findings_json) if prev.findings_json else {}
        except (json.JSONDecodeError, TypeError):
            findings = {}
        cls = findings.get("classification", "INCONCLUSIVE")
        risk_dist[cls] = risk_dist.get(cls, 0) + 1
        bs = findings.get("brandshield")
        if bs:
            brand_impersonations += 1
        recent_scans.append(
            {
                "id": prev.id,
                "url": findings.get("analyzed_url") or prev.target_label,
                "domain": findings.get("domain") or "—",
                "classification": cls,
                "active_shield_classification": findings.get("active_shield_classification") or cls,
                "risk_score": int(findings.get("risk_score", 0) or 0),
                "suspected_brand": bs.get("suspected_brand") if isinstance(bs, dict) else None,
                "source": "active_shield",
                "scanned_at": prev.created_at,
                "detail_path": f"/analysis/website/{prev.id}",
            }
        )

    for rep in ext_reports:
        cls = rep.analysis.classification if rep.analysis else "INCONCLUSIVE"
        if cls in ("PHISHING", "SUSPICIOUS"):
            # Include extension-reported threats in the Active Shield SOC view
            recent_scans.append(
                {
                    "id": rep.id,
                    "url": rep.reported_url or rep.subject,
                    "domain": rep.sender_domain or "—",
                    "classification": cls,
                    "active_shield_classification": cls,
                    "risk_score": rep.analysis.risk_score if rep.analysis else 0,
                    "suspected_brand": None,
                    "source": "browser_extension",
                    "scanned_at": rep.created_at,
                    "detail_path": f"/reports/{rep.id}",
                }
            )

    recent_scans.sort(key=lambda x: str(x.get("scanned_at") or ""), reverse=True)
    threats_detected = risk_dist["PHISHING"] + sum(
        1 for r in ext_reports if r.analysis and r.analysis.classification == "PHISHING"
    )
    suspicious_count = risk_dist["SUSPICIOUS"] + sum(
        1 for r in ext_reports if r.analysis and r.analysis.classification == "SUSPICIOUS"
    )

    recent_alerts = [
        s for s in recent_scans if s["classification"] in ("PHISHING", "SUSPICIOUS") or s["suspected_brand"]
    ][:15]

    return {
        "summary": {
            "total_checked": len(shield_previews) + len(ext_reports),
            "background_scans": len(shield_previews),
            "threats_detected": threats_detected,
            "suspicious_websites": suspicious_count,
            "brand_impersonations": brand_impersonations,
            "last_scan_time": recent_scans[0]["scanned_at"] if recent_scans else None,
        },
        "risk_distribution": risk_dist,
        "recent_scans": recent_scans[:30],
        "recent_alerts": recent_alerts,
    }
