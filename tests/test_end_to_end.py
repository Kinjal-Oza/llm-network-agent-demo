"""End-to-end pipeline tests.

Validates the full four-agent pipeline produces coherent output
for each supported alert class.
"""
import pytest
from agents import run_pipeline
from agents.state import NetworkAlert


def make_alert(classification, metric, service="test-svc", src_ip=None) -> NetworkAlert:
    return NetworkAlert(
        alert_id=f"E2E-{classification.upper()}-001",
        service=service,
        metric=metric,
        current_value=999.0,
        threshold=100.0,
        classification=classification,
        severity="critical",
        source_ip=src_ip,
    )


class TestEndToEnd:
    def test_bgp_pipeline_completes(self):
        alert = make_alert("bgp", "bgp_route_withdrawals", service="core-router", src_ip="192.0.2.1")
        state = run_pipeline("E2E-BGP-001", alert)
        assert state["hypothesis"] is not None
        assert state["recommendation"] is not None
        assert len(state["steps"]) == 4
        assert state.get("error") is None

    def test_latency_pipeline_completes(self):
        alert = make_alert("latency", "p99_latency_ms", service="payments-service")
        state = run_pipeline("E2E-LAT-001", alert)
        assert state["hypothesis"] is not None
        assert state["recommendation"] is not None
        assert len(state["steps"]) == 4
        assert state.get("error") is None

    def test_all_four_agents_run(self):
        alert = make_alert("latency", "p99_latency_ms")
        state = run_pipeline("E2E-AGENTS-001", alert)
        agents = [s.agent for s in state["steps"]]
        assert agents == ["supervisor", "investigator", "reasoning", "action"]

    def test_audit_trail_timestamps(self):
        alert = make_alert("bgp", "bgp_session_state", src_ip="192.0.2.1")
        state = run_pipeline("E2E-TS-001", alert)
        for step in state["steps"]:
            assert step.started_at is not None
            assert step.completed_at is not None
            assert step.completed_at >= step.started_at

    def test_approval_gate_off_by_default(self):
        alert = make_alert("bgp", "bgp_route_withdrawals", src_ip="192.0.2.1")
        state = run_pipeline("E2E-GATE-001", alert)
        rec = state["recommendation"]
        if rec.requires_approval:
            assert rec.executed is False

    def test_approval_gate_permits_execution(self):
        alert = make_alert("latency", "p99_latency_ms")
        state = run_pipeline("E2E-GATE-002", alert, action_approved=True)
        assert state["recommendation"].executed is True

    def test_findings_non_empty(self):
        alert = make_alert("bgp", "bgp_route_withdrawals", src_ip="192.0.2.1")
        state = run_pipeline("E2E-FINDINGS-001", alert)
        assert len(state["findings"]) > 0

    def test_hypothesis_confidence_range(self):
        alert = make_alert("latency", "p99_latency_ms")
        state = run_pipeline("E2E-CONF-001", alert)
        hyp = state["hypothesis"]
        assert 0.0 <= hyp.confidence <= 1.0

    def test_unknown_alert_class_runs(self):
        alert = make_alert("unknown", "some_custom_metric")
        state = run_pipeline("E2E-UNK-001", alert)
        assert len(state["steps"]) == 4
        assert state.get("error") is None
