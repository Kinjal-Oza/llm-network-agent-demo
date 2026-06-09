"""Investigator agent.

Queries the observability stack and returns structured findings.
Does not interpret — only collects. Interpretation is the Reasoning
agent's job.

Tool calls use typed schemas. The most common agent failure is a
hallucinated tool call — a function name with a typo or a parameter
that doesn't exist. Typed functions eliminate most of this.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from agents.state import (
    AgentStep, AlertClass, NetworkFinding, NetworkInvestigationState
)
from tools.bgp_mock import get_bgp_session_state, get_bgp_summary, get_route_change_log
from tools.prometheus_mock import (
    query_error_rate, query_metric, query_recent_deploys, query_saturation
)
from tools.service_mesh_mock import get_service_health, get_upstream_dependencies


def _fid() -> str:
    return f"f-{uuid.uuid4().hex[:8]}"


def _investigate_bgp(state: NetworkInvestigationState) -> list[NetworkFinding]:
    """BGP-specific investigation path."""
    alert = state["alert"]
    findings: list[NetworkFinding] = []

    # BGP session state
    if alert.source_ip:
        session = get_bgp_session_state(peer_ip=alert.source_ip)
        sev = "critical" if session["state"] != "Established" else "info"
        findings.append(NetworkFinding(
            finding_id=_fid(), source="bgp_session",
            severity=sev,
            description=f"BGP session with peer {session['peer_ip']} is {session['state']} "
                        f"(last established {session['last_established_seconds_ago']}s ago, "
                        f"last error: {session['last_error']})",
            affected_resource=session["peer_ip"],
        ))

    # BGP summary — how many peers are affected
    summary = get_bgp_summary()
    if summary["active"] > 0 or summary["idle"] > 0:
        findings.append(NetworkFinding(
            finding_id=_fid(), source="bgp_summary",
            severity="warning",
            description=f"BGP summary: {summary['established']}/{summary['total_peers']} "
                        f"peers Established, {summary['active']} Active (session down)",
        ))

    # Recent route changes
    changes = get_route_change_log(lookback_minutes=30)
    for event in changes["events"]:
        findings.append(NetworkFinding(
            finding_id=_fid(), source="bgp_event_log",
            severity="critical" if event["event_type"] == "session_down" else "warning",
            description=f"{event['event_type'].replace('_', ' ').title()}: {event['detail']} "
                        f"at {event['timestamp']} ({event.get('prefixes_affected', 0)} prefixes affected)",
        ))

    # Packet loss correlation
    pkt_loss = query_metric(service=alert.service, metric="packet_loss_pct", window_minutes=15)
    if pkt_loss["anomaly_detected"]:
        findings.append(NetworkFinding(
            finding_id=_fid(), source="prometheus",
            severity="warning",
            description=f"Packet loss elevated: current {pkt_loss['current']:.1f}% "
                        f"(mean {pkt_loss['mean']:.1f}%, p99 {pkt_loss['p99']:.1f}%)",
            raw_value=pkt_loss["current"],
            metric_name="packet_loss_pct",
        ))

    return findings


def _investigate_latency(state: NetworkInvestigationState) -> list[NetworkFinding]:
    """Latency / service degradation investigation path."""
    alert = state["alert"]
    findings: list[NetworkFinding] = []

    # Primary metric
    latency = query_metric(service=alert.service, metric=alert.metric, window_minutes=15)
    findings.append(NetworkFinding(
        finding_id=_fid(), source="prometheus",
        severity="critical" if latency["current"] > 1000 else "warning",
        description=f"p99 latency at {latency['current']:.0f}ms "
                    f"(baseline mean {latency['mean']:.0f}ms, threshold {alert.threshold:.0f}ms)",
        raw_value=latency["current"],
        metric_name=alert.metric,
        affected_resource=alert.service,
    ))

    # Error rate
    errors = query_error_rate(service=alert.service)
    if errors["elevated"]:
        findings.append(NetworkFinding(
            finding_id=_fid(), source="prometheus",
            severity="warning",
            description=f"Error rate elevated at {errors['error_rate_pct']:.1f}% "
                        f"(baseline {errors['baseline_error_rate_pct']:.1f}%)",
            raw_value=errors["error_rate_pct"],
            metric_name="error_rate_pct",
        ))

    # Saturation
    sat = query_saturation(service=alert.service)
    if sat["connection_pool_utilization_pct"] > 85:
        findings.append(NetworkFinding(
            finding_id=_fid(), source="prometheus",
            severity="critical",
            description=f"Connection pool at {sat['connection_pool_utilization_pct']:.0f}% "
                        f"({sat['connection_pool_active']}/{sat['connection_pool_max']} connections active)",
            raw_value=sat["connection_pool_utilization_pct"],
            metric_name="connection_pool_utilization_pct",
        ))

    # Service mesh upstream health
    upstreams = get_upstream_dependencies(service=alert.service)
    for up in upstreams["upstreams"]:
        if up["connection_pool_pct"] > 80 or up["error_rate_pct"] > 2:
            findings.append(NetworkFinding(
                finding_id=_fid(), source="service_mesh",
                severity="warning",
                description=f"Upstream {up['name']}: connection pool {up['connection_pool_pct']:.0f}%, "
                            f"error rate {up['error_rate_pct']:.1f}%, "
                            f"p99 latency {up['p99_latency_ms']:.0f}ms",
                affected_resource=up["name"],
            ))

    # Recent deploys
    deploys = query_recent_deploys(service=alert.service)
    for deploy in deploys["deploys"]:
        findings.append(NetworkFinding(
            finding_id=_fid(), source="deploy_log",
            severity="info",
            description=f"Recent deploy: {deploy['version']} (from {deploy['previous_version']}) "
                        f"at {deploy['deployed_at']} — rollback available: {deploy['rollback_available']}",
            affected_resource=alert.service,
        ))

    return findings


def investigator_step(state: NetworkInvestigationState) -> NetworkInvestigationState:
    """Run the investigation for the alert's class."""
    step = AgentStep(agent="investigator")
    alert_class: AlertClass = state.get("alert_class", "unknown")

    try:
        if alert_class == "bgp":
            findings = _investigate_bgp(state)
        elif alert_class in ("latency", "unknown"):
            findings = _investigate_latency(state)
        else:
            # Generic path for dns, interface, policy
            findings = _investigate_latency(state)

        state["findings"] = findings
        step.completed_at = datetime.now(timezone.utc)

    except Exception as exc:
        state["error"] = f"investigator error: {exc}"
        step.error = str(exc)
        step.completed_at = datetime.now(timezone.utc)

    state.setdefault("steps", []).append(step)
    return state
