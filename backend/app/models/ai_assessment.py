from __future__ import annotations
from enum import Enum
from typing import List, Optional, Dict
from pydantic import BaseModel, Field


class PrimaryUseCase(str, Enum):
    CODEGEN = "codegen"
    RAG = "rag"
    EMBEDDINGS = "embeddings"
    ORCHESTRATION = "orchestration"


class SupportedProvider(str, Enum):
    OPENAI = "OpenAI"
    ANTHROPIC = "Anthropic"
    BEDROCK = "Bedrock"
    AZURE_OPENAI = "Azure OpenAI"
    LOCAL = "Local"


class DataFlowType(str, Enum):
    LOCAL = "local"
    TRANSIT = "transit"
    STORED = "stored"


class TelemetryStructure(BaseModel):
    collected_fields: List[str] = Field(default_factory=list)
    opt_in_method: Optional[str] = None
    opt_out_method: Optional[str] = None
    retention_days: Optional[int] = None
    destinations: List[str] = Field(default_factory=list)


class DependencyLicense(BaseModel):
    package: str
    version: Optional[str] = None
    license: Optional[str] = None


class AIComponentAssessment(BaseModel):
    """Structured assessment for AI components capturing governance parameters."""

    component_name: str
    version: str
    license: Optional[str] = None

    primary_use_cases: List[PrimaryUseCase] = Field(default_factory=list)
    supported_providers: List[SupportedProvider] = Field(default_factory=list)
    data_flow_type: DataFlowType
    telemetry_structure: TelemetryStructure
    account_requirement: bool
    admin_controls: List[str] = Field(default_factory=list)

    dependencies_and_licenses: List[DependencyLicense] = Field(default_factory=list)
    security_claims: List[str] = Field(default_factory=list)  # TLS, encryption, SOC2
    retention_policy: Optional[str] = None
    risk_flags: List[str] = Field(default_factory=list)  # code leakage, no audit trail, telemetry risks
    evidence_location: Dict[str, str] = Field(default_factory=dict)  # key -> repo path or URL

    def to_json(self) -> Dict[str, object]:
        return self.model_dump()

    @classmethod
    def from_json(cls, data: Dict[str, object]) -> "AIComponentAssessment":
        return cls.model_validate(data)
