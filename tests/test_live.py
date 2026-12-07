import json
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from stackdoctor.api import create_app


@pytest.fixture
def client():
    return TestClient(create_app({"demo.example": "1.1.1.1", "other.example": "8.8.8.8"}, "test-client"))


def test_rejects_anonymous_and_legacy_routes(client):
    assert client.post("/api/live/demo.example").status_code == 401
    assert client.post("/api/run/demo.example").status_code == 403
    assert client.post("/api/live/unknown.example").status_code == 403
    with pytest.raises(ValueError):
        create_app({"demo.example": "127.0.0.1"}, "test-client")


def test_bad_token(client):
    with patch("stackdoctor.live.verify_oauth2_token", side_effect=ValueError):
        response = client.post("/api/live/demo.example", headers={"Authorization": "Bearer bad"})
        assert response.status_code == 401


def test_txt_required(client):
    with patch("stackdoctor.live._subject", return_value="test-user"), patch(
        "stackdoctor.live._owns_domain", return_value=False
    ), patch("stackdoctor.live.diagnostic_events") as probe:
        response = client.post("/api/live/demo.example")
        assert response.status_code == 403
        assert "_stackdoctor.demo.example" in response.json()["detail"]
        probe.assert_not_called()


def test_stream_and_limits(client):
    with patch("stackdoctor.live._subject", side_effect=["user1", "user1", "user2"]), patch(
        "stackdoctor.live._owns_domain", return_value=True
    ), patch("stackdoctor.live.diagnostic_events", return_value=[{"stage": "DNS"}, {"report": {}}]) as probe:
        response = client.post("/api/live/demo.example")
        assert [json.loads(line) for line in response.iter_lines()] == [{"stage": "DNS"}, {"report": {}}]
        probe.assert_called_once_with("demo.example", 443, "1.1.1.1")
        assert client.post("/api/live/other.example").status_code == 429
        assert client.post("/api/live/demo.example").status_code == 429


def test_pin_change(client):
    with patch("stackdoctor.live._subject", return_value="user"), patch(
        "stackdoctor.live._owns_domain", return_value=True
    ), patch("stackdoctor.diagnosis.check_dns", return_value={"addresses": ["127.0.0.1"]}), patch(
        "stackdoctor.diagnosis.check_tcp"
    ) as tcp:
        response = client.post("/api/live/demo.example")
        assert "error" in json.loads(response.text.splitlines()[-1])
        tcp.assert_not_called()



@pytest.fixture
def public_client():
    return TestClient(create_app({}, "test-client", public=True))


@pytest.mark.parametrize("address", [
    "127.0.0.1", "10.1.2.3", "169.254.169.254", "100.64.1.2", "224.0.0.1",
    "192.0.2.1", "::1", "fc00::1", "fe80::1", "::ffff:127.0.0.1", "64:ff9b::7f00:1",
    "2002:7f00:1::", "3fff::1",
])
def test_public_mode_rejects_mixed_dns(public_client, address):
    with patch("stackdoctor.live._subject", return_value="user"), patch(
        "stackdoctor.diagnosis.check_dns", return_value={"addresses": ["1.1.1.1", address]}
    ), patch("stackdoctor.diagnosis.check_routing") as routing, patch(
        "stackdoctor.diagnosis.check_tcp"
    ) as tcp:
        response = public_client.post("/api/live/demo.example")
        assert "non-public" in response.text
        routing.assert_not_called()
        tcp.assert_not_called()


def test_public_limits_and_port(public_client):
    dns = dict(addresses=["1.1.1.1"], observations=[], status="healthy")
    tcp = dict(address="1.1.1.1", family="IPv4", port=443, outcome="connected")
    https = dict(hops=[dict(url="https://demo.example/", status=200)], outcome="response")
    assert public_client.post("/api/live/demo.example").status_code == 401
    with patch("stackdoctor.live._subject", side_effect=["a", "a", "a", "b", "b"]), patch(
        "stackdoctor.diagnosis.check_dns", return_value=dns
    ), patch("stackdoctor.diagnosis.check_routing", return_value=[]), patch(
        "stackdoctor.diagnosis.check_tcp", return_value=tcp
    ) as connect, patch("stackdoctor.diagnosis.check_https", return_value=https) as secure:
        assert public_client.post("/api/live/demo.example:8080").status_code == 400
        response = public_client.post("/api/live/demo.example?port=8080")
        events = [json.loads(line) for line in response.iter_lines()]
        assert events[-1]["report"]["verdict"]["status"] == "healthy"
        assert public_client.post("/api/live/other.example").status_code == 429
        assert public_client.post("/api/live/demo.example").status_code == 429
        assert "recently checked" in public_client.post("/api/live/alias.example").text
        connect.assert_called_once_with("1.1.1.1", 443)
        secure.assert_called_once_with("demo.example", "1.1.1.1", 443)
