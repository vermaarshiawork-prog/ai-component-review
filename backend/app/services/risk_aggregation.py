from __future__ import annotations
"""
Risk Aggregation Engine

Consumes detector Findings (no file reads) and produces module-level RiskResults
and an overall system risk with weighted scoring and audit reasons.
"""
from typing import List, Dict, Optional, Tuple

from app.risk_engine.base import RiskResult, RiskLevel, ModuleCategory, Finding

# Default weights per module category
MODULE_WEIGHTS: Dict[ModuleCategory, float] = {
    ModuleCategory.SECURITY: 2.0,
    ModuleCategory.PRIVACY_DATA: 1.8,
    ModuleCategory.AI_GOVERNANCE: 1.5,
    ModuleCategory.INTEGRATION_ARCH: 1.2,
    ModuleCategory.OPEN_SOURCE: 1.4,
}


def level_from_score(score: int) -> RiskLevel:
    if score <= 33:
        return RiskLevel.GREEN
    if score <= 66:
        return RiskLevel.YELLOW
    return RiskLevel.RED


def _classify_finding_category(f: Finding) -> ModuleCategory:
    title = (f.title or "").lower()
    if "secret" in title or "environment variable" in title:
        return ModuleCategory.SECURITY
    if "pii" in title or "ssn" in title or "credit card" in title:
        return ModuleCategory.PRIVACY_DATA
    if "ai provider" in title or "ai" in title:
        return ModuleCategory.AI_GOVERNANCE
    if "telemetry" in title or "observability" in title or "playwright" in title:
        return ModuleCategory.INTEGRATION_ARCH
    # default
    return ModuleCategory.OPEN_SOURCE


def _score_category(findings: List[Finding], cat: ModuleCategory) -> Tuple[int, str]:
    """Return (score, recommendation) for a given category based on its findings."""
    if not findings:
        return 0, "No relevant findings; mark as GREEN unless policy overrides."

    score = 0
    rec = []

    if cat == ModuleCategory.SECURITY:
        for f in findings:
            t = (f.title or "").lower()
            if "secret" in t:
                score = max(score, 80)
                rec.append("Remove secrets from repo; rotate keys; use a secrets manager.")
            elif "environment" in t:
                score = max(score, 40)
                rec.append("Ensure env vars are not logged; validate secure handling.")
            if f.cvss and f.cvss > 7.0:
                score = 100
                rec.append("High severity vulnerability (CVSS>7); immediate remediation required.")
        if score == 0:
            score = 20
            rec.append("General hardening: review security posture and CI checks.")

    elif cat == ModuleCategory.PRIVACY_DATA:
        for f in findings:
            t = (f.title or "").lower()
            if "ssn" in t or "credit card" in t:
                score = max(score, 70)
                rec.append("Remove sensitive patterns; use synthetic test data; scrub logs.")
            elif "email" in t:
                score = max(score, 50)
                rec.append("Avoid storing personal emails in code/logs; apply hashing or masking.")
        if score == 0:
            score = 25
            rec.append("Validate data minimization and privacy-by-design.")

    elif cat == ModuleCategory.AI_GOVERNANCE:
        count = len(findings)
        if count > 0:
            score = min(50 + 10 * (count - 1), 70)  # more providers → slightly higher risk
            rec.append("Validate approved AI vendors/models; review data residency and terms.")
        else:
            score = 0
            rec.append("No AI integrations detected.")

    elif cat == ModuleCategory.INTEGRATION_ARCH:
        tel = sum(1 for f in findings if "telemetry" in (f.title or "").lower())
        obs = sum(1 for f in findings if "observability" in (f.title or "").lower())
        pw = sum(1 for f in findings if "playwright" in (f.title or "").lower())
        base = 30 if (tel or obs or pw) else 0
        base += min(10 * tel, 20)
        base += 10 if obs else 0
        base += 10 if pw else 0
        score = min(base, 60)
        if tel:
            rec.append("Ensure telemetry is encrypted, PII-free, and retained per policy.")
        if obs:
            rec.append("Verify logging levels, storage region compliance, and access controls.")
        if pw:
            rec.append("Isolate test environments; remove real credentials; avoid production data.")
        if not rec:
            rec.append("No integration risks detected.")

    elif cat == ModuleCategory.OPEN_SOURCE:
        # Without OSS detector yet, default GREEN; future modules will populate
        score = 0
        rec.append("No OSS governance findings from detectors; ensure SBOM and license review.")

    return int(score), " " .join(rec)


def aggregate(findings: List[Finding], policies: Optional[Dict] = None) -> Dict[str, object]:
    """
    Convert detector findings into module-level RiskResults and overall risk.
    """
    # Group findings by category
    buckets: Dict[ModuleCategory, List[Finding]] = {cat: [] for cat in MODULE_WEIGHTS.keys()}
    for f in findings:
        cat = _classify_finding_category(f)
        buckets.setdefault(cat, []).append(f)

    # Build module results
    module_results: List[RiskResult] = []
    override_red = False
    reasons: List[str] = []

    for cat, flist in buckets.items():
        score, rec = _score_category(flist, cat)
        level = level_from_score(score)
        # CVSS override check
        for f in flist:
            if f.cvss and f.cvss > 7.0:
                override_red = True
                reasons.append("CVSS>7 detected in findings; overall RED override.")
                break
        # Derive a simple confidence score based on evidence presence and cvss hints
        evidence_paths = sum(1 for f in flist if f.evidence_path)
        evidence_snippets = sum(1 for f in flist if f.evidence_snippet)
        high_cvss = any((f.cvss or 0) >= 7 for f in flist)
        derived_confidence = max(30, min(98, 50 + evidence_paths * 8 + evidence_snippets * 6 + (6 if high_cvss else 0)))

        module_results.append(RiskResult(
            key=cat.value,
            score=score,
            level=level,
            findings=flist,
            evidence={},
            recommendation=rec,
            weight=MODULE_WEIGHTS.get(cat, 1.0),
            category=cat,
            version="1.0.0",
            rule_id=f"policy.{cat.value}.default",
            policy_reference=f"policies/{cat.value}.md",
            remediation_steps=[rec] if rec else [],
            confidence_score=int(derived_confidence),
        ))

    if override_red:
        return {
            "module_results": module_results,
            "overall_score": 100,
            "overall_level": RiskLevel.RED,
            "reasons": reasons or ["Override: high severity vulnerability"]
        }

    # Weighted aggregation
    total = 0.0
    wsum = 0.0
    for mr in module_results:
        total += mr.score * mr.weight
        wsum += mr.weight
    overall = int(round(total / wsum)) if wsum > 0 else 0
    return {
        "module_results": module_results,
        "overall_score": overall,
        "overall_level": level_from_score(overall),
        "reasons": reasons or ["Weighted aggregation across module categories"]
    }
