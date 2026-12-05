import json
from unittest.mock import patch

from fastapi.testclient import TestClient

from stackdoctor.api import create_app
from stackdoctor.diagnosis import verdict


def test_static_replays():
    client = TestClient(create_app({}))
    assert client.get("/").status_code == 200
    replays = client.get("/replays.json").json()
    assert len(replays) == 11
    for report in replays.values():
        assert report["verdict"] == verdict(report)
    assert client.get("/api/hosts").json() == []
    assert client.post("/api/run/other.example").status_code == 403


def test_pinned_run_and_rate_limit():
    client = TestClient(create_app({"demo.example": "1.1.1.1"}))
    with patch("stackdoctor.api.diagnose", return_value={"ok": True}) as probe:
        assert client.post("/api/run/demo.example").json() == {"ok": True}
        probe.assert_called_once_with("demo.example", approved_ip="1.1.1.1")
        assert client.post("/api/run/demo.example").status_code == 429


def test_changed_dns_stops_before_transport():
    client = TestClient(create_app({"demo.example": "1.1.1.1"}))
    with patch("stackdoctor.diagnosis.check_dns", return_value={"addresses": ["127.0.0.1"]}), patch(
        "stackdoctor.diagnosis.check_routing") as routing, patch("stackdoctor.diagnosis.check_tcp") as tcp:
        assert client.post("/api/run/demo.example").status_code == 409
        routing.assert_not_called()
        tcp.assert_not_called()

