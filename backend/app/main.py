from __future__ import annotations
from typing import Optional, Dict, Any, List
from enum import Enum

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.models.db import get_db, init_db, get_database_url
from app.models.orm import Submission, SubmissionStatus, Analysis, AuditLog, Finding
from app.jobs.workflow import start as workflow_start, advance as workflow_advance, rerun_intelligent as workflow_rerun_intelligent
from app.jobs.tasks import (
    validation_task,
    repository_scan_task,
    detector_analysis_task,
    risk_aggregation_task,
    report_generation_task,
)

app = FastAPI(title="AI Compliance Workflow API")

# Enable CORS for local frontend dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Simple health check
@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


# Auto-init SQLite dev database on startup (creates tables if missing)
@app.on_event("startup")
def _startup_init_db() -> None:
    url = get_database_url()
    if url.startswith("sqlite"):
        try:
            init_db()
        except Exception:
            # Avoid crashing startup; improvements can log this via a logger
            pass


# -----------------------------
# Request/Response models
# -----------------------------

# AI-related keywords for server-side validation
AI_KEYWORDS = [
    'model', 'ml', 'machine learning', 'training', 'inference', 'llm', 'nlp',
    'computer vision', 'classification', 'prediction', 'neural', 'deep learning',
    'ai', 'artificial intelligence', 'transformer', 'embedding', 'vector',
    'chatbot', 'generative', 'gpt', 'bert', 'rag', 'fine-tuning', 'reinforcement'
]

class InstallationLocationEnum(str, Enum):
    laptop = "laptop"
    mobile = "mobile"
    sap_data_center = "sap_data_center"
    sap_production_server = "sap_production_server"

class DataProcessingInfo(BaseModel):
    has_data_processing: bool
    explanation: Optional[str] = None

class SubmissionCreateRequest(BaseModel):
    foss_name: str = Field(..., min_length=1, description="FOSS (Free and Open Source Software) name")
    version: str = Field(..., description="Version in X.Y or X.Y.Z format")
    business_purpose: str = Field(..., max_length=1000, description="AI-related business purpose")
    installation_locations: List[InstallationLocationEnum] = Field(..., min_length=1)
    data_processing: DataProcessingInfo
    repo_url: str

    @field_validator('foss_name')
    @classmethod
    def validate_foss_name(cls, v: str) -> str:
        import re
        if not re.match(r'^[a-zA-Z0-9\-_ ]+$', v):
            raise ValueError('FOSS Name must be alphanumeric (-, _, spaces allowed)')
        return v.strip()

    @field_validator('version')
    @classmethod
    def validate_version(cls, v: str) -> str:
        import re
        if not re.match(r'^\d+\.\d+(\.\d+)?$', v):
            raise ValueError('Version must be in format X.Y or X.Y.Z (numbers and dots only)')
        return v.strip()

    @field_validator('business_purpose')
    @classmethod
    def validate_business_purpose(cls, v: str) -> str:
        lower = v.lower()
        if not any(kw in lower for kw in AI_KEYWORDS):
            raise ValueError('Your purpose does not appear to involve AI usage. Please submit a non-AI request instead.')
        return v.strip()

    @field_validator('repo_url')
    @classmethod
    def validate_repo_url(cls, v: str) -> str:
        import re
        if not re.match(r'^https?://.+\.git$', v):
            raise ValueError('Repo URL must be a valid .git URL')
        return v.strip()

class SubmissionCreateResponse(BaseModel):
    id: str
    status: str

class StatusResponse(BaseModel):
    stage: str
    last_update_time: Optional[str] = None

class ReportResponse(BaseModel):
    report: Dict[str, Any]

class RerunResponse(BaseModel):
    stage_triggered: str

class CancelResponse(BaseModel):
    status: str


# -----------------------------
# Helpers
# -----------------------------

def _latest_log_time(db: Session, submission_id: str) -> Optional[str]:
    log = db.query(AuditLog).filter_by(submission_id=submission_id).order_by(AuditLog.created_at.desc()).first()
    return str(log.created_at) if log else None


def _ensure_submission(db: Session, submission_id: str) -> Submission:
    sub = db.query(Submission).filter_by(id=submission_id).one_or_none()
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found")
    return sub


# -----------------------------
# Routes
# -----------------------------

