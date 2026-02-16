from __future__ import annotations
from typing import Optional, List, Dict
from sqlalchemy.orm import Session

from .celery_app import celery_app
from app.models.db import SessionLocal
from app.models.orm import Submission, SubmissionStatus, Analysis, Finding, ModuleCategory, RiskLevel, AuditLog
from app.services.validation_engine import validate_submission, ValidationStatus
from app.services.repository_scanner import scan_repository, RepositoryContext
from app.services.detectors import run_all_detectors, run_detectors
from app.services.risk_aggregation import aggregate


def _get_db() -> Session:
    return SessionLocal()


def _get_submission(db: Session, submission_id: str) -> Optional[Submission]:
    return db.query(Submission).filter_by(id=submission_id).one_or_none()


def _get_or_create_analysis(db: Session, submission_id: str) -> Analysis:
    a = db.query(Analysis).filter_by(submission_id=submission_id).one_or_none()
    if a is None:
        a = Analysis(submission_id=submission_id)
        db.add(a)
        db.commit()
        db.refresh(a)
    return a

def _is_cancelled(analysis: Analysis) -> bool:
    meta = analysis.meta or {}
    return bool(meta.get("cancelled"))


def _log(db: Session, submission_id: Optional[str], analysis_id: Optional[str], action: str, details: Dict):
    log = AuditLog(submission_id=submission_id, analysis_id=analysis_id, action=action, details_json=details)
    db.add(log)
    db.commit()


@celery_app.task(name="jobs.validation", bind=True)
def validation_task(self, submission_id: str):
    db = _get_db()
    try:
        sub = _get_submission(db, submission_id)
        if not sub:
            return
        # Idempotency: if already validated or beyond, return
        if sub.status in {SubmissionStatus.VALIDATED, SubmissionStatus.SCANNED, SubmissionStatus.ANALYZED, SubmissionStatus.AGGREGATED, SubmissionStatus.COMPLETED}:
            return
        sub.status = SubmissionStatus.SUBMITTED
        db.commit()
        data = {
            "component_name": sub.component_name,
            "version": sub.version,
            "business_purpose": sub.business_purpose,
            "data_processing": sub.data_processing,
            "deployment_info": sub.deployment_info,
            "repo_url": sub.repo_url,
        }
        result = validate_submission(data)
        _log(db, submission_id, None, "validation_result", {"status": result.status.value, "reasons": result.reasons})
        if result.status == ValidationStatus.VALID:
            sub.status = SubmissionStatus.VALIDATED
            db.commit()
        else:
            sub.status = SubmissionStatus.FAILED if result.status == ValidationStatus.REJECTED else SubmissionStatus.VALIDATION_FAILED
            db.commit()
            raise self.retry()
    except Exception as e:
        # Mark failed, allow retry
        if sub:
            sub.status = SubmissionStatus.FAILED
            db.commit()
        raise self.retry(exc=e)
    finally:
        db.close()


@celery_app.task(name="jobs.scan", bind=True)
def repository_scan_task(self, submission_id: str):
    db = _get_db()
    try:
        sub = _get_submission(db, submission_id)
        if not sub or sub.status not in {SubmissionStatus.VALIDATED, SubmissionStatus.SCANNED}:
            return
        analysis = _get_or_create_analysis(db, submission_id)
        # Cancellation check
        if _is_cancelled(analysis):
            _log(db, submission_id, analysis.id, "scan_skipped_cancelled", {})
            return
        # Idempotency: if clone path exists in meta, skip clone
        ctx, meta, repo_path = scan_repository(sub.repo_url, workdir="/tmp")
        analysis.commit_hash = meta.get("commit")
        analysis.default_branch = meta.get("default_branch")
        analysis.cloned_path = repo_path
        analysis.meta = (analysis.meta or {})
        analysis.meta["repo_context"] = {
            "project_type": ctx.project_type,
            "dependencies": ctx.dependencies,
            "ai_providers_detected": ctx.ai_providers_detected,
            "telemetry_tools": ctx.telemetry_tools,
            "observability_tools": ctx.observability_tools,
            "test_frameworks": ctx.test_frameworks,
            "possible_sensitive_patterns": ctx.possible_sensitive_patterns,
            "config_files": ctx.config_files,
            # evidence_map omitted to avoid excessive size; keep counts only
            "evidence_counts": {k: len(v) for k, v in ctx.evidence_map.items()},
        }
        db.commit()
        _log(db, submission_id, analysis.id, "scan_completed", {"meta": meta})
        sub.status = SubmissionStatus.SCANNED
        db.commit()
    except Exception as e:
        if sub:
            sub.status = SubmissionStatus.FAILED
            db.commit()
        raise self.retry(exc=e)
    finally:
        db.close()


