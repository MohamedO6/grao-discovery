from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AssetRole(str, Enum):
    PRODUCTION = "production"
    AUXILIARY = "auxiliary"


class AssetStatus(str, Enum):
    HEALTHY = "healthy"
    FAULTED = "faulted"
    MAINTENANCE = "maintenance"


class DocType(str, Enum):
    MANUAL = "manual"
    SOP = "sop"
    MAINTENANCE = "maintenance"
    ECN = "ecn"  # Engineering Change Notice


class ConstraintType(str, Enum):
    MIN_CONTINUOUS_RUN = "min_continuous_run"
    PRECEDENCE = "precedence"
    MAINTENANCE_WINDOW = "maintenance_window"
    CO_REQUIREMENT = "co_requirement"
    MAX_POWER_BUDGET = "max_power_budget"
    REQUIRED_RUNTIME = "required_runtime"
    MUTUAL_EXCLUSION = "mutual_exclusion"
    UNSUPPORTED = "unsupported"


class Criticality(str, Enum):
    SAFETY = "safety"
    OPERATIONAL = "operational"
    SOFT = "soft"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    QUARANTINED = "quarantined"


class ScepticVerdict(str, Enum):
    PASS = "pass"
    CHALLENGE = "challenge"
    REJECT = "reject"


class SolverStatus(str, Enum):
    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    MODEL_INVALID = "MODEL_INVALID"
    UNKNOWN = "UNKNOWN"


class Asset(BaseModel):
    id: str
    name: str
    model_code: str
    power_kw: float
    role: AssetRole
    status: AssetStatus = AssetStatus.HEALTHY
    required_slots: int = 0
    fault_slots: list[int] = Field(default_factory=list)
    description: str = ""


class DocumentPage(BaseModel):
    page_number: int
    text: str


class Document(BaseModel):
    id: str
    filename: str
    title: str
    doc_type: DocType
    version: str = "1.0"
    effective_date: str = "2026-01-01"
    supersedes_doc_id: Optional[str] = None
    sha256: str
    pages: list[DocumentPage] = Field(default_factory=list)
    uploaded_at: str = Field(default_factory=utc_now_iso)


class CandidateRule(BaseModel):
    """Raw structured extraction produced by the Reader LLM agent."""
    title: str
    asset_id: str
    constraint_type: ConstraintType
    params: dict[str, Any] = Field(default_factory=dict)
    unit_raw: str = ""
    unit_normalized: str = ""
    source_doc_id: str
    page_number: int
    exact_quote: str
    applies_to_model: Optional[str] = None
    criticality: Criticality = Criticality.OPERATIONAL
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    reader_reasoning: str = ""


class ScepticAssessment(BaseModel):
    """Adversarial check produced by the Sceptic agent + deterministic quote audit."""
    verdict: ScepticVerdict
    quote_verified_in_source: bool = False
    model_match: bool = True
    version_superseded: bool = False
    contradiction_found: bool = False
    counter_evidence_doc_id: Optional[str] = None
    counter_evidence_quote: Optional[str] = None
    sceptic_notes: str = ""


class Constraint(BaseModel):
    """Typed, versioned, evidence-linked constraint in the registry."""
    id: str
    title: str
    asset_id: str
    constraint_type: ConstraintType
    params: dict[str, Any] = Field(default_factory=dict)
    unit_raw: str = ""
    unit_normalized: str = ""
    source_doc_id: str
    source_doc_title: str = ""
    page_number: int
    exact_quote: str
    applies_to_model: Optional[str] = None
    criticality: Criticality = Criticality.OPERATIONAL
    confidence: float = 0.85
    reader_reasoning: str = ""
    sceptic: ScepticAssessment
    approval_status: ApprovalStatus = ApprovalStatus.PENDING
    steward_notes: str = ""
    version: int = 1
    origin: str = "discovered"  # baseline | discovered | manual
    created_at: str = Field(default_factory=utc_now_iso)
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[str] = None
    review_note: str = ""