@app.post("/submissions", response_model=SubmissionCreateResponse)
def create_submission(payload: SubmissionCreateRequest, db: Session = Depends(get_db)):
    # Convert installation_locations to list of strings for JSON storage
    installation_locs = [loc.value for loc in payload.installation_locations]
    
    # Build data_processing dict
    data_proc = {
        "has_data_processing": payload.data_processing.has_data_processing,
        "explanation": payload.data_processing.explanation,
    }
    
    sub = Submission(
        foss_name=payload.foss_name,
        component_name=payload.foss_name,  # Legacy field compatibility
        version=payload.version,
        business_purpose=payload.business_purpose,
        installation_locations=installation_locs,
        data_processing=data_proc,
        repo_url=payload.repo_url,
        status=SubmissionStatus.SUBMITTED,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    # Trigger workflow asynchronously
    workflow_start(sub.id)

    return SubmissionCreateResponse(id=sub.id, status=sub.status.value)


@app.get("/submissions/{submission_id}/status", response_model=StatusResponse)
def get_status(submission_id: str, db: Session = Depends(get_db)):
    sub = _ensure_submission(db, submission_id)
    return StatusResponse(stage=sub.status.value, last_update_time=_latest_log_time(db, submission_id))


@app.get("/submissions/{submission_id}/report", response_model=ReportResponse)
def get_report(submission_id: str, db: Session = Depends(get_db)):
    sub = _ensure_submission(db, submission_id)
    if sub.status != SubmissionStatus.COMPLETED:
        raise HTTPException(status_code=409, detail="Report not available until workflow is COMPLETED")
    analysis = db.query(Analysis).filter_by(submission_id=submission_id).one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    report = (analysis.meta or {}).get("report")
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return ReportResponse(report=report)


@app.post("/submissions/{submission_id}/rerun", response_model=RerunResponse)
def rerun_failed_stage(submission_id: str, db: Session = Depends(get_db)):
    sub = _ensure_submission(db, submission_id)
    if sub.status == SubmissionStatus.COMPLETED:
        raise HTTPException(status_code=409, detail="Submission already completed")

    analysis = db.query(Analysis).filter_by(submission_id=submission_id).one_or_none()
    stage_triggered = None

    # Determine next stage to rerun based on persisted outputs
    if sub.status in {SubmissionStatus.FAILED, SubmissionStatus.VALIDATION_FAILED}:
        if not analysis:
            validation_task.delay(submission_id)
            stage_triggered = "VALIDATION"
        else:
            meta_ctx = (analysis.meta or {}).get("repo_context")
            if not meta_ctx:
                repository_scan_task.delay(submission_id)
                stage_triggered = "REPOSITORY_SCAN"
            else:
                findings_exist = db.query(Finding).filter_by(analysis_id=analysis.id).count() > 0
                if not findings_exist:
                    detector_analysis_task.delay(submission_id)
                    stage_triggered = "DETECTOR_ANALYSIS"
                elif analysis.overall_score is None:
                    risk_aggregation_task.delay(submission_id)
                    stage_triggered = "RISK_AGGREGATION"
                else:
                    report_generation_task.delay(submission_id)
                    stage_triggered = "REPORT_GENERATION"
    else:
        # Intelligent rerun when mid-pipeline; else advance
        if sub.status in {SubmissionStatus.SCANNED, SubmissionStatus.ANALYZED}:
            stage_triggered = workflow_rerun_intelligent(submission_id)
        else:
            workflow_advance(submission_id)
            stage_triggered = "ADVANCE"

    if not stage_triggered:
        raise HTTPException(status_code=400, detail="Unable to determine rerun stage")

    return RerunResponse(stage_triggered=stage_triggered)


@app.post("/submissions/{submission_id}/cancel", response_model=CancelResponse)
def cancel_workflow(submission_id: str, db: Session = Depends(get_db)):
    sub = _ensure_submission(db, submission_id)
    analysis = db.query(Analysis).filter_by(submission_id=submission_id).one_or_none()
    if not analysis:
        # Create an analysis row to store cancellation flag
        analysis = Analysis(submission_id=submission_id)
        db.add(analysis)
        db.commit()
        db.refresh(analysis)

    analysis.meta = (analysis.meta or {})
    analysis.meta["cancelled"] = True
    sub.status = SubmissionStatus.FAILED
    db.commit()

    return CancelResponse(status="cancelled")
