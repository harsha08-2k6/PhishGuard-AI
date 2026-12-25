"""Cross-email indicator extraction and transparent campaign correlation engine."""

import json
from typing import Any, Dict, List, Set

from sqlalchemy.orm import Session

from app.models.org_models import (
    AnalysisResult,
    Campaign,
    CampaignReport,
    EmailReport,
    ExtractedIndicator,
    SecurityAlert,
)
from app.services.email_parser import ParsedEmail

# Common consumer/enterprise domains that must NOT alone trigger a campaign
COMMON_BENIGN_DOMAINS: Set[str] = {
    "gmail.com",
    "outlook.com",
    "hotmail.com",
    "yahoo.com",
    "icloud.com",
    "proton.me",
    "microsoft.com",
    "google.com",
    "apple.com",
    "amazon.com",
}


def extract_and_store_indicators(
    db: Session,
    report: EmailReport,
    parsed: ParsedEmail,
    correlation: Dict[str, Any],
) -> List[ExtractedIndicator]:
    """Extract sender, reply-to, URL, and lookalike indicators and store them in SQLite."""
    suspicious_evidence_text = " ".join(
        f"{s.get('signal_key', '')} {s.get('evidence', '')}"
        for s in correlation.get("suspicious_signals", [])
    ).lower()

    is_high_risk_report = correlation["classification"] in ("PHISHING", "SUSPICIOUS")
    candidates: List[Dict[str, Any]] = []
    seen: Set[tuple[str, str]] = set()

    def add_ind(itype: str, ivalue: str, is_susp: bool, note: str) -> None:
        val = (ivalue or "").strip().lower()
        if not val or (itype, val) in seen:
            return
        seen.add((itype, val))
        candidates.append({
            "indicator_type": itype,
            "indicator_value": val,
            "is_suspicious": is_susp,
            "evidence_note": note[:300],
        })

    if parsed.sender_domain:
        sender_susp = is_high_risk_report and (
            parsed.sender_domain not in COMMON_BENIGN_DOMAINS
            or parsed.sender_domain in suspicious_evidence_text
        )
        add_ind("sender_domain", parsed.sender_domain, sender_susp, f"From domain in report {report.id[:8]}")

    if parsed.reply_to_domain and parsed.reply_to_domain != parsed.sender_domain:
        add_ind("reply_to_domain", parsed.reply_to_domain, True, "Reply-To domain differs from sender domain")

    for url_dom in parsed.url_domains:
        url_susp = is_high_risk_report or (url_dom in suspicious_evidence_text)
        add_ind("url_domain", url_dom, url_susp, f"Extracted URL destination domain: {url_dom}")

    for sig in correlation.get("suspicious_signals", []):
        skey = sig.get("signal_key", "")
        if skey.startswith("lookalike_domain_"):
            dom = skey.replace("lookalike_domain_", "", 1)
            add_ind("lookalike_domain", dom, True, sig.get("reason", "Lookalike domain pattern"))
        elif skey == "ip_based_url":
            add_ind("ip_host", sig.get("evidence", ""), True, "Raw IP hostname in URL")

    stored: List[ExtractedIndicator] = []
    for item in candidates:
        row = ExtractedIndicator(
            report_id=report.id,
            indicator_type=item["indicator_type"],
            indicator_value=item["indicator_value"],
            is_suspicious=item["is_suspicious"],
            evidence_note=item["evidence_note"],
        )
        db.add(row)
        stored.append(row)

    db.commit()
    for row in stored:
        db.refresh(row)
    return stored


