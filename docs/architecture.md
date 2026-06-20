# Architecture Overview

## Four-Agent Pipeline

```
Alert
  │
  ▼
┌─────────────┐
│  Supervisor │  Classifies alert, routes to specialist agents
│  (code)     │  No LLM — deterministic classification table
└──────┬──────┘
       │ alert_class, routed_to
       ▼
┌─────────────┐
│ Investigator│  Queries observability stack, collects findings
│  (code)     │  BGP tools, Prometheus, service mesh
└──────┬──────┘
       │ list[NetworkFinding]
       ▼
┌─────────────┐
│  Reasoning  │  Single LLM call — synthesizes findings into
│   (LLM)     │  a causal hypothesis with confidence score
└──────┬──────┘
       │ NetworkHypothesis
       ▼
┌─────────────┐
│   Action    │  Builds remediation recommendation
│  (code)     │  Human-approval gate before any execution
└─────────────┘
```

## Design Principles

**LLM for synthesis, code for decisions.** The LLM has one job: take
a structured list of findings and produce a structured hypothesis. It
is not asked to decide which tools to call or whether to execute
remediation. Those decisions are deterministic code.

**Typed tool schemas prevent hallucinated calls.** Every mock client
function has a typed signature. No `**kwargs`. The investigator calls
specific named functions — there is no "call any tool by name" path.
Real agent frameworks that allow free-form tool selection are the most
common source of reliability failures in agentic systems.

**Human-approval gate by default.** The Action agent sets
`requires_approval=True` for high and critical risk actions. No
remediation executes unless `action_approved` is explicitly set to
`True` by an external caller. This is not a UI affordance — it is
enforced in code.

**Complete audit trail.** Every agent appends an `AgentStep` to
`state.steps`. Every finding, hypothesis, and recommendation is
stored in the state dict. After pipeline completion the caller has
full provenance for every decision.

## State Lifecycle

```
new_state() → supervisor_step() → investigator_step() → reasoning_step() → action_step()
                │                      │                      │                  │
                ├─ alert_class         ├─ findings[]          ├─ hypothesis      ├─ recommendation
                └─ routed_to          └─ steps[investigator] └─ steps[reasoning]└─ steps[action]
```

## Alert Classes

| Class       | Investigation path         | Example metric             |
|-------------|---------------------------|----------------------------|
| `bgp`       | BGP session + route table  | `bgp_route_withdrawals`    |
| `latency`   | Prometheus + service mesh  | `p99_latency_ms`           |
| `dns`       | Generic latency path       | `dns_resolution_failures`  |
| `interface` | Generic latency path       | `interface_flap_count`     |
| `policy`    | Generic latency path       | `policy_violation_count`   |
| `unknown`   | Generic latency path       | Any unrecognised metric     |

## LLM Backend

The reasoning step supports three backends selected via
`NETWORK_AGENT_LLM_BACKEND`:

- `fake` (default) — deterministic responses keyed on prompt
  keywords. No API key required. Used for CI and unit tests.
- `openai` — `gpt-4o-mini`. Requires `OPENAI_API_KEY`.
- `anthropic` — `claude-haiku-4-5-20251001`. Requires `ANTHROPIC_API_KEY`.

All three expose the same `complete(prompt: str) -> str` interface.

## Replacing Mock Clients

Each tool module has a docstring explaining what real API it simulates:

| Mock module           | Real replacement                         |
|-----------------------|------------------------------------------|
| `tools/prometheus_mock.py`   | Prometheus HTTP API (`/api/v1/query`) |
| `tools/bgp_mock.py`          | NETCONF/RESTCONF or gRPC to FRR/Bird  |
| `tools/service_mesh_mock.py` | Istio control plane API or Envoy admin|
