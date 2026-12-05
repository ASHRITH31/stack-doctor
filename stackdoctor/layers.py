"""Bounded DNS and TCP probes for one diagnostic target."""

import ipaddress
import re
import socket
import time

import dns.exception
import dns.resolver


def normalize_hostname(hostname: str) -> str:
    """Return the validated ASCII hostname used by network probes."""
    name = hostname.removesuffix(".").encode("idna").decode("ascii").lower()
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    if len(name) > 253 or not all(re.fullmatch(label, part) for part in name.split(".")):
        raise ValueError("Enter a single hostname.")

    return name


def check_dns(hostname: str) -> dict:
    # Compare both address families across two recursive resolvers.
    name = normalize_hostname(hostname)
    started = time.monotonic()
    observations = []
    signatures = []
    addresses = []
    for server in ("1.1.1.1", "8.8.8.8"):
        resolver = dns.resolver.Resolver(configure=False)
        resolver.nameservers = [server]
        signature = []
        for kind in ("A", "AAAA"):
            records = []
            aliases = []
            ttl = None
            try:
                answer = resolver.resolve(name, kind, lifetime=2.0, search=False,
                                          raise_on_no_answer=False)
                aliases = [
                    (rrset.name.to_text().lower(), rrset[0].target.to_text().lower(), rrset.ttl)
                    for rrset in answer.chaining_result.cnames
                ]
                if answer.rrset is not None:
                    ttl = answer.rrset.ttl
                    records = sorted({r.address for r in answer.rrset})
                outcome = "answered" if records else "no_data"
            except dns.resolver.NXDOMAIN:
                outcome = "nxdomain"
            except dns.exception.Timeout:
                outcome = "timeout"
            except (dns.exception.DNSException, OSError):
                outcome = "resolver_error"
            observations.append(dict(resolver=server, type=kind, outcome=outcome,
                                     addresses=records, ttl=ttl, cnames=aliases))
            addresses.extend(records)
            signature.append((outcome, records, [alias[:2] for alias in aliases]))
        signatures.append(signature)

    incomplete = any(row["outcome"] in {"timeout", "resolver_error"} for row in observations)
    mismatch = any(a != b for a, b in zip(*signatures)
                   if a[0] not in {"timeout", "resolver_error"}
                   and b[0] not in {"timeout", "resolver_error"})
    status = "failed" if not addresses else "degraded" if mismatch or incomplete else "healthy"
    return dict(elapsed_ms=round((time.monotonic() - started) * 1000, 2), hostname=name, status=status, mismatch=mismatch,
                addresses=list(dict.fromkeys(addresses)), observations=observations)


def check_tcp(address: str, port: int = 443) -> dict:
    """Measure one TCP connection to the selected numeric address and port."""
    ip = ipaddress.ip_address(address)
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    family = socket.AF_INET6 if ip.version == 6 else socket.AF_INET
    started = time.monotonic()
    try:
        with socket.socket(family, socket.SOCK_STREAM) as connection:
            connection.settimeout(3.0)
            connection.connect((str(ip), port))
        outcome = "connected"
    except TimeoutError:
        outcome = "timeout"
    except ConnectionRefusedError:
        outcome = "refused"
    except OSError:
        outcome = "network_error"
    return dict(address=str(ip), family=f"IPv{ip.version}", port=port, outcome=outcome,
                elapsed_ms=round((time.monotonic() - started) * 1000, 2))