@celery_app.task(name="jobs.detectors", bind=True)
def detector_analysis_task(self, submission_id: str):
    db = _get_db()
    try:
        sub = _get_submission(db, submission_id)
        if not sub or sub.status not in {SubmissionStatus.SCANNED, SubmissionStatus.ANALYZED}:
            return
        analysis = _get_or_create_analysis(db, submission_id)
        # Cancellation check
        if _is_cancelled(analysis):
            _log(db, submission_id, analysis.id, "detectors_skipped_cancelled", {})
            return
        # Reconstruct context (limited) from meta; detectors rely on fields not raw evidence
        meta_ctx = (analysis.meta or {}).get("repo_context", {})
        ctx = RepositoryContext(
            project_type=meta_ctx.get("project_type"),
            dependencies=meta_ctx.get("dependencies", {}),
            ai_providers_detected=meta_ctx.get("ai_providers_detected", []),
            telemetry_tools=meta_ctx.get("telemetry_tools", []),
            observability_tools=meta_ctx.get("observability_tools", []),
            test_frameworks=meta_ctx.get("test_frameworks", []),
            possible_sensitive_patterns=meta_ctx.get("possible_sensitive_patterns", []),
            config_files=meta_ctx.get("config_files", []),
            evidence_map={},  # evidence omitted to keep payload small
        )
        # Optional targeted detectors based on workflow controller hints
        target: Optional[list] = (analysis.meta or {}).get("target_detectors")
        findings = run_all_detectors(ctx) if not target else run_detectors(ctx, target)
        # Clear target hints after use
        if target:
            analysis.meta["target_detectors"] = []
        # Persist findings idempotently: remove previous findings for analysis
        db.query(Finding).filter_by(analysis_id=analysis.id).delete()
        for f in findings:
            cat = ModuleCategory.OPEN_SOURCE  # default; category will be set during aggregation
            # Map category by heuristic similar to aggregation
            title = (f.title or "").lower()
            if "secret" in title or "environment variable" in title:
                cat = ModuleCategory.SECURITY
            elif "pii" in title or "ssn" in title or "credit card" in title:
                cat = ModuleCategory.PRIVACY_DATA
            elif "ai provider" in title or "ai" in title:
                cat = ModuleCategory.AI_GOVERNANCE
            elif "telemetry" in title or "observability" in title or "playwright" in title:
                cat = ModuleCategory.INTEGRATION_ARCH
            db.add(Finding(
                analysis_id=analysis.id,
                module_key=cat.value,
                category=cat,
                score=0,  # to be filled by aggregation
                level=RiskLevel.GREEN,
                title=f.title,
                description=f.description,
                evidence_path=f.evidence_path,
                evidence_snippet=f.evidence_snippet,
                cvss=f.cvss,
                weight=1.0,
                meta={},
            ))
        db.commit()
        _log(db, submission_id, analysis.id, "detectors_completed", {"count": len(findings), "targeted": bool(target)})
        sub.status = SubmissionStatus.ANALYZED
        db.commit()
    except Exception as e:
        if sub:
            sub.status = SubmissionStatus.FAILED
            db.commit()
        raise self.retry(exc=e)
    finally:
        db.close()


