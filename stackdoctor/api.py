"""Serve the diagnostic UI and operator-configured demo hosts."""

import ipaddress
import json
import os
from pathlib import Path
from threading import Lock
from time import monotonic

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from .diagnosis import diagnose
from .layers import normalize_hostname
from .live import install_live


def create_app(targets: dict[str, str], client_id: str = "", *, public: bool = False) -> FastAPI:
    approved = {}
    for host, address in targets.items():
        ip = ipaddress.ip_address(address)
        if not ip.is_global or ip.is_multicast or ip.is_reserved:
            raise ValueError("Demo pins must be public unicast addresses.")
        approved[normalize_hostname(host)] = str(ip)
    app = FastAPI()
    install_live(app, approved, client_id, public)
    gate = Lock()
    next_start = 0.0

    @app.get("/api/hosts")
    def hosts() -> list[str]:
        return sorted(approved)

    @app.post("/api/run/{host}")
    def run(host: str) -> dict:
        nonlocal next_start
        if client_id or host not in approved:
            raise HTTPException(403, "Choose an approved demo host.")
        if not gate.acquire(blocking=False):
            raise HTTPException(429, "A live check is running. Try again shortly.")
        try:
            if monotonic() < next_start:
                raise HTTPException(429, "Wait 15 seconds between live checks.")
            next_start = monotonic() + 15
            return diagnose(host, approved_ip=approved[host])
        except ValueError as error:
            raise HTTPException(409, str(error)) from error
        finally:
            gate.release()

    app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "web", html=True))
    return app


app = create_app(
    json.loads(os.environ.get("STACKDOCTOR_DEMO_HOSTS", "{}")) if os.environ.get("STACKDOCTOR_GOOGLE_CLIENT_ID") else {},
    os.environ.get("STACKDOCTOR_GOOGLE_CLIENT_ID", ""),
    public=os.environ.get("STACKDOCTOR_PUBLIC_HOSTS") == "1",
)




