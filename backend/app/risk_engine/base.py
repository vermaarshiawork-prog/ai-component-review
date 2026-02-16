from __future__ import annotations
"""
Risk module plugin system base.

Contract:
- Implementors subclass RiskModule and provide:
  - key: unique string id
  - name: human-readable name
  - category: one of ModuleCategory
  - weight: float (default 1.0)
  - version: semantic version string
  - run(ctx) -> RiskResult

Inputs (ctx):
- repo_path: local filesystem path to cloned repository (read-only)
- repo_metadata: dict with basic metadata (branch, commit, language)
- policies: dict of policy toggles/thresholds
- settings: runtime settings (timeouts, limits)

Outputs (RiskResult):
- score: int in [0, 100]
- level: GREEN | YELLOW | RED
- findings: list[Finding]
- evidence: dict[str, any]
- recommendation: str (concise remediation guidance)

Error modes:
- Modules should catch internal parsing errors and return findings with context
  instead of raising, unless a fatal condition makes the module inapplicable.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional


class RiskLevel(str, Enum):
    GREEN = "GREEN"
    YELLOW = "YELLOW"
    RED = "RED"


class ModuleCategory(str, Enum):
    INTEGRATION_ARCH = "integration_architecture"
    OPEN_SOURCE = "open_source"
    AI_GOVERNANCE = "ai_governance"
    PRIVACY_DATA = "privacy_data"
    SECURITY = "security"


@dataclass
class Finding:
    title: str
    description: str
    evidence_path: Optional[str] = None
    evidence_snippet: Optional[str] = None
    cvss: Optional[float] = None


@dataclass
class RiskResult:
    key: str
    score: int  # 0-100
    level: RiskLevel
    findings: List[Finding]
    evidence: Dict[str, Any]
    recommendation: str
    weight: float = 1.0
    category: ModuleCategory = ModuleCategory.SECURITY
    version: str = "1.0.0"
    # Governance metadata
    rule_id: Optional[str] = None
    policy_reference: Optional[str] = None  # URL or policy key reference
    remediation_steps: List[str] = field(default_factory=list)
    confidence_score: Optional[int] = None  # 0-100


class RiskModule(ABC):
    key: str
    name: str
    category: ModuleCategory
    weight: float = 1.0
    version: str = "1.0.0"

    @abstractmethod
    def run(self, ctx: Dict[str, Any]) -> RiskResult:
        """
        Execute the risk module using repository analysis context.
        Must return a RiskResult with scoring, findings, evidence, and recommendation.
        """
        raise NotImplementedError


# Registry for plugin discovery and execution order
_MODULE_REGISTRY: Dict[str, RiskModule] = {}


def register_module(module: RiskModule) -> None:
    _MODULE_REGISTRY[module.key] = module


def list_modules(enabled_only: bool = True, policies: Optional[Dict[str, Any]] = None) -> List[RiskModule]:
    modules = list(_MODULE_REGISTRY.values())
    if policies and enabled_only:
        enabled_keys = {m["key"] for m in policies.get("modules", []) if m.get("enabled", True)}
        modules = [m for m in modules if m.key in enabled_keys]
    return modules


def get_module(key: str) -> Optional[RiskModule]:
    return _MODULE_REGISTRY.get(key)
