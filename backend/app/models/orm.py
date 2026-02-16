from __future__ import annotations
from enum import Enum
from uuid import uuid4
from typing import Optional

from sqlalchemy import (
    String,
    Integer,
    Text,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Float,
    Boolean,
    JSON,
    Index,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class SubmissionStatus(str, Enum):
    # Legacy
    RECEIVED = "RECEIVED"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    VALIDATED = "VALIDATED"
    ANALYSIS_IN_PROGRESS = "ANALYSIS_IN_PROGRESS"
    ANALYZED = "ANALYZED"
    REPORTED = "REPORTED"
    # Workflow statuses
    SUBMITTED = "SUBMITTED"
    SCANNED = "SCANNED"
    AGGREGATED = "AGGREGATED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class RiskLevel(str, Enum):
    GREEN = "GREEN"
    YELLOW = "YELLOW"
    RED = "RED"


class ModuleCategory(str, Enum):
    INTEGRATION_ARCH = "integration_architecture"
    OPEN_SOURCE = "open_source"
    AI_GOVERNANCE = "ai_governance"
    PRIVACY_DATA = "privacy_data"
    SECURITY = "security"


class InstallationLocation(str, Enum):
    LAPTOP = "laptop"
    MOBILE = "mobile"
    SAP_DATA_CENTER = "sap_data_center"
    SAP_PRODUCTION_SERVER = "sap_production_server"


class Submission(Base):
    __tablename__ = "submissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    foss_name: Mapped[str] = mapped_column(String(255), index=True)  # Replaces component_name
    version: Mapped[str] = mapped_column(String(64))
    business_purpose: Mapped[str] = mapped_column(Text)  # Max 1000 chars, AI-related
    installation_locations: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # List of locations
    data_processing: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # {has_data_processing, explanation}
    repo_url: Mapped[str] = mapped_column(Text)

    # Legacy fields (kept for backward compatibility)
    component_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    deployment_info: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    status: Mapped[SubmissionStatus] = mapped_column(
        SAEnum(SubmissionStatus), default=SubmissionStatus.RECEIVED, index=True
    )
    description_quality: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    correlation_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    analyses: Mapped[list["Analysis"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    submission_id: Mapped[str] = mapped_column(
        ForeignKey("submissions.id", ondelete="CASCADE"), index=True
    )
    started_at: Mapped[Optional[DateTime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[DateTime]] = mapped_column(DateTime(timezone=True), nullable=True)

    overall_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    overall_level: Mapped[Optional[RiskLevel]] = mapped_column(
        SAEnum(RiskLevel), nullable=True, index=True
    )
    decision: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    escalated: Mapped[bool] = mapped_column(Boolean, default=False)

    commit_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    default_branch: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    cloned_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Intermediate outputs and report storage
    meta: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    submission: Mapped["Submission"] = relationship(back_populates="analyses")
    findings: Mapped[list["Finding"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
    ai_assessment: Mapped[Optional["AIComponentAssessmentORM"]] = relationship(
        back_populates="analysis", uselist=False, cascade="all, delete-orphan"
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    analysis_id: Mapped[str] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), index=True
    )
    module_key: Mapped[str] = mapped_column(String(64), index=True)
    category: Mapped[ModuleCategory] = mapped_column(SAEnum(ModuleCategory), index=True)
    score: Mapped[int] = mapped_column(Integer)
    level: Mapped[RiskLevel] = mapped_column(SAEnum(RiskLevel), index=True)

    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    evidence_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evidence_snippet: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cvss: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    meta: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    analysis: Mapped["Analysis"] = relationship(back_populates="findings")

    __table_args__ = (
        Index("ix_findings_module_category", "module_key", "category"),
    )


class AIComponentAssessmentORM(Base):
    __tablename__ = "ai_component_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    analysis_id: Mapped[str] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), unique=True, index=True
    )
    data: Mapped[dict] = mapped_column(JSON)  # serialized AIComponentAssessment model

    analysis: Mapped["Analysis"] = relationship(back_populates="ai_assessment")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    submission_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("submissions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    analysis_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), nullable=True, index=True
    )
    actor: Mapped[str] = mapped_column(String(64), default="system")
    action: Mapped[str] = mapped_column(String(128))
    details_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    submission: Mapped["Submission"] = relationship(back_populates="audit_logs")
    analysis: Mapped["Analysis"] = relationship(back_populates="audit_logs")
