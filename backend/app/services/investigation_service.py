"""Orchestrates email investigation, indicator extraction, and cross-email campaign correlation."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.org_models import AnalysisPreview, AnalysisResult, EmailReport, ExtractedIndicator
from app.repositories.analysis_repository import analysis_repo
from app.services.campaign_correlator import (
    correlate_report_into_campaigns,
    extract_and_store_indicators,
)
from app.services.email_parser import ParsedEmail, extract_domain_from_url, parse_email_fields
from app.services.evidence_correlator import correlate_evidence
from app.services.explanation_service import generate_explanation
from app.services.graph_analyzer import build_relationship_graph
from app.services.identity_analyzer import analyze_identity
from app.services.infra_enrichment import enrich_domain_infrastructure
from app.services.ml_classifier import predict_with_ml
from app.services.semantic_analyzer import analyze_semantics
from app.services.threat_intel_service import check_urls_against_intelligence
from app.services.url_analyzer import analyze_urls

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_modules.llm.client import LLMClient, LLMConfig  # noqa: E402


def _build_llm_client(settings: Settings) -> LLMClient:
    provider = (settings.LLM_PROVIDER or "mock").lower()
    if provider == "gemini":
        api_key = settings.GEMINI_API_KEY or settings.LLM_API_KEY
        model = settings.GEMINI_MODEL or settings.LLM_MODEL
    else:
        api_key = settings.LLM_API_KEY
        model = settings.LLM_MODEL

    return LLMClient(
        LLMConfig(
            provider=settings.LLM_PROVIDER,
            api_key=api_key,
            model=model,
            base_url=settings.LLM_BASE_URL,
            temperature=settings.LLM_TEMPERATURE,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
        )
    )


def _compute_findings(
    parsed: ParsedEmail,
    settings: Settings,
    use_llm: bool,
    threat_intel_report: Optional[Dict[str, Any]] = None,
    dom_signals: Optional[Dict[str, Any]] = None,
    infrastructure: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    llm_client = _build_llm_client(settings)

    semantic_report = analyze_semantics(parsed, use_llm=use_llm, llm_client=llm_client)
    identity_report = analyze_identity(parsed)
    url_report = analyze_urls(parsed)
    graph_report = build_relationship_graph(parsed, identity_report, semantic_report, url_report)
    ml_report = predict_with_ml(parsed)

    correlation = correlate_evidence(
        parsed=parsed,
        semantic_report=semantic_report,
        identity_report=identity_report,
        url_report=url_report,
        graph_report=graph_report,
        ml_report=ml_report,
        threat_intel_report=threat_intel_report,
        dom_signals=dom_signals,
        infrastructure=infrastructure,
    )

    explanation = generate_explanation(
        parsed=parsed,
        semantic_report=semantic_report,
        identity_report=identity_report,
        url_report=url_report,
        graph_report=graph_report,
        correlation=correlation,
        use_llm=use_llm,
        llm_client=llm_client,
    )

    parsed_metadata = {
        "sender_email": parsed.sender_email,
        "sender_domain": parsed.sender_domain,
        "display_name": parsed.display_name,
        "reply_to_email": parsed.reply_to_email,
        "reply_to_domain": parsed.reply_to_domain,
        "to_addresses": parsed.to_addresses,
        "cc_addresses": parsed.cc_addresses,
        "date": parsed.date,
        "message_id": parsed.message_id,
        "received_hops_count": len(parsed.received_headers),
        "has_html_body": parsed.has_html_body,
        "attachments_metadata": parsed.attachments_metadata,
        "subject": parsed.subject,
        "url_count": len(parsed.raw_urls),
        "url_domains": parsed.url_domains,
        "auth_headers": parsed.auth_headers,
        "warnings": parsed.warnings,
    }

    return {
        "parsed_email": parsed_metadata,
        "classification": correlation["classification"],
        "risk_score": correlation["risk_score"],
        "score_note": correlation["score_note"],
        "score_breakdown": correlation["score_breakdown"],
        "semantic_analysis": semantic_report,
        "identity_analysis": identity_report,
        "url_analysis": url_report,
        "threat_intelligence": threat_intel_report or {},
        "dom_signals": dom_signals or {},
        "infrastructure": infrastructure or {},
        "relationship_graph": graph_report,
        "ml_classification": ml_report,
        "confirmed_observations": correlation["confirmed_observations"],
        "suspicious_signals": correlation["suspicious_signals"],
        "hypotheses": correlation["hypotheses"],
        "conflicting_evidence": correlation["conflicting_evidence"],
        "unavailable_information": correlation["unavailable_information"],
        "explanation": explanation,
        "_correlation_raw": correlation,
    }


def analyze_url_preview(
    url: str,
    page_title: str,
    db: Session,
    settings: Settings,
    use_llm: bool = True,
    dom_signals: Optional[Dict[str, Any]] = None,
    enable_infra: bool = True,
) -> Dict[str, Any]:
    """Analyze a website URL using the central engine without persisting a report."""
    domain = extract_domain_from_url(url)
    ext_links = (dom_signals or {}).get("external_links", [])
    visible_excerpt = (dom_signals or {}).get("visible_text_excerpt", "")
    body_text = f"{url}\n{visible_excerpt}".strip()
    if ext_links:
        body_text += "\n" + "\n".join(str(x) for x in ext_links[:15])

    parsed = parse_email_fields(
        sender_email=f"website@{domain}" if domain else "website@unknown.invalid",
        display_name=page_title or domain,
        subject=page_title or f"Website check: {domain}",
        body=body_text,
    )

    threat_intel_report = check_urls_against_intelligence(
        report_id="preview",
        urls=parsed.raw_urls,
        domains=parsed.url_domains,
        db=db,
        settings=settings,
        persist_matches=False,
    )

    infrastructure = enrich_domain_infrastructure(url, domain, enable_live_lookups=enable_infra)
    dom_payload = dict(dom_signals or {})
    if dom_payload:
        dom_payload["page_url"] = url

    bundle = _compute_findings(
        parsed,
        settings,
        use_llm,
        threat_intel_report=threat_intel_report,
        dom_signals=dom_payload or None,
        infrastructure=infrastructure,
    )
    bundle.pop("_correlation_raw")

    prior_suspicious_count = (
        db.query(ExtractedIndicator)
        .filter(
            ExtractedIndicator.indicator_value == domain,
            ExtractedIndicator.is_suspicious.is_(True),
        )
        .count()
        if domain
        else 0
    )

    # Build compact BrandShield & Active Shield summary from existing findings
    from app.repositories.org_repository import _extract_brandshield_from_findings

    brandshield_hits = _extract_brandshield_from_findings(
        record_source="preview",
        record_id="preview",
        detail_path="",
        source_channel="active_shield",
        submitted_at=None,
        primary_domain=domain or "",
        classification=bundle.get("classification", "INCONCLUSIVE"),
        risk_score=int(bundle.get("risk_score", 0) or 0),
        findings=bundle,
    )
    intel_matches = bundle.get("threat_intelligence", {}).get("matches", []) or []
    cls = bundle.get("classification", "INCONCLUSIVE")
    if intel_matches and cls == "PHISHING":
        active_shield_label = "Confirmed Threat"
    elif cls == "PHISHING":
        active_shield_label = "High-Risk Phishing"
    elif brandshield_hits:
        active_shield_label = "Potential Brand Impersonation"
    elif cls == "SUSPICIOUS":
        active_shield_label = "Suspicious"
    else:
        active_shield_label = "No known threat detected"

    return {
        "analyzed_url": url,
        "domain": domain,
        "page_title": page_title,
        "previously_reported_malicious_count": prior_suspicious_count,
        "brandshield": brandshield_hits[0] if brandshield_hits else None,
        "active_shield_classification": active_shield_label,
        **bundle,
    }


def _recommendation_for_classification(classification: str, report_type: str = "WEBSITE") -> str:
    noun = "website" if report_type == "WEBSITE" else "email"
    return {
        "PHISHING": f"Avoid this {noun}.",
        "SUSPICIOUS": f"Use caution and verify the {noun}.",
        "LIKELY_LEGITIMATE": "No significant threat detected.",
        "INCONCLUSIVE": "Insufficient evidence to determine safety.",
    }.get(classification, "Insufficient evidence to determine safety.")


def create_website_analysis_preview(
    url: str,
    page_title: str,
    source: str,
    user_id: Optional[str],
    db: Session,
    settings: Settings,
    use_llm: bool = True,
    dom_signals: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run website analysis and store an AnalysisPreview for new-tab rendering."""
    preview_data = analyze_url_preview(
        url=url,
        page_title=page_title,
        db=db,
        settings=settings,
        use_llm=use_llm,
        dom_signals=dom_signals,
        enable_infra=(source != "active_shield"),
    )
    preview_data["report_type"] = "WEBSITE"
    preview_data["source"] = source
    preview_data["final_recommendation"] = _recommendation_for_classification(
        preview_data["classification"], "WEBSITE"
    )

    row = AnalysisPreview(
        report_type="WEBSITE",
        source=source[:40],
        target_label=(page_title or url)[:300],
        findings_json=json.dumps(preview_data),
        reported_by_user_id=user_id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return {
        "analysis_id": row.id,
        "created_at": row.created_at,
        "promoted_report_id": row.promoted_report_id,
        **preview_data,
    }


def create_email_analysis_preview(
    parsed: ParsedEmail,
    source: str,
    user_id: Optional[str],
    db: Session,
    settings: Settings,
    use_llm: bool = True,
) -> Dict[str, Any]:
    """Run email analysis (Gmail/Outlook/Web) and store an AnalysisPreview for new-tab rendering."""
    threat_intel_report = check_urls_against_intelligence(
        report_id="preview",
        urls=parsed.raw_urls,
        domains=parsed.url_domains,
        db=db,
        settings=settings,
        persist_matches=False,
    )
    bundle = _compute_findings(parsed, settings, use_llm, threat_intel_report=threat_intel_report)
    bundle.pop("_correlation_raw")
    bundle["report_type"] = "EMAIL"
    bundle["source"] = source
    bundle["final_recommendation"] = _recommendation_for_classification(bundle["classification"], "EMAIL")

    row = AnalysisPreview(
        report_type="EMAIL",
        source=source[:40],
        target_label=(parsed.subject or parsed.sender_email or "Email Analysis")[:300],
        findings_json=json.dumps(bundle),
        reported_by_user_id=user_id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return {
        "analysis_id": row.id,
        "created_at": row.created_at,
        "promoted_report_id": row.promoted_report_id,
        **bundle,
    }


def get_extension_analysis(analysis_id: str, db: Session) -> Optional[Dict[str, Any]]:
    """Retrieve an analysis by ID from AnalysisPreview or AnalysisResult."""
    preview = db.query(AnalysisPreview).filter(AnalysisPreview.id == analysis_id).first()
    if preview:
        data = json.loads(preview.findings_json)
        return {
            "analysis_id": preview.id,
            "report_type": preview.report_type,
            "source": preview.source,
            "created_at": preview.created_at,
            "promoted_report_id": preview.promoted_report_id,
            **data,
        }

    ar = db.query(AnalysisResult).filter(AnalysisResult.id == analysis_id).first()
    if ar:
        data = json.loads(ar.findings_json)
        rep = ar.report
        return {
            "analysis_id": ar.id,
            "report_type": rep.report_type if rep else "EMAIL",
            "source": rep.source_channel if rep else "web_portal",
            "created_at": ar.created_at,
            "promoted_report_id": rep.id if rep else None,
            **data,
        }
    return None


def submit_and_investigate_report(
    parsed: ParsedEmail,
    db: Session,
    settings: Settings,
    reported_by_user_id: Optional[str] = None,
    use_llm: bool = True,
    source_channel: str = "web_portal",
    report_type: str = "EMAIL",
    reported_url: str = "",
    page_title: str = "",
) -> Dict[str, Any]:
    """Create EmailReport, check external threat intel, run investigation, and correlate campaigns."""
    # Prevent duplicate URL reports within 5 minutes
    if reported_url:
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
        existing = (
            db.query(EmailReport)
            .filter(
                EmailReport.reported_url == reported_url[:500],
                EmailReport.created_at >= cutoff,
            )
            .order_by(EmailReport.created_at.desc())
            .first()
        )
        if existing and existing.analysis:
            findings = json.loads(existing.analysis.findings_json)
            return {
                "report_id": existing.id,
                "analysis_id": existing.analysis.id,
                "created_at": existing.created_at,
                "investigation_status": existing.investigation_status,
                "source_channel": existing.source_channel,
                "reported_url": existing.reported_url,
                "page_title": existing.page_title,
                "duplicate_prevented": True,
                "campaign_correlation": {"campaign_detected": False, "campaign_id": None, "shared_indicators": []},
                **findings,
            }

    report = EmailReport(
        reported_by_user_id=reported_by_user_id,
        sender_address=(parsed.sender_email or "(missing)")[:255],
        sender_domain=parsed.sender_domain[:255],
        display_name=parsed.display_name[:200],
        reply_to_address=parsed.reply_to_email[:255],
        subject=(parsed.subject or "(no subject)")[:300],
        body_preview=parsed.plain_text_body[:240],
        retained_body=parsed.plain_text_body if settings.RETAIN_FULL_EMAIL_BODY else None,
        source_channel=source_channel[:40],
        report_type=report_type[:20],
        reported_url=reported_url[:500],
        page_title=page_title[:300],
        investigation_status="COMPLETED",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    threat_intel_report = check_urls_against_intelligence(
        report_id=report.id,
        urls=parsed.raw_urls,
        domains=parsed.url_domains,
        db=db,
        settings=settings,
    )

    bundle = _compute_findings(parsed, settings, use_llm, threat_intel_report=threat_intel_report)
    correlation_raw = bundle.pop("_correlation_raw")

    analysis = AnalysisResult(
        report_id=report.id,
        classification=bundle["classification"],
        risk_score=bundle["risk_score"],
        intent=bundle["semantic_analysis"].get("intent", "unknown_intent"),
        findings_json=json.dumps(bundle),
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    indicators = extract_and_store_indicators(db, report, parsed, correlation_raw)
    campaign_info = correlate_report_into_campaigns(db, report, analysis, indicators)

    return {
        "report_id": report.id,
        "analysis_id": analysis.id,
        "created_at": report.created_at,
        "investigation_status": report.investigation_status,
        "source_channel": report.source_channel,
        "report_type": report.report_type,
        "reported_url": report.reported_url,
        "page_title": report.page_title,
        "duplicate_prevented": False,
        "campaign_correlation": campaign_info,
        **bundle,
    }


def reanalyze_existing_report(
    report: EmailReport,
    parsed: ParsedEmail,
    db: Session,
    settings: Settings,
    use_llm: bool = True,
) -> Dict[str, Any]:
    """Re-run analysis on an existing EmailReport and update its AnalysisResult."""
    bundle = _compute_findings(parsed, settings, use_llm)
    bundle.pop("_correlation_raw")

    if report.analysis:
        report.analysis.classification = bundle["classification"]
        report.analysis.risk_score = bundle["risk_score"]
        report.analysis.intent = bundle["semantic_analysis"].get("intent", "unknown_intent")
        report.analysis.findings_json = json.dumps(bundle)
        analysis = report.analysis
    else:
        analysis = AnalysisResult(
            report_id=report.id,
            classification=bundle["classification"],
            risk_score=bundle["risk_score"],
            intent=bundle["semantic_analysis"].get("intent", "unknown_intent"),
            findings_json=json.dumps(bundle),
        )
        db.add(analysis)

    report.investigation_status = "COMPLETED"
    db.commit()
    db.refresh(analysis)

    return {
        "report_id": report.id,
        "analysis_id": analysis.id,
        "created_at": report.created_at,
        "investigation_status": report.investigation_status,
        **bundle,
    }


def run_phishing_investigation(
    parsed: ParsedEmail,
    db: Session,
    settings: Settings,
    use_llm: bool = True,
) -> Dict[str, Any]:
    """Direct analysis endpoint helper (persists to both legacy EmailAnalysis and organisational EmailReport)."""
    bundle = _compute_findings(parsed, settings, use_llm)
    bundle.pop("_correlation_raw")

    saved = analysis_repo.create(
        db=db,
        sender_address=parsed.sender_email or "(missing)",
        subject=parsed.subject or "(no subject)",
        classification=bundle["classification"],
        risk_score=bundle["risk_score"],
        findings=bundle,
    )

    return {
        "analysis_id": saved.id,
        "created_at": saved.created_at,
        **bundle,
    }
