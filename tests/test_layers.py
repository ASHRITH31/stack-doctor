from unittest.mock import MagicMock, patch

import dns.exception
import dns.message
import dns.resolver
import dns.rrset
import pytest

from stackdoctor.layers import check_dns, check_tcp


@pytest.fixture
def resolvers():
    with patch("stackdoctor.layers.dns.resolver.Resolver") as factory:
        servers = [MagicMock(), MagicMock()]
        factory.side_effect = servers
        yield servers


def reply(kind="A", value=None, ttl=60):
    name = "demo.example."
    query = dns.message.make_query(name, kind)
    response = dns.message.make_response(query)
    if value:
        response.answer.append(dns.rrset.from_text(name, ttl, "IN", "CNAME", "edge.example."))
        response.answer.append(dns.rrset.from_text("edge.example.", ttl, "IN", kind, value))
    response = dns.message.from_wire(response.to_wire())
    return dns.resolver.Answer(query.question[0].name, query.question[0].rdtype, 1, response)


@pytest.mark.parametrize("second_ip,mismatch", [("192.0.2.1", False), ("192.0.2.2", True)])
def test_resolver_comparison(resolvers, second_ip, mismatch):
    for server, ip, ttl in zip(resolvers, ["192.0.2.1", second_ip], [60, 30]):
        server.resolve.side_effect = [reply(value=ip, ttl=ttl), reply("AAAA", "2001:db8::1")]
    result = check_dns("demo.example")
    assert result["mismatch"] is mismatch
    assert result["status"] == ("degraded" if mismatch else "healthy")
    assert result["observations"][2]["cnames"] == [("demo.example.", "edge.example.", 30)]
    assert result["observations"][0]["ttl"] == 60
    assert "2001:db8::1" in result["addresses"]


@pytest.mark.parametrize("error,outcome", [(dns.resolver.NXDOMAIN, "nxdomain"),
                                          (dns.exception.Timeout, "timeout")])
def test_dns_failure(resolvers, error, outcome):
    for server in resolvers:
        server.resolve.side_effect = error
    result = check_dns("demo.example")
    assert result["status"] == "failed"
    assert {row["outcome"] for row in result["observations"]} == {outcome}


def test_partial_timeout(resolvers):
    resolvers[0].resolve.side_effect = [reply(value="192.0.2.1"), reply("AAAA")]
    resolvers[1].resolve.side_effect = dns.exception.Timeout
    result = check_dns("demo.example")
    assert (result["status"], result["mismatch"]) == ("degraded", False)


@pytest.mark.parametrize("error,outcome", [(None, "connected"), (TimeoutError, "timeout"),
                                          (ConnectionRefusedError, "refused")])
def test_tcp_result(error, outcome):
    with patch("stackdoctor.layers.socket.socket") as factory:
        conn = factory.return_value.__enter__.return_value
        conn.connect.side_effect = error
        result = check_tcp("2001:db8::1")
        conn.connect.assert_called_once_with(("2001:db8::1", 443))
        conn.settimeout.assert_called_once_with(3.0)
    assert (result["family"], result["outcome"]) == ("IPv6", outcome)
    assert result["elapsed_ms"] >= 0


