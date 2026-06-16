"""Tests for the Action agent."""
import pytest
from agents.state import NetworkAlert, new_state
from agents.supervisor import supervisor_step
from agents.investigator import investigator_step
from agents.reasoning import reasoning_step
from agents.action import action_step


def run_full_pipeline(alert: NetworkAlert, incident_id: str, approved: bool = False):
    state = new_state(incident_id, alert)
    state["action_approved"] = approved
    state = supervisor_step(state)
    state = investigator_step(state)
    state = reasoning_step(state)
    return action_step(state)


def make_bgp_alert() -> NetworkAlert:
    return NetworkAlert(
        alert_id="TEST-BGP-001",
        service="core-router",
        metric="bgp_route_withdrawals",
        current_value=284.0,
        threshold=10.0,
        classification="bgp",
        severity="critical",
        source_ip="192.0.2.1",
    )


def make_latency_alert() -> NetworkAlert:
    return NetworkAlert(
        alert_id="TEST-LAT-001",
        service="payments-service",
        metric="p99_latency_ms",
        current_value=820.0,
        threshold=300.0,
        classification="latency",
        severity="critical",
    )


class TestActionApprovalGate:
    def test_recommendation_populated(self):
        state = run_full_pipeline(make_bgp_alert(), "INC-ACT-001")
        assert state["recommendation"] is not None

    def test_not_executed_without_approval(self):
        state = run_full_pipeline(make_bgp_alert(), "INC-ACT-002", approved=False)
        assert state["recommendation"].executed is False

    def test_executed_with_approval(self):
        state = run_full_pipeline(make_bgp_alert(), "INC-ACT-003", approved=True)
        assert state["recommendation"].executed is True

    def test_requires_approval_for_critical(self):
        state = run_full_pipeline(make_bgp_alert(), "INC-ACT-004")
        rec = state["recommendation"]
        # Critical/high alerts must require approval
        if rec.risk_level in ("critical", "high"):
            assert rec.requires_approval is True

    def test_action_type_bgp_scenario(self):
        state = run_full_pipeline(make_bgp_alert(), "INC-ACT-005")
        rec = state["recommendation"]
        assert rec.action_type in ("bgp_session_reset", "escalate")

    def test_action_type_latency_scenario(self):
        state = run_full_pipeline(make_latency_alert(), "INC-ACT-006")
        rec = state["recommendation"]
        assert rec.action_type in ("rollback", "connection_pool_resize", "escalate")


class TestActionStep:
    def test_records_step(self):
        state = run_full_pipeline(make_bgp_alert(), "INC-ACT-007")
        agents = [s.agent for s in state["steps"]]
        assert "action" in agents

    def test_no_error(self):
        state = run_full_pipeline(make_bgp_alert(), "INC-ACT-008")
        assert state.get("error") is None

    def test_rationale_populated(self):
        state = run_full_pipeline(make_latency_alert(), "INC-ACT-009")
        assert len(state["recommendation"].rationale) > 10
