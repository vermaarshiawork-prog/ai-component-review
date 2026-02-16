from __future__ import annotations
"""
Workflow controller for staged Celery orchestration.
Decides the next task based on current submission status.

Constraints:
- Only pass submission_id between tasks via Celery
- Persist intermediate outputs
- Idempotent stages; retryable independently
"""

from typing import Optional, List, Dict
from sqlalchemy.orm import Session

from app.models.db import SessionLocal
from app.models.orm import Submission, SubmissionStatus, Analysis
from .tasks import (
    validation_task,
    repository_scan_task,
    detector_analysis_task,
    risk_aggregation_task,
    report_generation_task,
)
from app.services.repository_scanner import scan_repository


def _get_db() -> Session:
    return SessionLocal()


def _get_submission(db: Session, submission_id: str) -> Optional[Submission]:
    return db.query(Submission).filter_by(id=submission_id).one_or_none()


def start(submission_id: str) -> None:
    """Start workflow for a submission. Enqueue validation."""
    validation_task.delay(submission_id)


def advance(submission_id: str) -> None:
    """Advance workflow based on current status."""
    db = _get_db()
    try:
        sub = _get_submission(db, submission_id)
        if not sub:
            return
        status = sub.status
        if status in {SubmissionStatus.RECEIVED, SubmissionStatus.SUBMITTED}:
            validation_task.delay(submission_id)
        elif status == SubmissionStatus.VALIDATED:
            repository_scan_task.delay(submission_id)
        elif status == SubmissionStatus.SCANNED:
            detector_analysis_task.delay(submission_id)
        elif status == SubmissionStatus.ANALYZED:
            risk_aggregation_task.delay(submission_id)
        elif status == SubmissionStatus.AGGREGATED:
            report_generation_task.delay(submission_id)
        elif status in {SubmissionStatus.COMPLETED, SubmissionStatus.FAILED}:
            # Terminal states; do nothing
            return
        else:
            # Unknown status - try validation
            validation_task.delay(submission_id)
    finally:
        db.close()


def _compute_diff_and_targets(db: Session, submission_id: str) -> Dict[str, object]:
    """Compute repository diff categories and decide target detectors.

    Returns a dict with keys: changed (dict of flags), target_detectors (list[str]).
    """
    sub = db.query(Submission).filter_by(id=submission_id).one_or_none()
    analysis = db.query(Analysis).filter_by(submission_id=submission_id).one_or_none()
    targets: List[str] = []
    changed: Dict[str, bool] = {"dependencies": False, "config_logging": False, "ai_providers": False}
    if not sub or not analysis:
        return {"changed": changed, "target_detectors": targets}

    # Fresh scan to compare metadata
    try:
        ctx, _meta, repo_path = scan_repository(sub.repo_url, workdir="/tmp")
    except Exception:
        # If scan fails, fallback to run all detectors
        return {"changed": changed, "target_detectors": ["ai_providers", "telemetry", "config_risks", "pii_patterns", "test_playwright"]}

    prev = (analysis.meta or {}).get("repo_context", {})
    # Dependencies
    prev_deps = prev.get("dependencies", {})
    changed["dependencies"] = (prev_deps != (ctx.dependencies or {}))
    # Config / logging signals
    prev_cfg = set(prev.get("config_files", []) or [])
    prev_tel = set(prev.get("telemetry_tools", []) or [])
    prev_obs = set(prev.get("observability_tools", []) or [])
    now_cfg = set(ctx.config_files or [])
    now_tel = set(ctx.telemetry_tools or [])
    now_obs = set(ctx.observability_tools or [])
    changed["config_logging"] = (prev_cfg != now_cfg) or (prev_tel != now_tel) or (prev_obs != now_obs)
    # AI providers
    prev_ai = set(prev.get("ai_providers_detected", []) or [])
    now_ai = set(ctx.ai_providers_detected or [])
    changed["ai_providers"] = (prev_ai != now_ai)

    # Decide targets per rules
    only_deps = changed["dependencies"] and not (changed["config_logging"] or changed["ai_providers"])
    only_cfg = changed["config_logging"] and not (changed["dependencies"] or changed["ai_providers"])
    only_ai = changed["ai_providers"] and not (changed["dependencies"] or changed["config_logging"])

    if only_ai:
        targets = ["ai_providers"]
    elif only_cfg:
        targets = ["telemetry", "config_risks", "pii_patterns"]
    elif only_deps:
        targets = []  # dependency/vuln modules not implemented; fallback will skip detectors
    else:
        # Mixed changes: run all known detectors
        targets = ["ai_providers", "telemetry", "config_risks", "pii_patterns", "test_playwright"]

    return {"changed": changed, "target_detectors": targets}


def rerun_intelligent(submission_id: str) -> str:
    """Perform intelligent rerun based on repository diff and enqueue appropriate tasks.

    Returns the stage name triggered.
    """
    db = _get_db()
    try:
        sub = _get_submission(db, submission_id)
        if not sub:
            return "NONE"
        analysis = db.query(Analysis).filter_by(submission_id=submission_id).one_or_none()
        if not analysis:
            repository_scan_task.delay(submission_id)
            return "REPOSITORY_SCAN"

        info = _compute_diff_and_targets(db, submission_id)
        targets = info.get("target_detectors", [])
        analysis.meta = (analysis.meta or {})
        analysis.meta["rerun_intelligent"] = info
        db.commit()

        if targets:
            analysis.meta["target_detectors"] = targets
            db.commit()
            detector_analysis_task.delay(submission_id)
            return "DETECTOR_ANALYSIS"
        else:
            # No targeted detectors to run (deps-only change) — skip to aggregation of existing findings
            risk_aggregation_task.delay(submission_id)
            return "RISK_AGGREGATION"
    finally:
        db.close()
