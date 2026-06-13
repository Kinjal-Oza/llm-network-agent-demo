"""Pipeline orchestration.

Connects Supervisor → Investigator → Reasoning → Action in sequence.
Each step receives the full state dict and returns it enriched.

This is intentionally simple — a linear four-step pipeline. LangGraph
is an optional dependency for teams that need branching, retries, or
parallel investigation paths. The core pipeline runs without it.
"""
from __future__ import annotations

from agents.action import action_step
from agents.investigator import investigator_step
from agents.reasoning import reasoning_step
from agents.state import NetworkAlert, NetworkInvestigationState, new_state
from agents.supervisor import supervisor_step


def run_pipeline(
    incident_id: str,
    alert: NetworkAlert,
    action_approved: bool = False,
) -> NetworkInvestigationState:
    """Run the full four-agent pipeline for a single alert.

    Args:
        incident_id: Unique identifier for this investigation (e.g. "INC-001").
        alert: The incoming network alert.
        action_approved: Set True to permit the Action agent to execute
            remediation. Defaults to False (human-approval gate).

    Returns:
        Completed NetworkInvestigationState with findings, hypothesis,
        recommendation, and full audit trail.
    """
    state = new_state(incident_id=incident_id, alert=alert)
    state["action_approved"] = action_approved

    state = supervisor_step(state)
    if state.get("error"):
        return state

    state = investigator_step(state)
    if state.get("error"):
        return state

    state = reasoning_step(state)
    if state.get("error"):
        return state

    state = action_step(state)
    return state


def run_pipeline_with_langgraph(
    incident_id: str,
    alert: NetworkAlert,
    action_approved: bool = False,
) -> NetworkInvestigationState:
    """Optional LangGraph-backed pipeline.

    Provides the same interface as run_pipeline but uses LangGraph's
    StateGraph for step execution. Requires `pip install langgraph`.
    Falls back to run_pipeline if langgraph is not installed.
    """
    try:
        from langgraph.graph import StateGraph, END  # type: ignore
    except ImportError:
        return run_pipeline(incident_id, alert, action_approved)

    builder = StateGraph(NetworkInvestigationState)
    builder.add_node("supervisor", supervisor_step)
    builder.add_node("investigator", investigator_step)
    builder.add_node("reasoning", reasoning_step)
    builder.add_node("action", action_step)

    builder.set_entry_point("supervisor")
    builder.add_edge("supervisor", "investigator")
    builder.add_edge("investigator", "reasoning")
    builder.add_edge("reasoning", "action")
    builder.add_edge("action", END)

    graph = builder.compile()

    initial_state = new_state(incident_id=incident_id, alert=alert)
    initial_state["action_approved"] = action_approved
    return graph.invoke(initial_state)