class Snapshot(BaseModel):
    snapshot_hash: str
    created_at: str = Field(default_factory=utc_now_iso)
    horizon_start_hour: int = 8
    horizon_slots: int = 10
    power_budget_kw: float = 110.0
    solar_enabled: bool = False
    solar_profile_kw: list[float] = Field(default_factory=lambda: [0.0] * 10)
    tariff_per_kwh: list[float] = Field(
        default_factory=lambda: [1.2, 1.2, 1.5, 1.8, 2.4, 2.4, 2.0, 1.6, 1.4, 1.2]
    )
    assets: list[Asset]
    approved_constraint_ids: list[str]
    trigger_event: str = "initial_run"
    approved_constraints: list[Constraint] = Field(default_factory=list)


class ObjectiveBreakdown(BaseModel):
    energy_cost_egp: float = 0.0
    peak_demand_kw: float = 0.0
    total_energy_kwh: float = 0.0
    switching_count: int = 0
    total_objective_score: float = 0.0


class Plan(BaseModel):
    plan_hash: str
    snapshot_hash: str
    solver_status: SolverStatus
    solve_time_ms: float
    schedule: dict[str, list[int]] = Field(default_factory=dict)
    power_profile_kw: list[float] = Field(default_factory=list)
    available_power_kw: list[float] = Field(default_factory=list)
    objective: ObjectiveBreakdown = Field(default_factory=ObjectiveBreakdown)


class Violation(BaseModel):
    constraint_id: str
    constraint_title: str
    constraint_type: ConstraintType
    severity: Criticality
    slot: Optional[int] = None
    message: str
    asset_ids: list[str] = Field(default_factory=list)


class VerificationReport(BaseModel):
    passed: bool
    checks_run: int
    violations: list[Violation] = Field(default_factory=list)
    unverified_constraints: list[str] = Field(default_factory=list)
    verified_at: str = Field(default_factory=utc_now_iso)


class SoftRepairProposal(BaseModel):
    id: str
    title: str
    description: str
    action_type: str  # relax_target | increase_power_cap | enable_solar | shift_horizon
    params: dict[str, Any] = Field(default_factory=dict)
    preserves_safety_limits: bool = True


class DiagnosisReport(BaseModel):
    infeasible: bool
    summary: str
    conflicting_constraint_ids: list[str] = Field(default_factory=list)
    conflicting_titles: list[str] = Field(default_factory=list)
    proposals: list[SoftRepairProposal] = Field(default_factory=list)


class DecisionCertificate(BaseModel):
    certificate_id: str
    run_id: str
    issued_at: str = Field(default_factory=utc_now_iso)
    snapshot_hash: str
    plan_hash: str
    solver_status: SolverStatus
    admitted_constraints: list[dict[str, Any]] = Field(default_factory=list)
    rejected_or_quarantined: list[dict[str, Any]] = Field(default_factory=list)
    verification_report: VerificationReport
    diagnosis: Optional[DiagnosisReport] = None
    uncertainty_flags: list[str] = Field(default_factory=list)
    engineer_approval_status: str = "AWAITING_APPROVAL"
    attestation_note: str = (
        "This certificate attests strictly to deterministic checks performed against "
        "approved constraints and snapshot state. It is not a physical safety certification."
    )


class RunLog(BaseModel):
    run_id: str
    label: str
    mode: str  # baseline | discovered | chaos_replan
    created_at: str = Field(default_factory=utc_now_iso)
    snapshot: Snapshot
    plan: Plan
    verification_against_approved: VerificationReport
    verification_against_oracle: Optional[VerificationReport] = None
    diagnosis: Optional[DiagnosisReport] = None
    certificate: Optional[DecisionCertificate] = None


class AgentTraceEvent(BaseModel):
    id: str
    timestamp: str = Field(default_factory=utc_now_iso)
    stage: str  # ingest | reader | sceptic | steward | compiler | solver | verifier | replanner
    agent_name: str
    status: str  # info | warning | passed | rejected | quarantined
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ReviewActionRequest(BaseModel):
    action: str  # approve | reject | quarantine
    reviewer: str = "Lead Plant Engineer"
    note: str = ""


class ChaosEventRequest(BaseModel):
    event_type: str  # machine_fault | power_drop | rush_order | toggle_solar | reset
    asset_id: Optional[str] = None
    fault_slots: list[int] = Field(default_factory=list)
    new_power_budget_kw: Optional[float] = None
    extra_required_slots: Optional[int] = None
    solar_enabled: Optional[bool] = None
    soft_repair_id: Optional[str] = None
