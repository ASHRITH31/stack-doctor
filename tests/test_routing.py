import io
import json
from unittest.mock import patch

import pytest

from stackdoctor.routing import _fetch, check_routing


@pytest.fixture
def api():
    _fetch.cache_clear()
    with patch("stackdoctor.routing.urlopen") as request:
        yield request
    _fetch.cache_clear()


def reply(data):
    return io.BytesIO(json.dumps({"status": "ok", "data": data}).encode())


@pytest.mark.parametrize("raw,expected", [("valid", "valid"), ("unknown", "not-found"),
                                          ("invalid_asn", "invalid"), ("invalid_length", "invalid")])
def test_origin_and_visibility(api, raw, expected):
    api.side_effect = [
        reply({"prefix": "2001:db8::/32", "asns": ["64500"]}),
        reply({"holder": "Example AS"}), reply({"status": raw}),
        reply({"visibility": {"v6": {"ris_peers_seeing": 1, "total_ris_peers": 10}},
               "query_time": "2026-12-05T00:00:00"}),
    ]
    with patch("stackdoctor.routing.monotonic", return_value=10):
        row, = check_routing(["2001:db8::1"] * 2)
        assert check_routing(["2001:db8::1"]) == [row]
    assert api.call_count == 4
    assert row["origins"][0] == dict(asn=64500, holder="Example AS", rpki=expected,
                                     validation_status=raw)
    assert row["status"] == "observed"
    assert row["visibility"]["seen"] == 1
    assert len(row["warnings"]) == (2 if expected == "invalid" else 1)


def test_partial_multi_origin(api):
    api.side_effect = [reply({"prefix": "192.0.2.0/24", "asns": [64500, 64501]}),
                       TimeoutError(), reply({"status": "valid"}), reply({"holder": "Other"}),
                       TimeoutError(), reply({"visibility": {"v4": {"total_ris_peers": 0}}})]
    row, = check_routing(["192.0.2.1"])
    assert row["status"] == "partial"
    assert row["visibility"] is None
    assert [origin["rpki"] for origin in row["origins"]] == ["valid", "unavailable"]


def test_no_route_and_failure_are_distinct(api):
    api.side_effect = [reply({"asns": [], "prefix": None}), TimeoutError()]
    rows = check_routing(["192.0.2.1", "192.0.2.2"])
    assert [row["status"] for row in rows] == ["no_route_observed", "unavailable"]


def test_request_budget(api):
    api.side_effect = TimeoutError()
    rows = check_routing([f"192.0.2.{n}" for n in range(40)])
    assert len(rows) == 40
    assert api.call_count == 32

