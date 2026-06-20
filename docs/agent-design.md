# Agent Design Notes

## Why Four Agents?

A single "do everything" LLM agent has two failure modes: it calls
tools it shouldn't (hallucination), or it misses tools it should
(omission). Both produce wrong answers at production scale.

The four-agent split follows a simple principle: each agent has one
job and one input/output contract.

| Agent       | Job                    | Input              | Output             |
|-------------|------------------------|--------------------|--------------------|
| Supervisor  | Classify + route       | NetworkAlert       | alert_class        |
| Investigator| Query tools            | alert_class        | list[NetworkFinding]|
| Reasoning   | Synthesize             | list[NetworkFinding]| NetworkHypothesis  |
| Action      | Recommend + gate       | NetworkHypothesis  | ActionRecommendation|

## Supervisor: Why No LLM?

Alert classification is a finite lookup problem. Metric names map to
a known set of alert classes. Using an LLM here adds latency, cost,
and nondeterminism without adding capability.

The metric-to-class mapping is in `agents/supervisor.py` as a plain
Python dict. Adding a new alert class is a two-line change.

## Investigator: Why No LLM?

The investigator's job is to call the right functions and collect
their outputs. Function selection is deterministic (BGP alerts → BGP
tools, latency alerts → Prometheus + service mesh). There is no
"select which tool to use" decision that benefits from language
understanding.

Real systems have more complex routing (e.g. checking multiple
observability backends, joining correlated data). That complexity is
better expressed as code than as LLM instructions.

## Reasoning: The Single LLM Step

The LLM receives a structured prompt with:
- The alert (service, metric, current value, threshold)
- All findings (source, severity, description)

It is asked to produce:
- A root-cause summary sentence
- 1–3 causal claims with evidence pointers
- Overall confidence (0–1)
- Risk level
- Resolution recommendation

This is a synthesis task — the LLM's strength. It is not asked to
make tool calls, decide whether to proceed, or take any action.

The response is parsed as JSON. Malformed responses produce a
degraded hypothesis with `confidence=0.1` and `risk_level="critical"`
(fail safe, not fail silent).

## Action: The Approval Gate

```python
if recommendation.requires_approval and not state.get("action_approved", False):
    return state   # Recommendation populated, execution blocked
```

This gate is not configurable via prompt injection. An LLM in an
earlier step cannot set `action_approved=True` — it is a Python bool
set by the external caller.

High and critical risk actions always require approval. The action
type (rollback, connection_pool_resize, bgp_session_reset, escalate)
is derived from the hypothesis and alert class — not from free-form
LLM output.

## State Dict vs. Message Passing

All agents share a single `NetworkInvestigationState` TypedDict.
Agents append to `state["steps"]` for the audit trail and write to
dedicated keys (findings, hypothesis, recommendation).

This avoids message-passing complexity and makes debugging simple:
after any run, `print(state)` shows the complete investigation history.

## Extending the Pipeline

**Add a new alert class:**
1. Add to `AlertClass` literal in `agents/state.py`
2. Add metric mappings to `_METRIC_CLASS_MAP` in `agents/supervisor.py`
3. Add an investigation path in `agents/investigator.py`

**Add a new tool:**
1. Add a typed function to the appropriate `tools/` module
2. Call it from the relevant investigation path in `agents/investigator.py`
3. Add a test in `tests/test_investigator.py`

**Switch to LangGraph:**
Use `run_pipeline_with_langgraph()` from `agents/graph.py`. The same
four step functions are used — LangGraph just wraps them in a
StateGraph with edge routing.
