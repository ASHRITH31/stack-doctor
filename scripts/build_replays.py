"""Generate browser-local synthetic scenarios with the production verdict function.
Run from the checkout with python -m scripts.build_replays.
"""

import json
from pathlib import Path

from stackdoctor.diagnosis import verdict


def build(label: str) -> dict:
    host, address = "portal.example", "192.0.2.12"
    missing = label == "Hostname missing"
    mismatch = label == "Resolver mismatch"
    dns = dict(hostname=host, addresses=[] if missing else [address], mismatch=mismatch,
               status="failed" if missing else "degraded" if mismatch else "healthy", observations=[])
    for index, resolver in enumerate(("1.1.1.1", "8.8.8.8")):
        ips = [] if missing else ["192.0.2.13" if mismatch and index else address]
        for kind in ("A", "AAAA"):
            records = ips if kind == "A" else []
            dns["observations"].append(dict(resolver=resolver, type=kind, addresses=records,
                                            ttl=300 if records else None, cnames=[],
                                            outcome="nxdomain" if missing else "answered" if records else "no_data"))
        if mismatch and index:
            dns["addresses"].extend(ips)
    report = dict(hostname=host, port=443, dns=dns, routing=[], tcp=None, https=None)
    if not missing:
        invalid = label == "Invalid route origin"
        report["routing"] = [dict(address=ip, prefix="192.0.2.0/24", status="observed",
            origins=[dict(asn=64500, holder="Example Network", rpki="invalid" if invalid else "valid")],
            visibility=dict(seen=48, total=50), warnings=["RPKI invalid for AS64500"] if invalid else [])
            for ip in dns["addresses"]]
        outcome = {"TCP timeout": "timeout", "Connection refused": "refused"}.get(label, "connected")
        report["tcp"] = dict(address=address, family="IPv4", port=443, outcome=outcome,
                             elapsed_ms=3000 if outcome == "timeout" else 18)
        if outcome == "connected":
            fault = {"Expired certificate": "expired_certificate", "Hostname mismatch": "hostname_mismatch",
                     "Self-signed certificate": "self_signed"}.get(label)
            code = {"Page missing": 404, "Server error": 503}.get(label, 200)
            hop = dict(url="https://portal.example/", tls="failed" if fault else "verified",
                       http="skipped" if fault else "responded")
            if fault:
                hop["detail"] = label
            else:
                hop.update(status=code, protocol="TLSv1.3")
            report["https"] = dict(address=address, hops=[hop], outcome=fault or {
                404: "client_error", 503: "server_error"}.get(code, "response"))
    report["verdict"] = verdict(report)
    return report


if __name__ == "__main__":
    labels = ["Expired certificate", "Healthy connection", "Hostname missing", "Resolver mismatch",
              "TCP timeout", "Connection refused", "Hostname mismatch", "Self-signed certificate",
              "Page missing", "Server error", "Invalid route origin"]
    Path("web/replays.json").write_text(json.dumps({key: build(key) for key in labels}, indent=2) + "\n")

