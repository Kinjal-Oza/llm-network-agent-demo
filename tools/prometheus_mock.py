"""Mock Prometheus client.

Returns realistic-looking metric data for common network alert scenarios.
Replace this module with a real Prometheus HTTP API client to point the
agents at live infrastructure.

All functions use typed signatures — no **kwargs. Typed inputs are the
primary defence against hallucinated tool calls.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional


def query_metric(
    service: str,
    metric: str,
    window_minutes: int = 15,
    step_seconds: int = 60,
) -> dict:
    """Query a metric time series for a service.

    Returns:
        {
            "metric": str,
            "service": str,
            "values": list[{"timestamp": str, "value": float}],
            "current": float,
            "mean": float,
            "p99": float,
            "anomaly_detected": bool,
        }
    """
    _validate_positive_int(window_minutes, "window_minutes")
    _validate_positive_int(step_seconds, "step_seconds")

    # Synthetic values keyed on metric type
    scenarios = _get_scenario(service, metric)
    return {
        "metric": metric,
        "service": service,
        "window_minutes": window_minutes,
        "values": scenarios["series"],
        "current": scenarios["current"],
        "mean": scenarios["mean"],
        "p99": scenarios["p99"],
        "anomaly_detected": scenarios["anomaly"],
        "queried_at": datetime.now(timezone.utc).isoformat(),
    }


def query_error_rate(service: str, window_minutes: int = 5) -> dict:
    """Query HTTP/RPC error rate for a service."""
    _validate_positive_int(window_minutes, "window_minutes")
    scenario = _get_scenario(service, "error_rate_pct")
    return {
        "service": service,
        "error_rate_pct": scenario["current"],
        "baseline_error_rate_pct": 0.2,
        "elevated": scenario["current"] > 1.0,
        "window_minutes": window_minutes,
    }


def query_saturation(service: str) -> dict:
    """Query CPU, memory, and connection pool saturation for a service."""
    return {
        "service": service,
        "cpu_pct": 72.0,
        "memory_pct": 61.0,
        "connection_pool_utilization_pct": 94.0,  # Elevated — key finding
        "connection_pool_max": 200,
        "connection_pool_active": 188,
        "open_file_descriptors": 4820,
    }


def query_recent_deploys(service: str, lookback_hours: int = 24) -> dict:
    """Query recent deployment events for a service."""
    return {
        "service": service,
        "deploys": [
            {
                "deploy_id": "deploy-20260622-0134",
                "deployed_at": "2026-06-22T01:34:00Z",
                "version": "v2.14.1",
                "previous_version": "v2.13.8",
                "deployed_by": "ci-pipeline",
                "rollback_available": True,
            }
        ],
        "lookback_hours": lookback_hours,
    }


# ── Internal helpers ──────────────────────────────────────────────────────────

def _validate_positive_int(value: int, name: str) -> None:
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def _get_scenario(service: str, metric: str) -> dict:
    """Return canned scenario data based on service and metric."""
    # BGP / routing scenarios
    if "bgp" in service.lower() or metric in ("bgp_session_state", "bgp_prefix_count", "packet_loss_pct"):
        return {
            "series": [{"timestamp": f"T+{i}m", "value": 0.0 if i < 5 else 12.0 + i} for i in range(15)],
            "current": 24.5,
            "mean": 8.1,
            "p99": 28.3,
            "anomaly": True,
        }
    # Latency / connection pool scenarios
    if "latency" in metric.lower() or metric == "p99_latency_ms":
        return {
            "series": [{"timestamp": f"T+{i}m", "value": 210.0 if i < 8 else 210.0 + (i - 8) * 80} for i in range(15)],
            "current": 820.0,
            "mean": 340.0,
            "p99": 890.0,
            "anomaly": True,
        }
    # Error rate
    if "error" in metric.lower():
        return {
            "series": [{"timestamp": f"T+{i}m", "value": 0.1 if i < 9 else 3.2 + i * 0.5} for i in range(15)],
            "current": 5.8,
            "mean": 1.2,
            "p99": 6.4,
            "anomaly": True,
        }
    # Default — low baseline, no anomaly
    return {
        "series": [{"timestamp": f"T+{i}m", "value": 1.0 + i * 0.05} for i in range(15)],
        "current": 1.7,
        "mean": 1.35,
        "p99": 1.72,
        "anomaly": False,
    }
