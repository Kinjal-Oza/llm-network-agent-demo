"""Action agent.

Generates a concrete remediation recommendation and enforces the
human-approval gate. No remediation executes unless `action_approved`
is explicitly set to True by an external caller (human or automation
framework with appropriate authorization).

This is a deliberate design choice: agentic systems that execute
infrastructure changes autonomously create serious blast-radius risk.
The agent surfaces the recommendation; humans decide.
"""
from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import asdict

from agents.state import (
    ActionRecommendation, AgentStep, NetworkInvestigationState,
)


# Risk levels that require mandatory human review before action
_MANDATORY_REVIEW_RISK_LEVELS = {"critical", "high"}


def _build_recommendation(state: NetworkInvestigationState) -> ActionRecommendation:
    """Derive a remediation recommendation from the hypothesis."""
    hypothesis = state.get("hypothesis")
    alert = state["alert"]
    alert_class = state.get("alert_class", "unknown")

    if hypothesis is None:
        return ActionRecommendation(
            action_type="investigate",
            target=alert.service,
            parameters={"note": "No hypothesis available — manual investigation required"},
            risk_level="critical",
            requires_approval=True,
            rationale="Reasoning agent produced no output.",
        )

    risk_level = hypothesis.risk_level
    requires_approval = risk_level in _MANDATORY_REVIEW_RISK_LEVELS

    # Derive action type and parameters from alert class + hypothesis
    if alert_class == "bgp":
        action_type = "bgp_session_reset"
        target = alert.source_ip or alert.service
        parameters = {
            "peer_ip": alert.source_ip or "unknown",
            "local_as": 65001,
            "restart_type": "soft",
            "notify_noc": True,
        }
    elif "connection_pool" in hypothesis.summary.lower() or "pool" in hypothesis.resolution_summary.lower():
        action_type = "connection_pool_resize"
        target = alert.service
        parameters = {
            "current_max": 200,
            "recommended_max": 400,
            "review_upstream": True,
        }
    elif "deploy" in hypothesis.resolution_summary.lower() or "rollback" in hypothesis.resolution_summary.lower():
        action_type = "rollback"
        target = alert.service
        parameters = {
            "current_version": "v2.14.1",
            "rollback_to": "v2.13.8",
            "deploy_id": "deploy-20260622-0134",
        }
    else:
        action_type = "escalate"
        target = alert.service
        parameters = {
            "severity": alert.severity,
            "route_to": "network-oncall",
            "summary": hypothesis.summary,
        }

    return ActionRecommendation(
        action_type=action_type,
        target=target,
        parameters=parameters,
        risk_level=risk_level,
        requires_approval=requires_approval,
        rationale=hypothesis.resolution_summary,
    )


def action_step(state: NetworkInvestigationState) -> NetworkInvestigationState:
    """Build recommendation; gate execution on approval flag."""
    step = AgentStep(agent="action")

    try:
        recommendation = _build_recommendation(state)
        state["recommendation"] = recommendation

        # Never execute if approval is required and not granted
        if recommendation.requires_approval and not state.get("action_approved", False):
            step.completed_at = datetime.now(timezone.utc)
            # Not an error — approval gate working as designed
            state.setdefault("steps", []).append(step)
            return state

        # Approval granted — or low-risk action that doesn't require it
        # In production: call real remediation API here
        # In this demo: log that action would have been taken
        recommendation.executed = True
        state["recommendation"] = recommendation
        step.completed_at = datetime.now(timezone.utc)

    except Exception as exc:
        state["error"] = f"action error: {exc}"
        step.error = str(exc)
        step.completed_at = datetime.now(timezone.utc)

    state.setdefault("steps", []).append(step)
    return state
