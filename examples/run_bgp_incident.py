"""Example: BGP session loss incident.

Simulates a BGP peer going down, causing route withdrawals
and downstream packet loss on the affected prefix.

Run:
    python examples/run_bgp_incident.py
"""
from __future__ import annotations

import sys
import os

# Allow running from the repo root without installing the package
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents import run_pipeline
from agents.state import NetworkAlert


def main() -> None:
    alert = NetworkAlert(
        alert_id="ALERT-BGP-001",
        service="core-router",
        metric="bgp_route_withdrawals",
        current_value=284.0,
        threshold=10.0,
        classification="bgp",
        severity="critical",
        source_ip="192.0.2.1",
        affected_prefixes=["10.42.0.0/16", "10.43.0.0/16"],
    )

    print("=" * 60)
    print("BGP SESSION LOSS — INCIDENT DEMO")
    print("=" * 60)
    print(f"Alert:   {alert.alert_id}")
    print(f"Service: {alert.service}")
    print(f"Metric:  {alert.metric} = {alert.current_value} (threshold {alert.threshold})")
    print(f"Peer:    {alert.source_ip}")
    print()

    state = run_pipeline(
        incident_id="INC-2026-BGP-001",
        alert=alert,
        action_approved=False,
    )

    # Print results
    print(f"Alert class: {state.get('alert_class')}")
    print()

    findings = state.get("findings", [])
    print(f"Findings ({len(findings)}):")
    for f in findings:
        print(f"  [{f.severity.upper():8}] {f.source}: {f.description[:90]}")
    print()

    hyp = state.get("hypothesis")
    if hyp:
        print("Hypothesis:")
        print(f"  Summary:    {hyp.summary}")
        print(f"  Confidence: {hyp.confidence:.0%}")
        print(f"  Risk:       {hyp.risk_level}")
        print(f"  Resolution: {hyp.resolution_summary}")
        print()

    rec = state.get("recommendation")
    if rec:
        print("Recommendation:")
        print(f"  Action:   {rec.action_type}")
        print(f"  Target:   {rec.target}")
        print(f"  Requires approval: {rec.requires_approval}")
        print(f"  Executed: {rec.executed}")
        print()

    steps = state.get("steps", [])
    print(f"Pipeline steps: {[s.agent for s in steps]}")

    if state.get("error"):
        print(f"\nERROR: {state['error']}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
