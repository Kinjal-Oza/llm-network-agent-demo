"""Tests for the Investigator agent."""
import pytest
from agents.state import NetworkAlert, new_state
from agents.supervisor import supervisor_step
from agents.investigator import investigator_step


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


class TestInvestigatorBGP:
    def setup_method(self):
        alert = make_bgp_alert()
        state = new_state("INC-BGP-001", alert)
        state = supervisor_step(state)
        self.state = investigator_step(state)

    def test_produces_findings(self):
        assert len(self.state["findings"]) > 0

    def test_bgp_session_finding_present(self):
        sources = [f.source for f in self.state["findings"]]
        assert "bgp_session" in sources

    def test_bgp_event_log_finding_present(self):
        sources = [f.source for f in self.state["findings"]]
        assert "bgp_event_log" in sources

    def test_critical_findings_for_session_down(self):
        critical = [f for f in self.state["findings"] if f.severity == "critical"]
        assert len(critical) > 0

    def test_records_step(self):
        agents = [s.agent for s in self.state["steps"]]
        assert "investigator" in agents

    def test_no_error(self):
        assert self.state.get("error") is None


class TestInvestigatorLatency:
    def setup_method(self):
        alert = make_latency_alert()
        state = new_state("INC-LAT-001", alert)
        state = supervisor_step(state)
        self.state = investigator_step(state)

    def test_produces_findings(self):
        assert len(self.state["findings"]) > 0

    def test_prometheus_finding_present(self):
        sources = [f.source for f in self.state["findings"]]
        assert "prometheus" in sources

    def test_connection_pool_finding_present(self):
        pool_findings = [
            f for f in self.state["findings"]
            if f.metric_name == "connection_pool_utilization_pct"
        ]
        assert len(pool_findings) > 0

    def test_service_mesh_finding_present(self):
        sources = [f.source for f in self.state["findings"]]
        assert "service_mesh" in sources

    def test_deploy_log_finding_present(self):
        sources = [f.source for f in self.state["findings"]]
        assert "deploy_log" in sources

    def test_no_error(self):
        assert self.state.get("error") is None
