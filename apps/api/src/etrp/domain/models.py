from dataclasses import dataclass, field
from enum import StrEnum


class PriorityMode(StrEnum):
    DEFAULT = "default"
    DEAL_FIRST = "deal_first"
    RISK_FIRST = "risk_first"
    BANDWIDTH_FIRST = "bandwidth_first"
    BALANCED = "balanced"


@dataclass(frozen=True)
class Repository:
    id: str
    name: str
    source: str
    default_branch: str


@dataclass(frozen=True)
class Scan:
    id: str
    repository_id: str
    status: str = "pending"


@dataclass(frozen=True)
class Finding:
    id: str
    repository_id: str
    title: str
    severity: int
    control_ids: list[str] = field(default_factory=list)
    estimated_effort: int = 0
    business_impact: int = 0


@dataclass(frozen=True)
class PriorityProfile:
    mode: PriorityMode


@dataclass(frozen=True)
class RemediationPlan:
    id: str
    finding_id: str
    summary: str


@dataclass(frozen=True)
class PatchProposal:
    id: str
    remediation_plan_id: str
    summary: str


@dataclass(frozen=True)
class ValidationRun:
    id: str
    patch_proposal_id: str
    status: str = "queued"


@dataclass(frozen=True)
class ReadinessSnapshot:
    repository_id: str
    hero_score: int
    security_posture: int
    control_coverage: int
    backlog_health: int
    evidence_readiness: int
