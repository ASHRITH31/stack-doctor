import json
from unittest.mock import patch

import pytest

from stackdoctor.__main__ import main
from stackdoctor.diagnosis import verdict


@pytest.fixture
def probes():
    with (patch("stackdoctor.diagnosis.check_dns") as dns,
          patch("stackdoctor.diagnosis.check_routing") as routing,
          patch("stackdoctor.diagnosis.check_tcp") as tcp,
          patch("stackdoctor.diagnosis.check_https") as https):
        dns.return_value = dict(status="healthy", mismatch=False, addresses=["192.0.2.1"],
                                observations=[dict(resolver="1.1.1.1", type="A", outcome="answered")])
        routing.return_value = [dict(address="192.0.2.1", status="observed", warnings=[])]
        tcp.return_value = dict(family="IPv4", address="192.0.2.1", port=443, outcome="connected")
        https.return_value = dict(outcome="response",
                                  hops=[dict(url="https://demo.example/", tls="verified", status=200)])
        yield dns, routing, tcp, https


@pytest.mark.parametrize("outcome,status,layer", [
    ("expired_certificate", None, "TLS"), ("client_error", 404, "HTTP"),
    ("server_error", 503, "HTTP"), ("response", 200, None)])
def test_json_verdict(probes, capsys, outcome, status, layer):
    https = probes[-1]
    hop = https.return_value["hops"][0]
    hop.update(status=status, tls="failed" if status is None else "verified")
    https.return_value["outcome"] = outcome
    assert main(["demo.example", "--json"]) == int(layer is not None)
    report = json.loads(capsys.readouterr().out)
    assert report["verdict"] == verdict(report)
    assert report["verdict"]["layer"] == layer
    if status == 404:
        assert "404 for https://demo.example/" in report["verdict"]["explanation"]
    https.assert_called_once_with("demo.example", "192.0.2.1", 443)


def test_advisory_with_success(probes, capsys):
    probes[1].return_value[0]["warnings"] = ["RPKI invalid for AS64500"]
    assert main(["demo.example"]) == 0
    output = capsys.readouterr().out
    assert "DEGRADED" in output and "RPKI invalid" in output and "200" in output


def test_dns_failure_skips_remaining_probes(probes, capsys):
    dns, routing, tcp, https = probes
    dns.return_value.update(status="failed", addresses=[])
    assert main(["demo.example", "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["verdict"]["layer"] == "DNS"
    for probe in (routing, tcp, https):
        probe.assert_not_called()


@pytest.mark.parametrize("outcome", ["timeout", "refused"])
def test_tcp_failure_skips_tls(probes, capsys, outcome):
    probes[2].return_value["outcome"] = outcome
    assert main(["demo.example"]) == 1
    assert outcome in capsys.readouterr().out
    probes[3].assert_not_called()


def test_explicit_port_80(probes):
    assert main(["demo.example", "--port", "80"]) == 0
    probes[2].assert_called_once_with("192.0.2.1", 80)
    probes[3].assert_not_called()

