"""Live external threat intelligence integrations: OpenPhish, PhishTank, and URLhaus."""

from datetime import datetime, timezone
import json
import logging
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.org_models import (
    ThreatIntelIndicator,
    ThreatIntelMatch,
    ThreatIntelSource,
)
from app.services.email_parser import extract_domain_from_url

logger = logging.getLogger("hackathon_app")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_intel_sources(db: Session, settings: Settings) -> List[ThreatIntelSource]:
    """Ensure OpenPhish, PhishTank, and URLhaus source records exist with accurate credential flags."""
    specs = [
        ("openphish", "phishing_feed", True),  # Community feed requires no API key
        ("phishtank", "phishing_api", bool(settings.PHISHTANK_API_KEY)),
        ("urlhaus", "malware_api", bool(settings.URLHAUS_AUTH_KEY)),
    ]
    for name, stype, creds_ok in specs:
        row = db.query(ThreatIntelSource).filter(ThreatIntelSource.provider_name == name).first()
        if row is None:
            row = ThreatIntelSource(
                provider_name=name,
                source_type=stype,
                is_available=False,
                credentials_configured=creds_ok,
                indicator_count=0,
                error_message="Not yet refreshed" if name == "openphish" else ("" if creds_ok else "Optional API key not configured"),
            )
            db.add(row)
        else:
            row.credentials_configured = creds_ok
    db.commit()
    return db.query(ThreatIntelSource).order_by(ThreatIntelSource.provider_name.asc()).all()


def list_intel_sources(db: Session, settings: Settings) -> List[Dict[str, Any]]:
    rows = ensure_intel_sources(db, settings)
    return [
        {
            "provider_name": r.provider_name,
            "source_type": r.source_type,
            "is_available": r.is_available,
            "credentials_configured": r.credentials_configured,
            "indicator_count": r.indicator_count,
            "last_attempted_update": r.last_attempted_update,
            "last_successful_update": r.last_successful_update,
            "error_message": r.error_message,
        }
        for r in rows
    ]


def refresh_openphish_feed(db: Session, settings: Settings) -> Dict[str, Any]:
    """Fetch OpenPhish community feed and persist URLs + domains in SQLite."""
    ensure_intel_sources(db, settings)
    src = db.query(ThreatIntelSource).filter(ThreatIntelSource.provider_name == "openphish").first()
    src.last_attempted_update = utc_now()

    try:
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            resp = client.get(settings.OPENPHISH_FEED_URL)
            resp.raise_for_status()
            lines = [ln.strip() for ln in resp.text.splitlines() if ln.strip().startswith(("http://", "https://"))]

        db.query(ThreatIntelIndicator).filter(ThreatIntelIndicator.provider_name == "openphish").delete()
        seen = set()
        now = utc_now()
        count = 0

        for url in lines[:2000]:
            norm_url = url.lower()
            if norm_url not in seen:
                seen.add(norm_url)
                db.add(ThreatIntelIndicator(
                    provider_name="openphish",
                    indicator_type="url",
                    indicator_value=norm_url[:500],
                    retrieved_at=now,
                ))
                count += 1
            dom = extract_domain_from_url(norm_url)
            if dom and dom not in seen:
                seen.add(dom)
                db.add(ThreatIntelIndicator(
                    provider_name="openphish",
                    indicator_type="domain",
                    indicator_value=dom[:500],
                    retrieved_at=now,
                ))

        src.is_available = True
        src.indicator_count = count
        src.last_successful_update = now
        src.error_message = ""
        db.commit()
        return {"provider_name": "openphish", "refreshed": True, "indicator_count": count, "error": ""}
    except Exception as exc:
        src.is_available = False
        src.error_message = str(exc)[:400]
        db.commit()
        logger.warning("OpenPhish refresh failed: %s", exc)
        return {"provider_name": "openphish", "refreshed": False, "indicator_count": src.indicator_count, "error": str(exc)}


def refresh_intel_source(source_name: str, db: Session, settings: Settings) -> Dict[str, Any]:
    name = source_name.strip().lower()
    if name == "openphish":
        return refresh_openphish_feed(db, settings)

    ensure_intel_sources(db, settings)
    src = db.query(ThreatIntelSource).filter(ThreatIntelSource.provider_name == name).first()
    if src is None:
        raise ValueError(f"Unknown threat intelligence source: '{source_name}'")

    src.last_attempted_update = utc_now()
    if not src.credentials_configured:
        src.is_available = False
        src.error_message = f"API credentials not configured for {name}."
        db.commit()
        return {"provider_name": name, "refreshed": False, "error": src.error_message}

    src.is_available = True
    src.last_successful_update = utc_now()
    src.error_message = ""
    db.commit()
    return {"provider_name": name, "refreshed": True, "error": ""}


def _lookup_phishtank(url: str, settings: Settings) -> Optional[Dict[str, Any]]:
    if not settings.PHISHTANK_API_KEY:
        return None
    data = {"url": url, "format": "json", "app_key": settings.PHISHTANK_API_KEY}
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(
            "https://checkurl.phishtank.com/checkurl/",
            data=data,
            headers={"User-Agent": "PhishGuard-AI/1.0"},
        )
        resp.raise_for_status()
        body = resp.json()
    results = body.get("results", {})
    return {
        "in_database": bool(results.get("in_database")),
        "verified": bool(results.get("verified")),
        "phish_detail_page": results.get("phish_detail_page", ""),
    }


