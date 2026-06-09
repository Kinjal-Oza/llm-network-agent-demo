"""Reasoning agent.

The only LLM step in the pipeline. Takes structured findings from the
Investigator and produces a hypothesis with causal claims.

Design principle: LLMs are unreliable at long structured sequences of
tool calls but accurate at single-shot synthesis. Everything before this
step is deterministic code. The LLM receives one focused prompt and
outputs one structured judgment.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from agents.llm import get_llm
from agents.state import (
    AgentStep, CausalClaim, NetworkFinding, NetworkHypothesis,
    NetworkInvestigationState,
)


def _build_prompt(state: NetworkInvestigationState) -> str:
    """Compose the reasoning prompt from alert + findings."""
    alert = state["alert"]
    findings = state.get("findings", [])

    findings_text = "\n".join(
        f"- [{f.severity.upper()}] {f.source}: {f.description}"
        for f in findings
    )

    return f"""You are a senior network reliability engineer reviewing alert data.

ALERT
-----
Service: {alert.service}
Metric:  {alert.metric} = {alert.current_value} (threshold: {alert.threshold})
Classification: {state.get("alert_class", "unknown")}
Severity: {alert.severity}

FINDINGS
--------
{findings_text or "(no findings collected)"}

TASK
----
1. Identify the most likely root cause.
2. List 1-3 causal claims. Each claim must reference a specific finding.
3. Assign overall confidence (0.0-1.0) and risk level (low/medium/high/critical).
4. Suggest a resolution summary in plain English.

RESPOND IN JSON only — no markdown, no explanation outside JSON:
{{
  "summary": "<one sentence root cause>",
  "causal_claims": [
    {{"claim": "<claim text>", "evidence": "<specific finding text>", "confidence": 0.0}}
  ],
  "confidence": 0.0,
  "risk_level": "high",
  "resolution_summary": "<what the operator should do>"
}}"""


def _parse_hypothesis(raw: str, state: NetworkInvestigationState) -> NetworkHypothesis:
    """Parse LLM JSON response into NetworkHypothesis."""
    try:
        # Strip possible code fences
        clean = raw.strip()
        if clean.startswith("```"):
            lines = clean.splitlines()
            clean = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

        data = json.loads(clean)
        causal_claims = [
            CausalClaim(
                claim=c["claim"],
                evidence=c["evidence"],
                confidence=float(c["confidence"]),
            )
            for c in data.get("causal_claims", [])
        ]
        return NetworkHypothesis(
            summary=data["summary"],
            causal_claims=causal_claims,
            confidence=float(data["confidence"]),
            risk_level=data["risk_level"],
            resolution_summary=data["resolution_summary"],
        )
    except Exception as exc:
        # Graceful degradation — emit a low-confidence hypothesis rather than crash
        return NetworkHypothesis(
            summary=f"LLM response parse error: {exc}. Raw: {raw[:200]}",
            causal_claims=[],
            confidence=0.1,
            risk_level="critical",
            resolution_summary="Review findings manually. LLM output was malformed.",
        )


def reasoning_step(state: NetworkInvestigationState) -> NetworkInvestigationState:
    """Run LLM synthesis over collected findings."""
    step = AgentStep(agent="reasoning")

    try:
        llm = get_llm()
        prompt = _build_prompt(state)
        raw_response = llm.complete(prompt)
        hypothesis = _parse_hypothesis(raw_response, state)
        state["hypothesis"] = hypothesis
        step.completed_at = datetime.now(timezone.utc)

    except Exception as exc:
        state["error"] = f"reasoning error: {exc}"
        step.error = str(exc)
        step.completed_at = datetime.now(timezone.utc)

    state.setdefault("steps", []).append(step)
    return state
