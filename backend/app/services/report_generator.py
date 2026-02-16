from __future__ import annotations
"""
Report Generation Service

Reads persisted and aggregated results to produce a structured compliance report JSON.
Does not perform any file IO; relies solely on database records.
"""
from typing import Dict, List, Optional
from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.orm import (
    Submission,
    Analysis,
    Finding,
    AuditLog,
    ModuleCategory,
    RiskLevel,
)
from app.models.ai_assessment_store import get_ai_assessment


def _level_str(level: Optional[RiskLevel]) -> Optional[str]:
    return level.value if level else None


def _group_findings_by_category(findings: List[Finding]) -> Dict[str, List[Finding]]:
    buckets: Dict[str, List[Finding]] = defaultdict(list)
    for f in findings:
        buckets[f.category.value].append(f)
    return buckets


def _derive_module_level(findings: List[Finding]) -> str:
    # If any RED then RED, else if any YELLOW then YELLOW else GREEN
    has_red = any(f.level == RiskLevel.RED for f in findings)
    has_yellow = any(f.level == RiskLevel.YELLOW for f in findings)
    if has_red:
        return RiskLevel.RED.value
    if has_yellow:
        return RiskLevel.YELLOW.value
    return RiskLevel.GREEN.value


def _module_recommendation(category: str) -> str:
    if category == ModuleCategory.SECURITY.value:
        return "Remove secrets from repo; enforce secret scanning; apply CI security checks."
    if category == ModuleCategory.PRIVACY_DATA.value:
        return "Eliminate PII in code/logs; use synthetic test data; implement masking/anonymization."
    if category == ModuleCategory.AI_GOVERNANCE.value:
        return "Validate approved AI providers/models; review data residency and contractual terms."
    if category == ModuleCategory.INTEGRATION_ARCH.value:
        return "Ensure telemetry is encrypted and PII-free; validate observability controls and test isolation."
    if category == ModuleCategory.OPEN_SOURCE.value:
        return "Generate SBOM; review licenses; update vulnerable dependencies."
    return "General remediation guidance."


def generate_report(db: Session, submission_id: str) -> Dict[str, object]:
    sub: Optional[Submission] = db.query(Submission).filter_by(id=submission_id).one_or_none()
    if not sub:
        raise ValueError("Submission not found")

    analysis: Optional[Analysis] = db.query(Analysis).filter_by(submission_id=submission_id).one_or_none()
    if not analysis:
        raise ValueError("Analysis not found for submission")

    findings: List[Finding] = db.query(Finding).filter_by(analysis_id=analysis.id).all()
    ai_assessment = get_ai_assessment(db, analysis.id)
    audit_logs: List[AuditLog] = db.query(AuditLog).filter_by(submission_id=submission_id).order_by(AuditLog.created_at.asc()).all()

    # Module results
    buckets = _group_findings_by_category(findings)
    module_results: List[Dict[str, object]] = []
    # To enrich module results with governance fields, consult aggregated data recorded in analysis.meta
    aggregated: Dict[str, object] = (analysis.meta or {}).get("aggregated", {})  # optional future storage
    agg_modules: Dict[str, Dict[str, object]] = {}
    if isinstance(aggregated, dict):
        for m in aggregated.get("module_results", []) if isinstance(aggregated.get("module_results", []), list) else []:
            # m is expected to be a dict with keys matching RiskResult
            key = m.get("key") or m.get("category")
            if key:
                agg_modules[str(key)] = m

    for cat, items in buckets.items():
        # Fallbacks if not present in aggregated meta
        agg = agg_modules.get(cat, {})
        module_results.append({
            "category": cat,
            "level": _derive_module_level(items),
            "findings_count": len(items),
            "findings": [
                {
                    "title": f.title,
                    "description": f.description,
                    "evidence_path": f.evidence_path,
                    "cvss": f.cvss,
                    "evidence_snippet": f.evidence_snippet,
                } for f in items
            ],
            "recommendation": agg.get("recommendation") or _module_recommendation(cat),
            "rule_id": agg.get("rule_id"),
            "policy_reference": agg.get("policy_reference"),
            "remediation_steps": agg.get("remediation_steps") or ([agg.get("recommendation")] if agg.get("recommendation") else []),
            "confidence": agg.get("confidence_score"),
        })

    report: Dict[str, object] = {
        "submission": {
            "id": sub.id,
            "component_name": sub.component_name,
            "version": sub.version,
            "business_purpose": sub.business_purpose,
            "data_processing": sub.data_processing,
            "deployment_info": sub.deployment_info,
            "repo_url": sub.repo_url,
            "status": sub.status.value,
        },
        "repo_metadata": {
            "commit": analysis.commit_hash,
            "default_branch": analysis.default_branch,
        },
        "analysis_summary": {
            "overall_score": analysis.overall_score,
            "overall_level": _level_str(analysis.overall_level),
            "reasons": (analysis.meta or {}).get("aggregate_reasons", []),
        },
        "module_results": module_results,
        "ai_component_assessment": (ai_assessment.to_json() if ai_assessment else None),
        "recommendations": [
            {
                "title": "ServiceNow escalation",
                "remediation": "If issues persist or policy support is required, escalate via ServiceNow.",
                "priority": "Medium",
                "link": None  # To be populated when SNOW integration is available
            }
        ],
        "audit_trail": [
            {
                "actor": log.actor,
                "action": log.action,
                "details": log.details_json,
                "timestamp": str(log.created_at),
            } for log in audit_logs
        ]
    }

    # Persist into analysis meta for retrieval
    analysis.meta = (analysis.meta or {})
    analysis.meta["report"] = report
    db.commit()

    return report
