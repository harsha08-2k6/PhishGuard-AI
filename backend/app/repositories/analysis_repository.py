"""Repository for EmailAnalysis SQLite persistence and real dashboard statistics."""

import json
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.analysis import EmailAnalysis


class AnalysisRepository:
    """CRUD and aggregation queries for PhishGuard AI analyses."""

    def create(
        self,
        db: Session,
        sender_address: str,
        subject: str,
        classification: str,
        risk_score: int,
        findings: Dict[str, Any],
    ) -> EmailAnalysis:
        record = EmailAnalysis(
            sender_address=sender_address[:255],
            subject=subject[:300],
            classification=classification,
            risk_score=risk_score,
            findings_json=json.dumps(findings),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def list_analyses(self, db: Session, skip: int = 0, limit: int = 50) -> List[EmailAnalysis]:
        return (
            db.query(EmailAnalysis)
            .order_by(EmailAnalysis.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_id(self, db: Session, analysis_id: str) -> Optional[EmailAnalysis]:
        return db.query(EmailAnalysis).filter(EmailAnalysis.id == analysis_id).first()

    def get_statistics(self, db: Session) -> Dict[str, Any]:
        total = db.query(func.count(EmailAnalysis.id)).scalar() or 0
        avg_score = db.query(func.avg(EmailAnalysis.risk_score)).scalar()
        rows = (
            db.query(EmailAnalysis.classification, func.count(EmailAnalysis.id))
            .group_by(EmailAnalysis.classification)
            .all()
        )
        counts = {cls: count for cls, count in rows}
        return {
            "total_analyses": int(total),
            "average_risk_score": round(float(avg_score), 1) if avg_score is not None else 0.0,
            "by_classification": {
                "PHISHING": counts.get("PHISHING", 0),
                "SUSPICIOUS": counts.get("SUSPICIOUS", 0),
                "LIKELY_LEGITIMATE": counts.get("LIKELY_LEGITIMATE", 0),
                "INCONCLUSIVE": counts.get("INCONCLUSIVE", 0),
            },
        }


analysis_repo = AnalysisRepository()
