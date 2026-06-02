"""Mock BGP routing table client.

Simulates queries to a BGP routing daemon (e.g. Bird, FRR, Quagga).
Replace with real NETCONF/RESTCONF or gRPC calls to your routing platform.
"""
from __future__ import annotations


def get_bgp_session_state(peer_ip: str) -> dict:
    """Get BGP session state for a specific peer.

    Args:
        peer_ip: IPv4 or IPv6 address of the BGP peer

    Returns BGP session details including state, uptime, and prefix counts.
    """
    if not peer_ip or not isinstance(peer_ip, str):
        raise ValueError(f"peer_ip must be a non-empty string, got {peer_ip!r}")

    return {
        "peer_ip": peer_ip,
        "peer_as": 65002,
        "local_as": 65001,
        "state": "Active",           # Not Established — session is down
        "previous_state": "Established",
        "session_uptime_seconds": 0,
        "last_established_seconds_ago": 847,
        "holdtime_seconds": 90,
        "keepalive_seconds": 30,
        "last_error": "Hold Timer Expired",
        "prefixes_received": 0,
        "prefixes_advertised": 142,
        "flap_count_24h": 3,
    }


def get_bgp_route_table(prefix: str) -> dict:
    """Get BGP routing information for a specific prefix.

    Args:
        prefix: IP prefix in CIDR notation (e.g. "10.0.0.0/24")
    """
    if not prefix or "/" not in prefix:
        raise ValueError(f"prefix must be in CIDR notation, got {prefix!r}")

    return {
        "prefix": prefix,
        "best_path": None,              # No best path — route withdrawn
        "available_paths": [],
        "withdrawn": True,
        "last_withdrawn_seconds_ago": 851,
        "previous_next_hop": "192.0.2.1",
        "previous_as_path": "65001 65002 65003",
        "withdraw_reason": "BGP NOTIFICATION: Hold Timer Expired",
    }


def get_bgp_summary() -> dict:
    """Get a summary of all BGP peers and their states."""
    return {
        "total_peers": 4,
        "established": 3,
        "active": 1,         # One peer down
        "idle": 0,
        "peers": [
            {"peer_ip": "192.0.2.1", "state": "Active",      "prefixes": 0,   "flaps_24h": 3},
            {"peer_ip": "192.0.2.2", "state": "Established", "prefixes": 284, "flaps_24h": 0},
            {"peer_ip": "192.0.2.3", "state": "Established", "prefixes": 156, "flaps_24h": 0},
            {"peer_ip": "192.0.2.4", "state": "Established", "prefixes": 98,  "flaps_24h": 0},
        ],
        "total_prefixes_received": 538,
        "routing_table_version": 18342,
    }


def get_route_change_log(lookback_minutes: int = 30) -> dict:
    """Get recent route changes from the BGP event log.

    Args:
        lookback_minutes: How far back to look for route changes
    """
    if not isinstance(lookback_minutes, int) or lookback_minutes <= 0:
        raise ValueError(f"lookback_minutes must be a positive integer, got {lookback_minutes!r}")

    return {
        "lookback_minutes": lookback_minutes,
        "events": [
            {
                "event_type": "session_down",
                "peer_ip": "192.0.2.1",
                "timestamp": "2026-06-22T14:05:47Z",
                "detail": "Hold Timer Expired after 90s",
                "prefixes_affected": 284,
            },
            {
                "event_type": "route_withdrawn",
                "prefix": "10.42.0.0/16",
                "peer_ip": "192.0.2.1",
                "timestamp": "2026-06-22T14:05:48Z",
                "detail": "Withdrawn due to peer session loss",
                "prefixes_affected": 1,
            },
            {
                "event_type": "route_withdrawn",
                "prefix": "10.43.0.0/16",
                "peer_ip": "192.0.2.1",
                "timestamp": "2026-06-22T14:05:48Z",
                "detail": "Withdrawn due to peer session loss",
                "prefixes_affected": 1,
            },
        ],
    }
