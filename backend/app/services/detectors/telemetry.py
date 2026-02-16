from __future__ import annotations
from typing import List, Optional, Dict

from app.services.repository_scanner import RepositoryContext
from app.risk_engine.base import Finding, RiskLevel
from .base import Detector, register_detector


class TelemetryDetector(Detector):
    key = "telemetry"
    name = "Telemetry & Observability Detector"

    def run(self, ctx: RepositoryContext, policies: Optional[Dict] = None) -> List[Finding]:
        findings: List[Finding] = []
        # Telemetry tools
        for tool in ctx.telemetry_tools:
            ev_key = f"telemetry.{tool}"
            ev_list = ctx.evidence_map.get(ev_key, [])
            ev = ev_list[0] if ev_list else None
            findings.append(Finding(
                title=f"Telemetry tool detected: {tool}",
                description=(
                    "Telemetry collection present. Review for PII leakage, third-party destinations, "
                    "encryption, and retention configuration."
                ),
                evidence_path=(ev.path if ev else None),
                evidence_snippet=(ev.match if ev else None)
            ))
        # Observability tools
        for tool in ctx.observability_tools:
            ev_key = f"observability.{tool}"
            ev_list = ctx.evidence_map.get(ev_key, [])
            ev = ev_list[0] if ev else None
            findings.append(Finding(
                title=f"Observability tool detected: {tool}",
                description=(
                    "Observability/monitoring present. Validate log content for sensitive data, "
                    "storage region compliance, and access controls."
                ),
                evidence_path=(ev.path if ev else None),
                evidence_snippet=(ev.match if ev else None)
            ))
        return findings


register_detector(TelemetryDetector())
