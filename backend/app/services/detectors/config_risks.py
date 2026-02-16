from __future__ import annotations
from typing import List, Optional, Dict

from app.services.repository_scanner import RepositoryContext
from app.risk_engine.base import Finding, RiskLevel
from .base import Detector, register_detector


class ConfigRisksDetector(Detector):
    key = "config_risks"
    name = "Configuration Risks Detector"

    def run(self, ctx: RepositoryContext, policies: Optional[Dict] = None) -> List[Finding]:
        findings: List[Finding] = []
        # Env vars
        ev_env = ctx.evidence_map.get("config.env_vars", [])
        if ev_env:
            findings.append(Finding(
                title="Environment variables usage",
                description=(
                    "Environment variables referenced in code. Validate secure handling and avoid logging."
                ),
                evidence_path=ev_env[0].path,
                evidence_snippet=ev_env[0].match
            ))
        # Secrets
        ev_sec = ctx.evidence_map.get("config.secrets", [])
        if ev_sec:
            findings.append(Finding(
                title="Secrets-like patterns detected",
                description=(
                    "Potential secrets detected in config/code. Rotate keys, remove from repo, and use secret managers."
                ),
                evidence_path=ev_sec[0].path,
                evidence_snippet=ev_sec[0].match
            ))
        return findings


register_detector(ConfigRisksDetector())
