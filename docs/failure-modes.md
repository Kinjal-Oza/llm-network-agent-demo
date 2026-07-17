# Failure modes

Three failure modes worth naming honestly, observed while building and
testing this pipeline against the synthetic scenarios in `examples/`.

## 1. Confidence scores aren't well-calibrated

A model that reports "87% confident" sounds authoritative. It often isn't.
A high-confidence wrong hypothesis is a real possibility in the Reasoning
agent's output, and any deployment of this pattern needs a conservative
threshold for autonomous action plus a generous fallback to human review.
This repo defaults `ENABLE_AUTONOMOUS_ACTIONS` to `False` for exactly this
reason — see `agents/action.py`.

## 2. Context grows faster than expected

With multiple services involved and many tool calls of accumulated data,
the Reasoning agent's input can grow large enough that earlier findings
get crowded out. Summarizing earlier findings before handoff helps, but
it's lossy — the information dropped is sometimes the relevant one. This
repo's scenarios are small enough not to trigger this in practice, but it's
a real constraint for anyone extending the Investigator to cover more
services or a longer investigation window.

## 3. Monitoring the monitor is its own problem

Without per-step tracing (e.g. LangSmith or equivalent), debugging an agent
failure is genuinely painful — the symptom is usually "the agent took a
strange path," and the root cause is buried several tool calls deep. The
typed `NetworkInvestigationState` object (see `agents/state.py`) exists
partly to make this debuggable: every finding, hypothesis, and
recommendation carries its source and timestamp, so a strange output can
be traced back to the specific tool call or reasoning step that produced
it.

## What this list is and isn't

This is a list of failure modes observed while building and testing
against synthetic scenarios — not a claim of exhaustive production
failure-mode coverage. A real deployment of this pattern against live
traffic would surface failure modes this repo's synthetic corpus doesn't
exercise.
