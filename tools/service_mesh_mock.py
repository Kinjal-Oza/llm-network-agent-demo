"""Mock service mesh client (Istio/Envoy-style).

Simulates queries to a service mesh control plane for inter-service
traffic health, circuit breaker state, and retry metrics.
Replace with real Istio API or Envoy admin API calls.
"""
from __future__ import annotations


def get_service_health(service: str) -> dict:
    """Get overall health and traffic metrics for a service.

    Args:
        service: Service name (e.g. "payments-service", "db-proxy")
    """
    if not service or not isinstance(service, str):
        raise ValueError(f"service must be a non-empty string, got {service!r}")

    return {
        "service": service,
        "healthy_instances": 6,
        "total_instances": 8,
        "unhealthy_instances": 2,
        "circuit_breaker_open": False,
        "rps": 1240.0,
        "success_rate_pct": 94.2,
        "p50_latency_ms": 180.0,
        "p99_latency_ms": 820.0,
        "active_retries": 892,          # Elevated — connection exhaustion signal
        "retry_rate_pct": 18.4,
    }


def get_upstream_dependencies(service: str) -> dict:
    """Get health of upstream services this service depends on.

    Args:
        service: Service name
    """
    if not service or not isinstance(service, str):
        raise ValueError(f"service must be a non-empty string, got {service!r}")

    return {
        "service": service,
        "upstreams": [
            {
                "name": "db-proxy",
                "healthy": True,
                "p99_latency_ms": 412.0,
                "error_rate_pct": 4.8,
                "connection_pool_pct": 94.0,   # Near exhaustion
            },
            {
                "name": "cache-service",
                "healthy": True,
                "p99_latency_ms": 3.2,
                "error_rate_pct": 0.1,
                "connection_pool_pct": 22.0,
            },
            {
                "name": "auth-service",
                "healthy": True,
                "p99_latency_ms": 28.0,
                "error_rate_pct": 0.3,
                "connection_pool_pct": 41.0,
            },
        ],
    }


def get_traffic_policy(service: str) -> dict:
    """Get current traffic policy (circuit breaker, retries, timeouts).

    Args:
        service: Service name
    """
    return {
        "service": service,
        "circuit_breaker": {
            "enabled": True,
            "consecutive_errors_threshold": 5,
            "interval_seconds": 10,
            "base_ejection_time_seconds": 30,
        },
        "retry_policy": {
            "attempts": 3,
            "per_try_timeout_ms": 2000,
            "retry_on": ["5xx", "reset", "connect-failure"],
        },
        "timeout_ms": 5000,
        "connection_pool": {
            "max_connections": 200,
            "max_pending_requests": 100,
            "max_retries": 3,
        },
    }
