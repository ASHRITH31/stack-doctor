"""Offline contract checks. The two-process run is opt-in."""

import json
import os
import subprocess
import sys
from datetime import datetime
from unittest.mock import patch
from uuid import UUID

import pytest

from research.client import request_greeting, verify_reply


def test_client_records_one_correlated_exchange(capsys: pytest.CaptureFixture[str]) -> None:
    with patch("research.client.HTTPConnection") as connection:
        response = connection.return_value.getresponse.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = b"Hello, Client"
        response.getheader.side_effect = lambda name: (
            connection.return_value.request.call_args.kwargs["headers"][name]
        )
        request_greeting(12345)
        connection.assert_called_once_with("127.0.0.1", 12345, timeout=3)
        connection.return_value.close.assert_called_once()
    start, end = map(json.loads, capsys.readouterr().out.splitlines())
    assert start["event"] == "request_started"
    assert end["event"] == "response_verified"
    assert start["request_id"] == end["request_id"]
    assert UUID(end["request_id"]).version == 4
    assert end["response_ms"] >= 0
    assert datetime.fromisoformat(end["time_utc"]).tzinfo is not None


@pytest.mark.parametrize("status, echoed_id, body", [
    (500, "expected", b"Hello, Client"),
    (200, None, b"Hello, Client"),
    (200, "different", b"Hello, Client"),
    (200, "expected", b"Unexpected"),
])
def test_rejects_unverified_reply(status: int, echoed_id: str | None, body: bytes) -> None:
    with pytest.raises(ValueError):
        verify_reply("expected", status, echoed_id, body)


@pytest.mark.skipif(os.getenv("STACKDOCTOR_LOOPBACK") != "1", reason="Opt-in local sockets")
def test_two_process_exchange() -> None:
    run = subprocess.run([sys.executable, "-m", "research.client"],
                         capture_output=True, text=True, timeout=20, check=True)
    events = [json.loads(line) for line in run.stdout.splitlines()]
    assert len({event["request_id"] for event in events}) == 1
    # Only assert ordering within each process.
    assert [e["event"] for e in events if e["role"] == "worker"] == [
        "request_received", "reply_prepared", "response_written"
    ]
    assert [e["event"] for e in events if e["role"] == "client"] == [
        "request_started", "response_verified"
    ]
    assert next(e for e in events if "processing_ms" in e)["processing_ms"] >= 0
    assert next(e for e in events if "status" in e)["status"] == 200
