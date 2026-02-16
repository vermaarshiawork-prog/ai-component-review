from __future__ import annotations
from typing import List, Optional, Dict

from app.services.repository_scanner import RepositoryContext
from app.risk_engine.base import Finding, RiskLevel
from .base import Detector, register_detector


class AIProvidersDetector(Detector):
    key = "ai_providers"
    name = "AI Providers Detector"

    def run(self, ctx: RepositoryContext, policies: Optional[Dict] = None) -> List[Finding]:
        findings: List[Finding] = []
        for provider in ctx.ai_providers_detected:
            desc = (
                f"Detected AI provider integration: {provider}. "
                f"Validate approved vendor and model usage, data residency, and terms."
            )
            # evidence: first evidence for this provider
            ev_key = f"ai.{provider}"
            ev_list = ctx.evidence_map.get(ev_key, [])
            ev = ev_list[0] if ev_list else None
            findings.append(Finding(
                title=f"AI provider detected: {provider}",
                description=desc,
                evidence_path=(ev.path if ev else None),
                evidence_snippet=(ev.match if ev else None)
            ))
        return findings


register_detector(AIProvidersDetector())
