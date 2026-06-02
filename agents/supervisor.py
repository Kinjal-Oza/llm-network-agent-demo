"""Supervisor agent.

Classifies incoming network alerts and routes to the appropriate
investigation path. Routing is deterministic code — not an LLM call.
Small finite classification mappings are easier to test and debug as code.
"""
from __future__ import annotations

from datetime import datetime, timezone

from agents.state import AgentStep, AlertClass, NetworkAlert, NetworkInvestigationState


# Metric name → alert class mapping
_METRIC_CLASS_MAP: dict[str, AlertClass] = {
    "bgp_session_state":       "bgp",
    "bgp_prefix_count":        "bgp",
    "bgp_route_withdrawals":   "bgp",
    "packet_loss_pct":         "bgp",
    "p99_latency_ms":          "latency",
    "p95_latency_ms":          "latency",
    "error_rate_pct":          "latency",
    "request_timeout_rate":    "latency",
    "dns_resolution_failures": "dns",
    "dns_query_latency_ms":    "dns",
    "interface_error_rate":    "interface",
    "interface_flap_count":    "interface",
    "rx_errors_per_sec":       "interface",
    "policy_violation_count":  "policy",
}

# Alert class → specialist agents to invoke
_ROUTING_TABLE: dict[AlertClass, list[str]] = {
    "bgp":       ["investigator", "reasoning", "action"],
    "latency":   ["investigator", "reasoning", "action"],
    "dns":       ["investigator", "reasoning", "action"],
    "interface": ["investigator", "reasoning", "action"],
    "policy":    ["investigator", "reasoning", "action"],
    "unknown":   ["investigator", "reasoning", "action"],
}


def classify_alert(alert: NetworkAlert) -> AlertClass:
    """Determine alert class from metric name and existing classification."""
    # Trust explicit classification if not 'unknown'
    if alert.classification != "unknown":
        return alert.classification
    # Fall back to metric name lookup
    return _METRIC_CLASS_MAP.get(alert.metric, "unknown")


def supervisor_step(state: NetworkInvestigationState) -> NetworkInvestigationState:
    """Classify alert and populate routing decisions."""
    step = AgentStep(agent="supervisor")
    alert = state["alert"]

    try:
        alert_class = classify_alert(alert)
        routing = _ROUTING_TABLE.get(alert_class, _ROUTING_TABLE["unknown"])

        state["alert_class"] = alert_class
        state["routed_to"] = routing

        step.completed_at = datetime.now(timezone.utc)
    except Exception as exc:
        state["error"] = f"supervisor error: {exc}"
        step.error = str(exc)
        step.completed_at = datetime.now(timezone.utc)

    state.setdefault("steps", []).append(step)
    return state
