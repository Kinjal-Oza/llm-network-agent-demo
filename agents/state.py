"""Network investigation state shared across all agents.

Every agent reads from and writes to a single typed state object.
This gives a complete audit trail: every finding, hypothesis, and
recommendation is recorded with its source agent and timestamp.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal, Optional, TypedDict


# ── Domain types ──────────────────────────────────────────────────────────────

AlertClass = Literal["bgp", "latency", "dns", "interface", "policy", "unknown"]
Severity = Literal["info", "warning", "critical", "page"]
RiskLevel = Literal["low", "medium", "high", "critical"]


@dataclass
class NetworkAlert:
    """The incoming alert that triggers an investigation."""
    alert_id: str
    service: str
    metric: str
    current_value: float
    threshold: float
    classification: AlertClass
    severity: Severity = "warning"
    source_ip: Optional[str] = None
    affected_prefixes: list[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class NetworkFinding:
    """A structured observation returned by the Investigator agent."""
    finding_id: str
    source: str          # e.g. "prometheus", "bgp_session", "service_mesh"
    severity: Severity
    description: str
    raw_value: Optional[float] = None
    metric_name: Optional[str] = None
    affected_resource: Optional[str] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class CausalClaim:
    """A single causal assertion within a hypothesis."""
    claim: str
    evidence: str        # Specific finding text that supports this claim
    confidence: float    # 0.0–1.0


@dataclass
class NetworkHypothesis:
    """Causal hypothesis produced by the Reasoning agent."""
    summary: str
    causal_claims: list[CausalClaim]
    confidence: float           # 0.0–1.0, composite
    risk_level: RiskLevel
    resolution_summary: str


@dataclass
class ActionRecommendation:
    """Remediation recommendation produced by the Action agent."""
    action_type: str            # e.g. "rollback", "bgp_session_reset", "escalate"
    target: str                 # Service name or peer IP
    parameters: dict            # Action-specific key/value pairs
    risk_level: RiskLevel
    requires_approval: bool     # True by default for high/critical risk
    rationale: str
    executed: bool = False      # Set True only after human approval + execution


@dataclass
class AgentStep:
    """Records which agent ran and when."""
    agent: str
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


# ── Shared state ──────────────────────────────────────────────────────────────

class NetworkInvestigationState(TypedDict, total=False):
    """Full investigation state, passed through the agent pipeline."""
    incident_id: str
    alert: NetworkAlert

    # Supervisor outputs
    routed_to: list[str]
    alert_class: AlertClass

    # Investigator outputs
    findings: list[NetworkFinding]

    # Reasoning outputs
    hypothesis: Optional[NetworkHypothesis]

    # Action outputs
    recommendation: Optional[ActionRecommendation]
    action_approved: bool      # External flag — set True to permit execution

    # Audit trail
    steps: list[AgentStep]
    error: Optional[str]


def new_state(incident_id: str, alert: NetworkAlert) -> NetworkInvestigationState:
    """Create a fresh investigation state."""
    return NetworkInvestigationState(
        incident_id=incident_id,
        alert=alert,
        routed_to=[],
        findings=[],
        hypothesis=None,
        recommendation=None,
        action_approved=False,
        steps=[],
        error=None,
    )
