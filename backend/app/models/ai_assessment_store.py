from __future__ import annotations
from typing import Optional
from sqlalchemy.orm import Session

from .orm import AIComponentAssessmentORM
from .ai_assessment import AIComponentAssessment


def upsert_ai_assessment(db: Session, analysis_id: str, assessment: AIComponentAssessment) -> AIComponentAssessmentORM:
    row: Optional[AIComponentAssessmentORM] = db.query(AIComponentAssessmentORM).filter_by(analysis_id=analysis_id).one_or_none()
    if row is None:
        row = AIComponentAssessmentORM(analysis_id=analysis_id, data=assessment.to_json())
        db.add(row)
    else:
        row.data = assessment.to_json()
    db.commit()
    db.refresh(row)
    return row


def get_ai_assessment(db: Session, analysis_id: str) -> Optional[AIComponentAssessment]:
    row: Optional[AIComponentAssessmentORM] = db.query(AIComponentAssessmentORM).filter_by(analysis_id=analysis_id).one_or_none()
    if not row:
        return None
    return AIComponentAssessment.from_json(row.data)