@celery_app.task(name="jobs.aggregate", bind=True)
def risk_aggregation_task(self, submission_id: str):
    db = _get_db()
    try:
        sub = _get_submission(db, submission_id)
        if not sub or sub.status not in {SubmissionStatus.ANALYZED, SubmissionStatus.AGGREGATED}:
            return
        analysis = _get_or_create_analysis(db, submission_id)
        # Cancellation check
        if _is_cancelled(analysis):
            _log(db, submission_id, analysis.id, "aggregation_skipped_cancelled", {})
            return
        # Load findings
        frows: List[Finding] = db.query(Finding).filter_by(analysis_id=analysis.id).all()
        # Convert to detector Finding-like objects for aggregation
        agg_findings = []
        for fr in frows:
            agg_findings.append(Finding(
                analysis_id=fr.analysis_id,  # not used by aggregation
                module_key=fr.module_key,
                category=fr.category,
                score=fr.score,
                level=fr.level,
                title=fr.title,
                description=fr.description,
                evidence_path=fr.evidence_path,
                evidence_snippet=fr.evidence_snippet,
                cvss=fr.cvss,
                weight=fr.weight,
                meta=fr.meta,
            ))
        result = aggregate(agg_findings)
        analysis.overall_score = result.get("overall_score")
        analysis.overall_level = result.get("overall_level")
        # Update finding scores/levels from module_results mapping
        # For simplicity, we keep existing findings and not split by module; future: separate ModuleResult table
        analysis.meta = (analysis.meta or {})
        analysis.meta["aggregate_reasons"] = result.get("reasons", [])
        # Persist aggregated module results for reporting enrichment
        analysis.meta["aggregated"] = {
            "module_results": [
                {
                    "key": mr.key,
                    "category": mr.category.value,
                    "score": mr.score,
                    "level": mr.level.value,
                    "recommendation": mr.recommendation,
                    "rule_id": mr.rule_id,
                    "policy_reference": mr.policy_reference,
                    "remediation_steps": mr.remediation_steps,
                    "confidence_score": mr.confidence_score,
                }
                for mr in result.get("module_results", [])
            ]
        }
        db.commit()
        _log(db, submission_id, analysis.id, "aggregation_completed", {"overall": analysis.overall_score})
        sub.status = SubmissionStatus.AGGREGATED
        db.commit()
    except Exception as e:
        if sub:
            sub.status = SubmissionStatus.FAILED
            db.commit()
        raise self.retry(exc=e)
    finally:
        db.close()


@celery_app.task(name="jobs.report", bind=True)
def report_generation_task(self, submission_id: str):
    db = _get_db()
    try:
        sub = _get_submission(db, submission_id)
        if not sub or sub.status not in {SubmissionStatus.AGGREGATED, SubmissionStatus.COMPLETED}:
            return
        analysis = _get_or_create_analysis(db, submission_id)
        # Cancellation check
        if _is_cancelled(analysis):
            _log(db, submission_id, analysis.id, "report_skipped_cancelled", {})
            return
        # Build report JSON
        findings = db.query(Finding).filter_by(analysis_id=analysis.id).all()
        report = {
            "submission": {
                "id": sub.id,
                "component_name": sub.component_name,
                "version": sub.version,
                "repo_url": sub.repo_url,
            },
            "analysis_summary": {
                "overall_score": analysis.overall_score,
                "overall_level": analysis.overall_level.value if analysis.overall_level else None,
                "reasons": (analysis.meta or {}).get("aggregate_reasons", []),
            },
            "findings": [
                {
                    "module_key": f.module_key,
                    "category": f.category.value,
                    "title": f.title,
                    "description": f.description,
                    "evidence_path": f.evidence_path,
                    "cvss": f.cvss
                } for f in findings
            ]
        }
        analysis.meta = (analysis.meta or {})
        analysis.meta["report"] = report
        db.commit()
        _log(db, submission_id, analysis.id, "report_completed", {"size": len(report.get("findings", []))})
        sub.status = SubmissionStatus.COMPLETED
        db.commit()
    except Exception as e:
        if sub:
            sub.status = SubmissionStatus.FAILED
            db.commit()
        raise self.retry(exc=e)
    finally:
        db.close()
