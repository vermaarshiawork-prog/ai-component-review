from __future__ import annotations
"""Detectors plugin framework.

Detectors analyze a RepositoryContext (from repository_scanner) and produce
structured findings without executing repository code.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional

from app.services.repository_scanner import RepositoryContext
from app.risk_engine.base import Finding, RiskLevel


class Detector(ABC):
    key: str
    name: str

    @abstractmethod
    def run(self, ctx: RepositoryContext, policies: Optional[Dict] = None) -> List[Finding]:
        """Analyze RepositoryContext and return findings."""
        raise NotImplementedError


# Simple registry
_DETECTORS: Dict[str, Detector] = {}


def register_detector(detector: Detector) -> None:
    _DETECTORS[detector.key] = detector


def list_detectors(enabled_only: bool = True, policies: Optional[Dict] = None) -> List[Detector]:
    detectors = list(_DETECTORS.values())
    if policies and enabled_only:
        enabled_keys = {d["key"] for d in policies.get("detectors", []) if d.get("enabled", True)}
        detectors = [d for d in detectors if d.key in enabled_keys]
    return detectors


def run_all_detectors(ctx: RepositoryContext, policies: Optional[Dict] = None) -> List[Finding]:
    return run_detectors(ctx, [d.key for d in list_detectors(True, policies)], policies)


def run_detectors(ctx: RepositoryContext, keys: List[str], policies: Optional[Dict] = None) -> List[Finding]:
    findings: List[Finding] = []
    selected = [d for d in list_detectors(True, policies) if d.key in set(keys)]
    for d in selected:
        try:
            f = d.run(ctx, policies)
            findings.extend(f)
        except Exception as e:
            findings.append(Finding(
                title=f"Detector {d.key} failed",
                description=str(e)
            ))
    return findings
