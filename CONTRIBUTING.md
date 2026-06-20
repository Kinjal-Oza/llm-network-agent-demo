# Contributing

## Setup

```bash
git clone https://github.com/Kinjal-Oza/llm-network-agent-demo.git
cd llm-network-agent-demo
pip install -e ".[dev]"
```

No API key required — the default FakeLLM backend runs without one.

## Running tests

```bash
pytest tests/ -v
```

## Project layout

```
agents/          # Agent step functions + shared state
  state.py       # TypedDicts, dataclasses, domain types
  supervisor.py  # Alert classification (deterministic)
  investigator.py# Tool queries (deterministic)
  reasoning.py   # LLM synthesis step
  action.py      # Recommendation + approval gate
  llm.py         # Pluggable LLM backends
  graph.py       # Pipeline orchestration

tools/           # Mock observability clients
  bgp_mock.py    # BGP session and route table
  prometheus_mock.py  # Metrics time series
  service_mesh_mock.py  # Istio/Envoy-style traffic health

tests/           # Pytest test suite
examples/        # Runnable incident scenarios
docs/            # Architecture and design notes
```

## Adding a new alert class

1. Add to `AlertClass` in `agents/state.py`
2. Add metric-to-class mappings in `agents/supervisor.py`
3. Add investigation path in `agents/investigator.py`
4. Add tests in `tests/test_investigator.py`

## Adding a new tool

1. Add a typed function to the appropriate `tools/` module
2. Call it from the investigation path that needs it
3. Add a test in `tests/test_investigator.py`

## LLM backends

```bash
# Default — no key needed
NETWORK_AGENT_LLM_BACKEND=fake python examples/run_bgp_incident.py

# OpenAI
NETWORK_AGENT_LLM_BACKEND=openai OPENAI_API_KEY=sk-... python examples/run_bgp_incident.py

# Anthropic
NETWORK_AGENT_LLM_BACKEND=anthropic ANTHROPIC_API_KEY=sk-ant-... python examples/run_bgp_incident.py
```
