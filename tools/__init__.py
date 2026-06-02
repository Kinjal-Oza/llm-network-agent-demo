"""LLM Network Agent Demo — tools package.

Mock observability clients. Replace each module with a real API
client to point the agents at live infrastructure.
"""
from tools.bgp_mock import (
    get_bgp_session_state,
    get_bgp_summary,
    get_bgp_route_table,
    get_route_change_log,
)
from tools.prometheus_mock import (
    query_metric,
    query_error_rate,
    query_saturation,
    query_recent_deploys,
)
from tools.service_mesh_mock import (
    get_service_health,
    get_upstream_dependencies,
    get_traffic_policy,
)

__all__ = [
    "get_bgp_session_state",
    "get_bgp_summary",
    "get_bgp_route_table",
    "get_route_change_log",
    "query_metric",
    "query_error_rate",
    "query_saturation",
    "query_recent_deploys",
    "get_service_health",
    "get_upstream_dependencies",
    "get_traffic_policy",
]
