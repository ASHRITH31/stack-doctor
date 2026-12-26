"""Run a single local HTTP exchange with a separate worker process."""

from http.client import HTTPConnection
from multiprocessing import get_context
from time import perf_counter_ns
from uuid import uuid4

from .events import HOST, elapsed_ms, record
from .worker import serve_once


def verify_reply(request_id: str, status: int, echoed_id: str | None, body: bytes) -> None:
    if status != 200 or echoed_id != request_id or body != b"Hello, Client":
        raise ValueError("Unexpected status, request ID or greeting")


def request_greeting(port: int) -> None:
    request_id = str(uuid4())
    connection = HTTPConnection(HOST, port, timeout=3)
    try:
        record("client", "request_started", request_id)
        started = perf_counter_ns()
        connection.request("GET", "/hello", headers={"X-Request-ID": request_id})
        with connection.getresponse() as response:
            body = response.read(1024)
            duration = elapsed_ms(started)
            verify_reply(request_id, response.status, response.getheader("X-Request-ID"), body)
            record("client", "response_verified", request_id,
                   status=response.status, response_ms=duration)
    finally:
        connection.close()


def main() -> None:
    """Start the worker and wait for readiness without guessing a startup delay."""
    context = get_context("spawn")
    reader, writer = context.Pipe(duplex=False)
    worker = context.Process(target=serve_once, args=(writer,))
    worker.start()
    writer.close()
    try:
        with reader:
            if not reader.poll(10):
                raise TimeoutError("Worker did not announce its local port")
            request_greeting(reader.recv())
    finally:
        worker.join(timeout=2)
        if worker.is_alive():
            worker.terminate()
            worker.join()
    if worker.exitcode != 0:
        raise RuntimeError("Worker exited abnormally")


if __name__ == "__main__":
    main()
