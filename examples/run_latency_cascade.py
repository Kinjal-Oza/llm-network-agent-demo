"""Example: Latency cascade from connection pool exhaustion.

Simulates a payments-service p99 latency spike caused by db-proxy
connection pool exhaustion, triggered by a bad deployment.

Run:
    python examples/run_latency_cascade.py
"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents import run_pipeline
from agents.state import NetworkAlert


def main() -> None:
    alert = NetworkAlert(
        alert_id="ALERT-LAT-001",
        service="payments-service",
        metric="p99_latency_ms",
        current_value=820.0,
        threshold=300.0,
        classification="latency",
        severity="critical",
    )

    print("=" * 60)
    print("LATENCY CASCADE — INCIDENT DEMO")
    print("=" * 60)
    print(f"Alert:   {alert.alert_id}")
    print(f"Service: {alert.service}")
    print(f"Metric:  {alert.metric} = {alert.current_value}ms (threshold {alert.threshold}ms)")
    print()

    state = run_pipeline(
        incident_id="INC-2026-LAT-001",
        alert=alert,
        action_approved=False,
    )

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
        print()
        print(f"  Causal chain ({len(hyp.causal_claims)} claims):")
        for i, c in enumerate(hyp.causal_claims, 1):
            print(f"    {i}. {c.claim}")
            print(f"       Evidence: {c.evidence[:80]}")
            print(f"       Confidence: {c.confidence:.0%}")
        print()
        print(f"  Resolution: {hyp.resolution_summary}")
        print()

    rec = state.get("recommendation")
    if rec:
        print("Recommendation:")
        print(f"  Action:    {rec.action_type}")
        print(f"  Target:    {rec.target}")
        print(f"  Risk:      {rec.risk_level}")
        print(f"  Requires approval: {rec.requires_approval}")
        print(f"  Rationale: {rec.rationale[:100]}")
        print()

    steps = state.get("steps", [])
    durations = []
    for s in steps:
        if s.completed_at and s.started_at:
            ms = (s.completed_at - s.started_at).total_seconds() * 1000
            durations.append(f"{s.agent}:{ms:.0f}ms")
    print(f"Pipeline: {' → '.join(s.agent for s in steps)}")
    if durations:
        print(f"Timing:   {', '.join(durations)}")

    if state.get("error"):
        print(f"\nERROR: {state['error']}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
