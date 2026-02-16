from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Optional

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
class ModuleResult:
    key: str
    score: int  # 0-100
    level: str  # GREEN / YELLOW / RED
    findings: List[Finding]
    evidence: Dict[str, Any]

class RiskModule(ABC):
    key: str
    name: str
    category: ModuleCategory
    weight: float = 1.0
    version: str = "1.0.0"

    @abstractmethod
    def run(self, ctx: Dict[str, Any]) -> ModuleResult:
        """
        Execute the risk module using the provided context.
        ctx contains repository path, metadata, and policy config.
        Returns ModuleResult.
        """
        raise NotImplementedError

# Registry
MODULE_REGISTRY: Dict[str, RiskModule] = {}

def register_module(module: RiskModule):
    MODULE_REGISTRY[module.key] = module

def list_modules(enabled_only: bool = True, policies: Optional[Dict[str, Any]] = None) -> List[RiskModule]:
    modules = list(MODULE_REGISTRY.values())
    if policies and enabled_only:
        enabled_keys = {m['key'] for m in policies.get('modules', []) if m.get('enabled', True)}
        modules = [m for m in modules if m.key in enabled_keys]
    return modules
