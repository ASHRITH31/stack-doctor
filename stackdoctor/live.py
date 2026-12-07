"""Google-authenticated diagnostics for operator-pinned domains."""

from hashlib import sha256
import json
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


def install_live(app: FastAPI, pins: dict[str, str], client_id: str) -> None:
    """Expose the authenticated beta only when explicitly configured."""
    lock = Lock()
    cooldowns = {}

    @app.get("/api/config")
    def config() -> dict:
        return {"client_id": client_id, "enabled": bool(pins and client_id)}

    @app.post("/api/live/{host}")
    def live(host: str, authorization: str = Header(default="")) -> StreamingResponse:
        if not client_id or host not in pins:
            raise HTTPException(403, "This hostname has not been enrolled by the operator.")
        subject = _subject(authorization, client_id)
        digest = sha256(f"{client_id}:{subject}:{host}".encode()).hexdigest()
        proof = f"stackdoctor={digest}"
        with lock:
            now = monotonic()
            for key in list(cooldowns):
                if cooldowns[key] <= now:
                    del cooldowns[key]
            user_key = ("user", subject)
            target_key = ("ip", pins[host])
            if user_key in cooldowns or target_key in cooldowns:
                raise HTTPException(429, "Wait 30 seconds between checks by account and destination.")
            cooldowns[user_key] = now + 30
        if not _owns_domain(host, proof):
            raise HTTPException(403, f"Publish TXT {proof} at _stackdoctor.{host} and retry after DNS updates.")
        with lock:
            if cooldowns.get(target_key, 0) > monotonic():
                raise HTTPException(429, "This destination was recently checked.")
            cooldowns[target_key] = monotonic() + 30

        def stream():
            try:
                for event in diagnostic_events(host, 443, pins[host]):
                    yield json.dumps(event) + "\n"
            except (OSError, ValueError):
                yield json.dumps({"error": "Probe failed. Verify the approved IP and DNS answers."}) + "\n"

        return StreamingResponse(stream(), media_type="application/x-ndjson",
                                 headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
