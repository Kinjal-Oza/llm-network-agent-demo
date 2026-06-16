"""Tests for the Reasoning agent (FakeLLM backend)."""
import pytest
from agents.state import NetworkAlert, new_state
from agents.supervisor import supervisor_step
from agents.investigator import investigator_step
from agents.reasoning import reasoning_step, _parse_hypothesis


def run_to_reasoning(alert: NetworkAlert, incident_id: str):
    state = new_state(incident_id, alert)
    state = supervisor_step(state)
    state = investigator_step(state)
    return reasoning_step(state)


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


class TestReasoningBGP:
    def setup_method(self):
        self.state = run_to_reasoning(make_bgp_alert(), "INC-BGP-R-001")

    def test_hypothesis_populated(self):
        assert self.state["hypothesis"] is not None

    def test_hypothesis_has_summary(self):
        assert len(self.state["hypothesis"].summary) > 10

    def test_hypothesis_has_causal_claims(self):
        assert len(self.state["hypothesis"].causal_claims) > 0

    def test_confidence_in_range(self):
        conf = self.state["hypothesis"].confidence
        assert 0.0 <= conf <= 1.0

    def test_risk_level_valid(self):
        rl = self.state["hypothesis"].risk_level
        assert rl in ("low", "medium", "high", "critical")

    def test_resolution_summary_populated(self):
        assert len(self.state["hypothesis"].resolution_summary) > 10

    def test_records_step(self):
        agents = [s.agent for s in self.state["steps"]]
        assert "reasoning" in agents

    def test_no_error(self):
        assert self.state.get("error") is None


class TestReasoningLatency:
    def setup_method(self):
        self.state = run_to_reasoning(make_latency_alert(), "INC-LAT-R-001")

    def test_hypothesis_populated(self):
        assert self.state["hypothesis"] is not None

    def test_no_error(self):
        assert self.state.get("error") is None


class TestParseHypothesis:
    def test_valid_json(self):
        raw = """{
  "summary": "Test summary",
  "causal_claims": [{"claim": "c1", "evidence": "e1", "confidence": 0.8}],
  "confidence": 0.8,
  "risk_level": "high",
  "resolution_summary": "Do something"
}"""
        hyp = _parse_hypothesis(raw, {})
        assert hyp.summary == "Test summary"
        assert hyp.confidence == 0.8
        assert len(hyp.causal_claims) == 1

    def test_malformed_json_returns_degraded_hypothesis(self):
        raw = "not json at all"
        hyp = _parse_hypothesis(raw, {})
        assert hyp.confidence < 0.5
        assert hyp.risk_level == "critical"

    def test_json_with_code_fences(self):
        raw = "```json\n{\"summary\": \"s\", \"causal_claims\": [], \"confidence\": 0.5, \"risk_level\": \"low\", \"resolution_summary\": \"r\"}\n```"
        hyp = _parse_hypothesis(raw, {})
        assert hyp.summary == "s"
