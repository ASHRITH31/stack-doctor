"""Verified HTTPS diagnostics using one selected IP throughout a run."""

import http.client
import io
import ipaddress
import socket
import ssl
import time
from urllib.parse import urljoin, urlsplit

from .layers import normalize_hostname


class _HeaderBytes:
    def __init__(self, data: bytes):
        self.data = data

    def makefile(self, mode: str) -> io.BytesIO:
        return io.BytesIO(self.data)


def _remaining(deadline: float) -> float:
    seconds = deadline - time.monotonic()
    if seconds <= 0:
        raise TimeoutError("Diagnosis deadline reached")
    return min(seconds, 3.0)


def _headers(connection: ssl.SSLSocket, deadline: float, timing: dict, sent: float):
    data = bytearray()
    received = 0
    while True:
        end = data.find(b"\r\n\r\n")
        if end >= 0:
            block = bytes(data[:end + 4])
            del data[:end + 4]
            fields = block.split(b"\r\n", 1)[0].split()
            if len(fields) >= 2 and fields[0].startswith(b"HTTP/") and fields[1].isdigit():
                if 100 <= int(fields[1]) < 200 and fields[1] != b"101":
                    continue
            response = http.client.HTTPResponse(_HeaderBytes(block))
            response.begin()
            return response
        connection.settimeout(_remaining(deadline))
        chunk = connection.recv(4096)
        if not chunk:
            raise http.client.RemoteDisconnected("Incomplete response headers")
        if not data:
            timing.setdefault("first_byte_ms", round((time.monotonic() - sent) * 1000, 2))
        data.extend(chunk)
        received += len(chunk)
        if received > 65536:
            raise http.client.HTTPException("Response headers exceeded limit")


def check_https(hostname: str, address: str, port: int = 443) -> dict:
    """Check TLS and request /; follow up to three same-origin HTTPS redirects."""
    name = normalize_hostname(hostname)
    ip = ipaddress.ip_address(address)
    if not 1 <= port <= 65535:
        raise ValueError("Invalid port")
    authority = name if port == 443 else f"{name}:{port}"
    url = f"https://{authority}/"
    result = dict(hostname=name, address=str(ip), port=port, hops=[])
    context = ssl.create_default_context()
    context.hostname_checks_common_name = False
    start = time.monotonic()
    deadline = start + 12
    for index in range(4):
        timing = {}
        hop = dict(url=url, timings=timing, tls="skipped", http="skipped")
        result["hops"].append(hop)
        phase = "tcp"
        try:
            with socket.socket(socket.AF_INET6 if ip.version == 6 else socket.AF_INET,
                               socket.SOCK_STREAM) as raw:
                raw.settimeout(_remaining(deadline))
                before = time.monotonic()
                raw.connect((str(ip), port))
                connected = time.monotonic()
                timing["connect_ms"] = round((connected - before) * 1000, 2)
                phase = "tls"
                raw.settimeout(_remaining(deadline))
                with context.wrap_socket(raw, server_hostname=name) as conn:
                    timing["tls_ms"] = round((time.monotonic() - connected) * 1000, 2)
                    cert = conn.getpeercert()
                    hop.update(tls="verified", protocol=conn.version(), valid_from=cert["notBefore"],
                               expires=cert["notAfter"], san=cert.get("subjectAltName", ()))
                    phase = "http"
                    parts = urlsplit(url)
                    path = parts.path or "/"
                    if parts.query:
                        path += "?" + parts.query
                    request = f"GET {path} HTTP/1.1\r\nHost: {authority}\r\nConnection: close\r\n\r\n"
                    conn.settimeout(_remaining(deadline))
                    sent = time.monotonic()
                    conn.sendall(request.encode("ascii"))
                    with _headers(conn, deadline, timing, sent) as response:
                        status = response.status
                        location = response.getheader("Location")
                    hop.update(http="responded", status=status)
            if status not in (301, 302, 303, 307, 308) or not location:
                result["outcome"] = "server_error" if status >= 500 else "client_error" if status >= 400 else "response"
                break
            hop["location"] = location
            if any(ord(char) <= 32 or ord(char) >= 127 for char in location):
                raise ValueError("Invalid redirect location")
            url = urljoin(url, location)
            target = urlsplit(url)
            if (target.scheme != "https" or target.hostname != name or target.username is not None
                    or (target.port if target.port is not None else 443) != port):
                result["outcome"] = "redirect_outside_origin"
                break
            if index == 3:
                result["outcome"] = "redirect_limit"
        except ssl.SSLCertVerificationError as error:
            hop.update(tls="failed", verification_code=error.verify_code, detail=error.verify_message)
            result["outcome"] = {10: "expired_certificate", 62: "hostname_mismatch",
                                 18: "self_signed", 19: "self_signed_chain"}.get(
                                     error.verify_code, "certificate_untrusted")
            break
        except (OSError, http.client.HTTPException, ValueError) as error:
            hop[phase] = "failed"
            hop["detail"] = str(error)
            result["outcome"] = f"{phase}_timeout" if isinstance(error, TimeoutError) else f"{phase}_error"
            break
    result["total_ms"] = round((time.monotonic() - start) * 1000, 2)
    return result