def correlate_report_into_campaigns(
    db: Session,
    report: EmailReport,
    analysis: AnalysisResult,
    indicators: List[ExtractedIndicator],
) -> Dict[str, Any]:
    """
    Compare suspicious indicators from this report against prior reports.
    Only correlates when >= 2 PHISHING/SUSPICIOUS reports share a non-common suspicious indicator.
    """
    if analysis.classification not in ("PHISHING", "SUSPICIOUS"):
        return {"campaign_detected": False, "campaign_id": None, "shared_indicators": []}

    correlatable = [
        ind for ind in indicators
        if ind.is_suspicious and ind.indicator_value not in COMMON_BENIGN_DOMAINS
    ]
    if not correlatable:
        return {"campaign_detected": False, "campaign_id": None, "shared_indicators": []}

    shared_matches: List[ExtractedIndicator] = []
    matched_report_ids: Set[str] = set()

    for ind in correlatable:
        prior = (
            db.query(ExtractedIndicator)
            .join(EmailReport, ExtractedIndicator.report_id == EmailReport.id)
            .join(AnalysisResult, AnalysisResult.report_id == EmailReport.id)
            .filter(
                ExtractedIndicator.report_id != report.id,
                ExtractedIndicator.indicator_value == ind.indicator_value,
                ExtractedIndicator.is_suspicious.is_(True),
                AnalysisResult.classification.in_(("PHISHING", "SUSPICIOUS")),
            )
            .all()
        )
        if prior:
            shared_matches.append(ind)
            for p in prior:
                matched_report_ids.add(p.report_id)

    if not shared_matches or not matched_report_ids:
        return {"campaign_detected": False, "campaign_id": None, "shared_indicators": []}

    # Weighted correlation check across shared suspicious indicators (threshold >= 40)
    # Malicious/phishing URL match = 40, suspicious URL/lookalike/IP domain = 30,
    # repeated Reply-To/sender domain = 25, matching intent = 15.
    weighted_score = 0
    for m in shared_matches:
        if m.indicator_type in ("ip_host", "lookalike_domain"):
            weighted_score += 40
        elif m.indicator_type == "url_domain":
            weighted_score += 40
        elif m.indicator_type in ("reply_to_domain", "sender_domain"):
            weighted_score += 30
        else:
            weighted_score += 15

    if weighted_score < 40:
        return {"campaign_detected": False, "campaign_id": None, "shared_indicators": []}

    shared_values = sorted({m.indicator_value for m in shared_matches})
    all_related_ids = matched_report_ids | {report.id}

    # Check if an active campaign already covers any of these matched reports
    existing_link = (
        db.query(CampaignReport)
        .filter(CampaignReport.report_id.in_(list(matched_report_ids)))
        .first()
    )

    if existing_link:
        campaign = db.query(Campaign).filter(Campaign.id == existing_link.campaign_id).first()
    else:
        campaign = None

    related_reports = db.query(EmailReport).filter(EmailReport.id.in_(list(all_related_ids))).all()
    sender_domains = sorted({r.sender_domain for r in related_reports if r.sender_domain})
    url_domains = sorted({
        ind.indicator_value
        for ind in db.query(ExtractedIndicator)
        .filter(
            ExtractedIndicator.report_id.in_(list(all_related_ids)),
            ExtractedIndicator.indicator_type == "url_domain",
        )
        .all()
    })

    evidence_notes = [
        f"{len(all_related_ids)} reported emails share suspicious indicator(s): {', '.join(shared_values)}",
        f"Observed across sender domain(s): {', '.join(sender_domains) or 'none'}",
    ]
    risk_level = "CRITICAL" if len(all_related_ids) >= 3 or analysis.risk_score >= 80 else "HIGH"

    if campaign is None:
        campaign = Campaign(
            title=f"Coordinated Campaign: {', '.join(shared_values[:2])}",
            status="NEW",
            risk_level=risk_level,
            shared_indicators_json=json.dumps(shared_values),
            related_sender_domains_json=json.dumps(sender_domains),
            related_url_domains_json=json.dumps(url_domains),
            supporting_evidence_json=json.dumps(evidence_notes),
            first_reported_at=min(r.created_at for r in related_reports),
            latest_reported_at=max(r.created_at for r in related_reports),
        )
        db.add(campaign)
        db.commit()
        db.refresh(campaign)

        # Auto-generate organisational security alert for the newly detected campaign
        alert = SecurityAlert(
            campaign_id=campaign.id,
            title=f"Potential Phishing Campaign Detected ({', '.join(shared_values[:2])})",
            message=(
                f"Multiple employees ({len(all_related_ids)} reports) have reported suspicious emails "
                f"sharing indicator(s): {', '.join(shared_values)}. "
                "Do not click links, enter credentials, or approve financial requests from these messages. "
                "Verify unexpected requests through official internal channels."
            ),
            severity=risk_level,
            status="ACTIVE",
            shared_indicators_json=json.dumps(shared_values),
            recommended_steps_json=json.dumps([
                "Review connected reports in Attack Campaigns.",
                "Confirm whether the shared domain/sender is an authorized third party.",
                "Publish or acknowledge the organisational warning for affected departments.",
            ]),
            created_by="PhishGuard Correlation Engine",
        )
        db.add(alert)
        db.commit()
    else:
        existing_shared = set(json.loads(campaign.shared_indicators_json))
        campaign.shared_indicators_json = json.dumps(sorted(existing_shared | set(shared_values)))
        campaign.related_sender_domains_json = json.dumps(sender_domains)
        campaign.related_url_domains_json = json.dumps(url_domains)
        campaign.supporting_evidence_json = json.dumps(evidence_notes)
        campaign.latest_reported_at = max(r.created_at for r in related_reports)
        campaign.risk_level = risk_level
        db.commit()

    # Link any unlinked related reports to this campaign
    for rid in all_related_ids:
        exists = (
            db.query(CampaignReport)
            .filter(CampaignReport.campaign_id == campaign.id, CampaignReport.report_id == rid)
            .first()
        )
        if not exists:
            db.add(
                CampaignReport(
                    campaign_id=campaign.id,
                    report_id=rid,
                    matched_indicator=", ".join(shared_values),
                )
            )
    db.commit()

    return {
        "campaign_detected": True,
        "campaign_id": campaign.id,
        "shared_indicators": shared_values,
        "related_report_count": len(all_related_ids),
    }
