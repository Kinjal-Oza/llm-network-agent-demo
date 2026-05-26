# llm-network-agent-demo

Reference implementation of a four-agent architecture for LLM-driven network operations automation.

Backs the article **"LLM Agents for Network Automation"** by Kinjal Vaishnav.

---

## What this is

A minimal, runnable demonstration of how LLM agents can automate network incident triage — the class of problem where rule-based alerting generates noise but reasoning over correlated signals can surface root causes.

The system uses four agents:

| Agent | Role |
|---|---|
| **Supervisor** | Classifies incoming alerts, routes to specialist agents, synthesizes output |
| **Investigator** | Queries observability tools (Prometheus, BGP routing table, service mesh), returns structured findings |
| **Reasoning** | The only LLM-driven step — applies causal reasoning over findings, forms a hypothesis |
| **Action** | Recommends remediation, applies a human-approval gate before any execution |

## Architecture

```
Alert
  │
  ▼
Supervisor ──────────────────────────────────────────────┐
  │                                                       │
  ▼                                                       │
Investigator                                             │
  │  (Prometheus, BGP mock, routing table, service mesh)  │
  ▼                                                       │
Reasoning (LLM)                                          │
  │  (causal hypothesis with confidence score)            │
  ▼                                                       │
Action ◄─────────────────────────────────────────────────┘
  │  (human-approval gate — closed by default)
  ▼
Recommendation
```

State flows through the pipeline as a typed `NetworkInvestigationState` object. Every finding, hypothesis, and recommendation is recorded with source and timestamp — full audit trail.

## Quick start

```bash
git clone https://github.com/Kinjal-Oza/llm-network-agent-demo.git
cd llm-network-agent-demo
pip install -e ".[dev]"
pytest

# Run BGP flap incident example
python -m examples.run_bgp_incident

# Run latency cascade example
python -m examples.run_latency_cascade
```

Requires Python 3.10+. No external API keys needed — default uses a deterministic fake LLM backend.

## Using a real LLM

```bash
# OpenAI
export NETWORK_AGENT_LLM_BACKEND=openai
export OPENAI_API_KEY=sk-...

# Anthropic
export NETWORK_AGENT_LLM_BACKEND=anthropic
export ANTHROPIC_API_KEY=sk-ant-...
```

## Design principles

**Tool schemas are typed.** The most common agent failure is a hallucinated tool call — a function name with a typo or a parameter the function doesn't accept. Every tool in this repo uses typed signatures validated before execution.

**The reasoning step is the only LLM step.** Routing, tool calls, and approval gates are deterministic code. LLM inference is reserved for the one task that is genuinely model-shaped: causal reasoning over correlated findings.

**Human approval is closed by default.** `ENABLE_AUTONOMOUS_ACTIONS` defaults to `False`. The agent recommends; a human approves. This is the right default for network infrastructure — the cost of a wrong autonomous action is real.

**Mock tools are the integration boundary.** The `tools/` directory contains mock implementations of Prometheus, BGP routing queries, and service mesh APIs. Replace these with real clients without changing the agent layer.

## Running tests

```bash
make test          # full suite
make test-cov      # with coverage report
make demo          # BGP flap scenario
make demo-cascade  # latency cascade scenario
```

## License

MIT. See [LICENSE](LICENSE).

## Author

Kinjal Vaishnav · IEEE Senior Member · [linkedin.com/in/kinjalozavaishnav](https://linkedin.com/in/kinjalozavaishnav)
