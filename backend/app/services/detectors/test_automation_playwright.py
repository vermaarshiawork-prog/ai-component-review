from __future__ import annotations
from typing import List, Optional, Dict

from app.services.repository_scanner import RepositoryContext
from app.risk_engine.base import Finding
from .base import Detector, register_detector


class PlaywrightDetector(Detector):
    key = "test_playwright"
    name = "Playwright Test Automation Detector"

    def run(self, ctx: RepositoryContext, policies: Optional[Dict] = None) -> List[Finding]:
        findings: List[Finding] = []
        if "playwright" in (ctx.test_frameworks or []):
            ev_list = ctx.evidence_map.get("test.playwright", [])
            ev = ev_list[0] if ev_list else None
            findings.append(Finding(
                title="Playwright usage detected",
                description=(
                    "Automated tests may interact with sensitive systems. Ensure no production data "
                    "is accessed and credentials are not exposed in scripts."
                ),
                evidence_path=(ev.path if ev else None),
                evidence_snippet=(ev.match if ev else None)
            ))
        return findings


register_detector(PlaywrightDetector())
