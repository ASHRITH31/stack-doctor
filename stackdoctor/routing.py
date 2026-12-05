"""Advisory routing observations from RIPEstat's public Data API."""

from functools import lru_cache
from http.client import HTTPException
from ipaddress import ip_address, ip_network
import json
from time import monotonic
from urllib.parse import urlencode
from urllib.request import urlopen


@lru_cache(maxsize=256)
def _fetch(endpoint: str, query: str, cache_window: int) -> dict:
    url = f"https://stat.ripe.net/data/{endpoint}/data.json?{query}"
    with urlopen(url, timeout=3) as response:
        payload = json.loads(response.read(1024 * 1024))
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        raise ValueError("RIPEstat did not return a successful response")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ValueError("Missing RIPEstat data")
    return data


def check_routing(addresses: list[str], low_visibility_fraction: float = 0.5) -> list[dict]:
    """Look up unique DNS answers, sharing a bounded request budget across the run."""
    if not 0 <= low_visibility_fraction <= 1:
        raise ValueError("Visibility threshold must be between zero and one")
    window = int(monotonic() // 300)
    deadline = monotonic() + 15
    lookups = {}

    def lookup(endpoint: str, **params: str) -> dict:
        query = urlencode(params)
        key = (endpoint, query)
        if key not in lookups:
            if len(lookups) >= 32 or monotonic() >= deadline:
                return {}
            try:
                lookups[key] = _fetch(endpoint, query, window)
            except (OSError, HTTPException, ValueError):
                lookups[key] = {}
        return lookups[key]

    results = []
    for ip in dict.fromkeys(map(ip_address, addresses)):
        row = dict(address=str(ip), source="RIPEstat", prefix=None, origins=[],
                   visibility=None, warnings=[], status="unavailable")
        results.append(row)
        network = lookup("network-info", resource=str(ip))
        if network.get("prefix") is None and network.get("asns") == []:
            row["status"] = "no_route_observed"
            continue
        try:
            prefix = ip_network(network.get("prefix"))
        except (TypeError, ValueError):
            continue
        if ip not in prefix or not isinstance(network.get("asns"), list):
            continue
        row["prefix"] = str(prefix)
        partial = not network["asns"]
        for value in network["asns"]:
            if not str(value).isascii() or not str(value).isdecimal() or len(str(value)) > 10:
                partial = True
                continue
            asn = int(value)
            if not 0 <= asn <= 4294967295:
                partial = True
                continue
            overview = lookup("as-overview", resource=str(asn))
            validation = lookup("rpki-validation", resource=str(asn), prefix=str(prefix))
            raw = validation.get("status")
            rpki = {"valid": "valid", "unknown": "not-found", "invalid_asn": "invalid",
                    "invalid_length": "invalid"}.get(raw, "unavailable") if isinstance(raw, str) else "unavailable"
            row["origins"].append(dict(asn=asn, holder=overview.get("holder"), rpki=rpki,
                                       validation_status=raw))
            if rpki == "invalid":
                row["warnings"].append(f"RPKI invalid for AS{asn}")
            partial |= "holder" not in overview or rpki == "unavailable"
        routing = lookup("routing-status", resource=str(prefix), min_peers_seeing="1")
        visibility = routing.get("visibility")
        counts = visibility.get(f"v{ip.version}") if isinstance(visibility, dict) else None
        if isinstance(counts, dict):
            seen, total = counts.get("ris_peers_seeing"), counts.get("total_ris_peers")
            if type(seen) is int and type(total) is int and total > 0 and 0 <= seen <= total:
                row["visibility"] = dict(seen=seen, total=total, query_time=routing.get("query_time"),
                                         threshold=low_visibility_fraction)
                if seen / total < low_visibility_fraction:
                    row["warnings"].append("Low visibility among RIS full-table peers")
        row["status"] = "partial" if partial or row["visibility"] is None else "observed"
    return results
