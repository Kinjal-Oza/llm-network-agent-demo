"""Pluggable LLM backend.

Default is a deterministic fake — no API key needed, fully reproducible,
suitable for CI and unit tests.

To use a real LLM:
    export NETWORK_AGENT_LLM_BACKEND=openai   # or anthropic
    export OPENAI_API_KEY=sk-...
    export ANTHROPIC_API_KEY=sk-ant-...
"""
from __future__ import annotations

import os
from typing import Any


class FakeLLM:
    """Deterministic LLM for testing and demos.

    Returns canned responses keyed on keywords in the prompt.
    Covers BGP flap, latency cascade, DNS failure, and interface error scenarios.
    """

    _BGP_RESPONSE = """{
  "summary": "BGP session loss with upstream peer caused route withdrawal and downstream traffic impact",
  "causal_claims": [
    {
      "claim": "BGP keepalive timeout expired, dropping the session to Active state",
      "evidence": "BGP session with peer is Active (last established 847s ago, last error: Hold Timer Expired)",
      "confidence": 0.92
    },
    {
      "claim": "Route withdrawal propagated to 284 prefixes, causing traffic rerouting and packet loss",
      "evidence": "session_down event at 2026-06-22T14:05:47Z affecting 284 prefixes",
      "confidence": 0.88
    }
  ],
  "confidence": 0.90,
  "risk_level": "critical",
  "resolution_summary": "Verify BGP session state with upstream peer (192.0.2.1). Check for MTU mismatch or keepalive timer misconfiguration on the peering link. If session is flapping repeatedly, soft-clear the BGP table after stabilization to force route re-advertisement."
}"""

    _LATENCY_RESPONSE = """{
  "summary": "Connection pool exhaustion on db-proxy upstream causing p99 latency spike",
  "causal_claims": [
    {
      "claim": "db-proxy connection pool near exhaustion is serializing requests and inflating latency",
      "evidence": "Upstream db-proxy: connection pool 94%, error rate 4.8%, p99 latency 412ms",
      "confidence": 0.89
    },
    {
      "claim": "Recent deployment v2.14.1 likely introduced a connection leak or pool misconfiguration",
      "evidence": "Recent deploy: v2.14.1 (from v2.13.8) at 2026-06-22T01:34:00Z — rollback available: True",
      "confidence": 0.74
    }
  ],
  "confidence": 0.85,
  "risk_level": "high",
  "resolution_summary": "Rollback to v2.13.8 to restore connection pool defaults. Alternatively, increase db-proxy max_connections from 200 to 400 as a temporary measure. Monitor connection_pool_utilization_pct post-action."
}"""

    _DNS_RESPONSE = """{
  "summary": "DNS resolver negative cache propagation causing partial resolution failures",
  "causal_claims": [
    {
      "claim": "Negative cache entries propagated across resolver nodes, causing selective domain failures",
      "evidence": "DNS resolution failure rate elevated with no corresponding upstream connectivity loss",
      "confidence": 0.78
    }
  ],
  "confidence": 0.75,
  "risk_level": "medium",
  "resolution_summary": "Flush DNS resolver cache on all nodes and verify resolver configuration against expected state. Monitor resolution success rate for 10 minutes post-flush."
}"""

    _INTERFACE_RESPONSE = """{
  "summary": "Physical layer degradation on interface causing rising error counters",
  "causal_claims": [
    {
      "claim": "FCS error pattern indicates physical layer issue — flapping SFP or marginal cable signal",
      "evidence": "Interface error counters rising without corresponding traffic volume increase",
      "confidence": 0.82
    }
  ],
  "confidence": 0.80,
  "risk_level": "high",
  "resolution_summary": "Check interface error counters for FCS errors. Verify SFP health and transceiver diagnostics. Review recent change log for the affected device."
}"""

    _DEFAULT_RESPONSE = """{
  "summary": "Configuration drift causing service degradation with no clear hardware fault",
  "causal_claims": [
    {
      "claim": "Anomaly pattern consistent with configuration drift event",
      "evidence": "Degraded performance metrics with no hardware fault detected",
      "confidence": 0.55
    }
  ],
  "confidence": 0.55,
  "risk_level": "medium",
  "resolution_summary": "Compare current running configuration against last known good state. Review recent change log and check for policy conflicts in the affected network segment."
}"""

    def complete(self, prompt: str) -> str:
        p = prompt.lower()
        if "bgp" in p or "route" in p or "prefix" in p or "peer" in p or "hold timer" in p:
            return self._BGP_RESPONSE
        if "latency" in p or "p99" in p or "connection pool" in p or "deploy" in p:
            return self._LATENCY_RESPONSE
        if "dns" in p or "resolution" in p or "resolver" in p:
            return self._DNS_RESPONSE
        if "interface" in p or "error counter" in p or "sfp" in p or "fcs" in p:
            return self._INTERFACE_RESPONSE
        return self._DEFAULT_RESPONSE


class OpenAILLM:
    """OpenAI backend. Requires: pip install openai"""

    def __init__(self, model: str = "gpt-4o-mini") -> None:
        try:
            from openai import OpenAI
            self._client = OpenAI()
            self._model = model
        except ImportError:
            raise ImportError("pip install openai to use the OpenAI backend")

    def complete(self, prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""


class AnthropicLLM:
    """Anthropic backend. Requires: pip install anthropic"""

    def __init__(self, model: str = "claude-haiku-4-5-20251001") -> None:
        try:
            import anthropic
            self._client = anthropic.Anthropic()
            self._model = model
        except ImportError:
            raise ImportError("pip install anthropic to use the Anthropic backend")

    def complete(self, prompt: str) -> str:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text


def get_llm() -> Any:
    """Return the configured LLM backend."""
    backend = os.environ.get("NETWORK_AGENT_LLM_BACKEND", "fake").lower()
    if backend == "openai":
        return OpenAILLM()
    if backend == "anthropic":
        return AnthropicLLM()
    return FakeLLM()
