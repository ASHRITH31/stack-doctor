"""Google-authenticated diagnostics for operator-pinned domains."""

from hashlib import sha256
import json
from ipaddress import ip_address, ip_network
from threading import Lock
from time import monotonic

import dns.exception
import dns.resolver
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.id_token import verify_oauth2_token

from .diagnosis import diagnostic_events
from .layers import normalize_hostname


def _subject(authorization: str, client_id: str) -> str:
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sign in with Google.")
    try:
        claims = verify_oauth2_token(authorization[7:], Request(), client_id)
    except (GoogleAuthError, ValueError, TypeError):
        raise HTTPException(401, "Sign in again to verify your account.") from None
    if not claims.get("sub"):
        raise HTTPException(401, "Missing Google account identifier.")
    return claims["sub"]


def _owns_domain(host: str, proof: str) -> bool:
    try:
        records = dns.resolver.resolve(f"_stackdoctor.{host}.", "TXT", lifetime=3, search=False)
        return any(b"".join(record.strings) == proof.encode() for record in records)
    except (dns.exception.DNSException, OSError):
        return False


# Explicit exclusions cover special assignments missed by older Python 3.11 builds.
SPECIAL = tuple(map(ip_network, (
    "192.0.0.0/24", "192.88.99.0/24", "168.63.129.16/32",
    "2001::/23", "2001:db8::/32", "2002::/16", "3fff::/20",
)))
V6_UNICAST = ip_network("2000::/3")


def _public_ip(addresses: list[str]) -> str:
    for value in addresses:
        ip = ip_address(value)
        if (not ip.is_global or ip.is_multicast or ip.is_reserved or "%" in value
                or (ip.version == 6 and ip not in V6_UNICAST)
                or any(ip in subnet for subnet in SPECIAL)):
            raise ValueError("DNS returned a non-public or special-use address.")
    return str(ip_address(addresses[0]))


def install_live(app: FastAPI, pins: dict[str, str], client_id: str, public: bool = False) -> None:
    """Expose the authenticated beta only when explicitly configured."""
    lock = Lock()
    cooldowns = {}

    @app.get("/api/config")
    def config() -> dict:
        return {"client_id": client_id, "enabled": bool(client_id and (public or pins)), "public": public}

    @app.post("/api/live/{host}")
    def live(host: str, authorization: str = Header(default="")) -> StreamingResponse:
        if not client_id or (not public and host not in pins):
            raise HTTPException(403, "This hostname has not been enrolled by the operator.")
        subject = _subject(authorization, client_id)
        try:
            host = normalize_hostname(host)
        except ValueError:
            raise HTTPException(400, "Enter a hostname without a path or port.") from None
        if "." not in host or not host.split(".")[-1].isalpha() and not host.split(".")[-1].startswith("xn--"):
            raise HTTPException(400, "Enter a public DNS hostname.")

        def authorize(addresses: list[str]) -> str:
            selected = _public_ip(addresses)
            with lock:
                key = ("ip", selected)
                if cooldowns.get(key, 0) > monotonic():
                    raise ValueError("This address was recently checked. Wait 30 seconds.")
                cooldowns[key] = monotonic() + 30
            return selected

        digest = sha256(f"{client_id}:{subject}:{host}".encode()).hexdigest()
        proof = f"stackdoctor={digest}"
        with lock:
            now = monotonic()
            for key in list(cooldowns):
                if cooldowns[key] <= now:
                    del cooldowns[key]
            user_key = ("user", subject)
            target_key = ("host", host) if public else ("ip", pins[host])
            if user_key in cooldowns or target_key in cooldowns:
                raise HTTPException(429, "Wait 30 seconds between checks by account and destination.")
            cooldowns[user_key] = now + 30
        if not public and not _owns_domain(host, proof):
            raise HTTPException(403, f"Publish TXT {proof} at _stackdoctor.{host} and retry after DNS updates.")
        with lock:
            if cooldowns.get(target_key, 0) > monotonic():
                raise HTTPException(429, "This destination was recently checked.")
            cooldowns[target_key] = monotonic() + 30

        def stream():
            try:
                if public:
                    events = diagnostic_events(host, 443, None, authorize=authorize)
                else:
                    events = diagnostic_events(host, 443, pins[host])
                for event in events:
                    yield json.dumps(event) + "\n"
            except ValueError as error:
                yield json.dumps({"error": str(error)}) + "\n"
            except OSError:
                yield json.dumps({"error": "Probe failed. Verify the approved IP and DNS answers."}) + "\n"

        return StreamingResponse(stream(), media_type="application/x-ndjson",
                                 headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

