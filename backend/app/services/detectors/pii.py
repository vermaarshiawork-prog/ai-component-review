from __future__ import annotations
from typing import List, Optional, Dict

from app.services.repository_scanner import RepositoryContext
from app.risk_engine.base import Finding
from .base import Detector, register_detector


class PIIDetector(Detector):
    key = "pii_patterns"
    name = "PII Patterns Detector"

    def run(self, ctx: RepositoryContext, policies: Optional[Dict] = None) -> List[Finding]:
        findings: List[Finding] = []
        for label in ("pii.email", "pii.ssn", "pii.credit_card"):
            ev_list = ctx.evidence_map.get(label, [])
            if ev_list:
                findings.append(Finding(
                    title=f"Possible {label.split('.')[-1]} pattern detected",
                    description=(
                        "Potentially sensitive personal data patterns found in code. Validate if test data, "
                        "remove from logs, and ensure compliance with privacy policies."
                    ),
                    evidence_path=ev_list[0].path,
                    evidence_snippet=ev_list[0].match
                ))
        return findings


register_detector(PIIDetector())
