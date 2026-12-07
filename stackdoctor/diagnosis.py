"""Combine bounded probes and interpret their evidence without network access."""

from collections.abc import Callable, Iterator

from .https import check_https
from .layers import check_dns, check_tcp, normalize_hostname
from .routing import check_routing


TLS_ACTIONS = {
    "expired_certificate": ("The certificate has expired.", "Renew the certificate and verify the served chain."),
    "hostname_mismatch": ("The certificate does not cover this hostname.", "Check the certificate SANs and virtual host configuration."),
    "self_signed": ("The server presented a self-signed certificate.", "Check the expected trust anchor and certificate deployment."),
    "self_signed_chain": ("The chain includes an untrusted self-signed certificate.", "Check the served chain and expected trust anchor."),
    "certificate_untrusted": ("Certificate verification failed.", "Inspect the verification detail and the served chain."),
}


def diagnose(hostname: str, port: int = 443, *, approved_ip: str | None = None) -> dict:
    """Check one hostname from this machine, selecting the first DNS address for transport."""
    for event in diagnostic_events(hostname, port, approved_ip):
        if "report" in event:
            return event["report"]
    raise RuntimeError("Missing diagnostic report")


def diagnostic_events(
    hostname: str, port: int, approved_ip: str | None,
    *, authorize: Callable[[list[str]], str] | None = None,
) -> Iterator[dict]:
    """Emit progress before each blocking probe and finish with a complete report."""
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    name = normalize_hostname(hostname)
    yield {"stage": "DNS"}
    dns = check_dns(name)
    report = dict(hostname=name, port=port, dns=dns, routing=[], tcp=None, https=None)
    if dns["addresses"]:
        if authorize is not None:
            approved_ip = authorize(dns['addresses'])
        if approved_ip is not None and approved_ip not in dns["addresses"]:
            raise ValueError("The configured demo address did not match DNS.")
        yield {"stage": "IP / BGP"}
        report["routing"] = check_routing([approved_ip] if approved_ip else dns["addresses"])
        address = approved_ip or dns["addresses"][0]
        yield {"stage": "TCP"}
        report["tcp"] = check_tcp(address, port)
        if report["tcp"]["outcome"] == "connected" and port != 80:
            yield {"stage": "TLS and HTTP"}
            report["https"] = check_https(name, address, port)
    report["verdict"] = verdict(report)
    yield {"report": report}


def verdict(report: dict) -> dict:
    """Interpret observations in fixed precedence order and retain advisory findings."""
    dns = report["dns"]
    evidence = []
    warnings = []
    if dns["status"] == "degraded":
        warnings.append(("DNS", "Public resolvers returned different answers." if dns["mismatch"]
                         else "Some DNS queries were inconclusive.", "Compare the authoritative records and recent DNS changes."))
    for row in report["routing"]:
        for warning in row["warnings"]:
            action = ("Ask the prefix holder to check the route origin and ROA."
                      if warning.startswith("RPKI invalid") else "Compare the RIS peer counts with the prefix's usual visibility.")
            warnings.append(("IP/BGP", f"{row['address']}: {warning}.", action))
        if row["status"] in {"unavailable", "partial", "no_route_observed"}:
            warnings.append(("IP/BGP", f"{row['address']}: routing data {row['status'].replace('_', ' ')}.",
                             "Recheck the prefix in RIPEstat."))

    def result(status, layer, message, action, confidence="high"):
        return dict(status=status, layer=layer, explanation=message, confidence=confidence,
                    evidence=evidence, warnings=[w[1] for w in warnings], suggested_action=action)

    for obs in dns["observations"]:
        evidence.append(f"{obs['resolver']} {obs['type']}: {obs['outcome']}")
    if not dns["addresses"]:
        outcomes = {obs["outcome"] for obs in dns["observations"]}
        message = "Both resolvers reported NXDOMAIN." if outcomes == {"nxdomain"} else "DNS returned no usable address."
        return result("failed", "DNS", message, "Check the hostname, DNS records and resolver responses.")
    tcp = report["tcp"]
    endpoint = f"{tcp['family']} {tcp['address']} port {tcp['port']}"
    evidence.append(f"{endpoint}: {tcp['outcome']}")
    if tcp["outcome"] != "connected":
        action = ("Check the service listener and port." if tcp["outcome"] == "refused"
                  else "Check connectivity and filtering from the probe location.")
        return result("failed", "TCP", f"TCP {tcp['outcome'].replace('_', ' ')} at {endpoint}.", action)
    https = report["https"]
    if https:
        hop = https["hops"][-1]
        outcome = https["outcome"]
        evidence.append(f"{hop['url']}: {hop.get('detail') or hop.get('status') or outcome}")
        if outcome in TLS_ACTIONS:
            return result("failed", "TLS", *TLS_ACTIONS[outcome])
        for phase in ("tcp", "tls", "http"):
            if hop.get(phase) == "failed":
                return result("failed", phase.upper(), f"{phase.upper()} failed while requesting {hop['url']}.",
                              "Inspect the recorded error at the selected endpoint.")
        if outcome in {"server_error", "client_error"}:
            code = hop["status"]
            action = ("Check the application and upstream service logs." if code >= 500 else
                      "Check the requested path and deployment." if code == 404 else
                      "Check the request and access requirements.")
            return result("failed", "HTTP", f"The server returned HTTP {code} for {hop['url']}.", action)
        if outcome.startswith("redirect_"):
            return result("degraded", "HTTP", "The redirect chain stopped at the configured boundary.",
                          "Review the recorded redirect destination.")
    if warnings:
        layer, message, action = warnings[0]
        return result("degraded", layer, message, action, "medium")
    return result("healthy", None, f"The requested checks succeeded at {endpoint}.",
                  "If the issue persists, compare results from the affected network.")




