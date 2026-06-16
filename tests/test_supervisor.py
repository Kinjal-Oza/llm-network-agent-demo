"""Tests for the Supervisor agent."""
import pytest
from agents.state import NetworkAlert, new_state
from agents.supervisor import classify_alert, supervisor_step


def make_alert(**kwargs) -> NetworkAlert:
    defaults = dict(
        alert_id="TEST-001",
        service="test-service",
        metric="p99_latency_ms",
        current_value=500.0,
        threshold=200.0,
        classification="unknown",
        severity="warning",
    )
    defaults.update(kwargs)
    return NetworkAlert(**defaults)


class TestClassifyAlert:
    def test_metric_lookup_bgp(self):
        alert = make_alert(metric="bgp_route_withdrawals")
        assert classify_alert(alert) == "bgp"

    def test_metric_lookup_latency(self):
        alert = make_alert(metric="p99_latency_ms")
        assert classify_alert(alert) == "latency"

    def test_metric_lookup_packet_loss(self):
        alert = make_alert(metric="packet_loss_pct")
        assert classify_alert(alert) == "bgp"

    def test_metric_lookup_dns(self):
        alert = make_alert(metric="dns_resolution_failures")
        assert classify_alert(alert) == "dns"

    def test_metric_lookup_interface(self):
        alert = make_alert(metric="interface_flap_count")
        assert classify_alert(alert) == "interface"

    def test_explicit_classification_takes_precedence(self):
        alert = make_alert(metric="p99_latency_ms", classification="bgp")
        assert classify_alert(alert) == "bgp"

    def test_unknown_metric_returns_unknown(self):
        alert = make_alert(metric="some_custom_metric")
        assert classify_alert(alert) == "unknown"


class TestSupervisorStep:
    def test_populates_alert_class(self):
        alert = make_alert(metric="bgp_session_state")
        state = new_state("INC-001", alert)
        result = supervisor_step(state)
        assert result["alert_class"] == "bgp"

    def test_populates_routed_to(self):
        alert = make_alert(metric="p99_latency_ms")
        state = new_state("INC-002", alert)
        result = supervisor_step(state)
        assert "investigator" in result["routed_to"]
        assert "reasoning" in result["routed_to"]
        assert "action" in result["routed_to"]

    def test_records_step(self):
        alert = make_alert()
        state = new_state("INC-003", alert)
        result = supervisor_step(state)
        assert len(result["steps"]) == 1
        assert result["steps"][0].agent == "supervisor"
        assert result["steps"][0].completed_at is not None

    def test_no_error_on_valid_alert(self):
        alert = make_alert()
        state = new_state("INC-004", alert)
        result = supervisor_step(state)
        assert result.get("error") is None