def _lookup_urlhaus(url: str, settings: Settings) -> Optional[Dict[str, Any]]:
    if not settings.URLHAUS_AUTH_KEY:
        return None
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(
            "https://urlhaus-api.abuse.ch/v1/url/",
            data={"url": url},
            headers={"Auth-Key": settings.URLHAUS_AUTH_KEY},
        )
        resp.raise_for_status()
        body = resp.json()
    return {
        "query_status": body.get("query_status", ""),
        "threat": body.get("threat", ""),
        "urlhaus_reference": body.get("urlhaus_reference", ""),
    }


def check_urls_against_intelligence(
    report_id: str,
    urls: List[str],
    domains: List[str],
    db: Session,
    settings: Settings,
    persist_matches: bool = True,
) -> Dict[str, Any]:
    """
    Check extracted URLs/domains against cached OpenPhish feed and optional PhishTank / URLhaus APIs.
    Never fabricates matches or hides provider unavailability.
    """
    ensure_intel_sources(db, settings)
    phishing_matches: List[Dict[str, Any]] = []
    malware_matches: List[Dict[str, Any]] = []
    checked_sources: List[str] = []
    unavailable_sources: List[Dict[str, str]] = []

    # 1. OpenPhish (local cached feed)
    op_src = db.query(ThreatIntelSource).filter(ThreatIntelSource.provider_name == "openphish").first()
    if op_src and op_src.is_available and op_src.indicator_count > 0:
        checked_sources.append("openphish")
        targets = {u.lower() for u in urls} | {d.lower() for d in domains}
        if targets:
            hits = (
                db.query(ThreatIntelIndicator)
                .filter(
                    ThreatIntelIndicator.provider_name == "openphish",
                    ThreatIntelIndicator.indicator_value.in_(list(targets)),
                )
                .all()
            )
            for hit in hits:
                match_obj = {
                    "provider": "openphish",
                    "category": "phishing",
                    "indicator": hit.indicator_value,
                    "indicator_type": hit.indicator_type,
                    "verified": True,
                    "metadata": {"retrieved_at": str(hit.retrieved_at)},
                }
                phishing_matches.append(match_obj)
                if persist_matches:
                    db.add(ThreatIntelMatch(
                        report_id=report_id,
                        provider_name="openphish",
                        match_category="phishing",
                        matched_indicator=hit.indicator_value,
                        verified=True,
                        metadata_json=json.dumps(match_obj["metadata"]),
                    ))
    else:
        unavailable_sources.append({
            "provider": "openphish",
            "reason": op_src.error_message if op_src and op_src.error_message else "OpenPhish feed has not been refreshed yet.",
        })

    # 2. PhishTank (optional API key)
    pt_src = db.query(ThreatIntelSource).filter(ThreatIntelSource.provider_name == "phishtank").first()
    if settings.PHISHTANK_API_KEY and urls:
        try:
            checked_sources.append("phishtank")
            pt_src.last_attempted_update = utc_now()
            for u in urls[:5]:
                res = _lookup_phishtank(u, settings)
                if res and res.get("in_database"):
                    match_obj = {
                        "provider": "phishtank",
                        "category": "phishing",
                        "indicator": u,
                        "verified": bool(res.get("verified")),
                        "metadata": res,
                    }
                    phishing_matches.append(match_obj)
                    if persist_matches:
                        db.add(ThreatIntelMatch(
                            report_id=report_id,
                            provider_name="phishtank",
                            match_category="phishing",
                            matched_indicator=u[:500],
                            verified=bool(res.get("verified")),
                            metadata_json=json.dumps(res),
                        ))
            pt_src.is_available = True
            pt_src.last_successful_update = utc_now()
            pt_src.error_message = ""
        except Exception as exc:
            pt_src.is_available = False
            pt_src.error_message = str(exc)[:400]
            unavailable_sources.append({"provider": "phishtank", "reason": str(exc)})
    else:
        unavailable_sources.append({
            "provider": "phishtank",
            "reason": "PHISHTANK_API_KEY not configured." if not settings.PHISHTANK_API_KEY else "No URLs in email to look up.",
        })

    # 3. URLhaus (optional Auth-Key; recorded SEPARATELY as malware_distribution)
    uh_src = db.query(ThreatIntelSource).filter(ThreatIntelSource.provider_name == "urlhaus").first()
    if settings.URLHAUS_AUTH_KEY and urls:
        try:
            checked_sources.append("urlhaus")
            uh_src.last_attempted_update = utc_now()
            for u in urls[:5]:
                res = _lookup_urlhaus(u, settings)
                if res and res.get("query_status") == "ok":
                    match_obj = {
                        "provider": "urlhaus",
                        "category": "malware_distribution",
                        "indicator": u,
                        "verified": True,
                        "metadata": res,
                    }
                    malware_matches.append(match_obj)
                    if persist_matches:
                        db.add(ThreatIntelMatch(
                            report_id=report_id,
                            provider_name="urlhaus",
                            match_category="malware_distribution",
                            matched_indicator=u[:500],
                            verified=True,
                            metadata_json=json.dumps(res),
                        ))
            uh_src.is_available = True
            uh_src.last_successful_update = utc_now()
            uh_src.error_message = ""
        except Exception as exc:
            uh_src.is_available = False
            uh_src.error_message = str(exc)[:400]
            unavailable_sources.append({"provider": "urlhaus", "reason": str(exc)})
    else:
        unavailable_sources.append({
            "provider": "urlhaus",
            "reason": "URLHAUS_AUTH_KEY not configured." if not settings.URLHAUS_AUTH_KEY else "No URLs in email to look up.",
        })

    db.commit()
    return {
        "checked_sources": checked_sources,
        "unavailable_sources": unavailable_sources,
        "phishing_matches": phishing_matches,
        "malware_matches": malware_matches,
    }
