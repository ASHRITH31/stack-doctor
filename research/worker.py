"""Single-request HTTP worker on an OS-assigned loopback port."""

from http.server import BaseHTTPRequestHandler, HTTPServer
from multiprocessing.connection import Connection
from time import perf_counter_ns
from uuid import UUID

from .events import HOST, elapsed_ms, record


class HelloHandler(BaseHTTPRequestHandler):
    timeout = 3

    def log_message(self, format: str, *args: object) -> None:
        # Avoid logging raw request lines and peer addresses.
        pass

    def do_GET(self) -> None:
        if self.path != "/hello":
            self.send_error(404)
            return
        try:
            request_id = str(UUID(self.headers.get("X-Request-ID", "")))
        except ValueError:
            self.send_error(400)
            return

        record("worker", "request_received", request_id)
        started = perf_counter_ns()
        body = b"Hello, Client"
        record("worker", "reply_prepared", request_id, processing_ms=elapsed_ms(started))

        self.send_response(200)
        self.send_header("X-Request-ID", request_id)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(body)
        record("worker", "response_written", request_id)


def serve_once(ready: Connection) -> None:
    """Share only the bound port with the client before accepting one connection."""
    with HTTPServer((HOST, 0), HelloHandler) as server:
        server.timeout = 5
        with ready:
            ready.send(server.server_port)
        server.handle_request()
