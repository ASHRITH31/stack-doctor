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

