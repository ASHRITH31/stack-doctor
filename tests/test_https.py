import ssl
from unittest.mock import MagicMock, patch

import pytest

from stackdoctor.https import check_https


@pytest.fixture
def transport():
    with patch("stackdoctor.https.socket.socket") as factory, patch(
        "stackdoctor.https.ssl.create_default_context"
    ) as create:
        raw = factory.return_value.__enter__.return_value
        context = create.return_value
        conn = context.wrap_socket.return_value.__enter__.return_value
        conn.getpeercert.return_value = dict(notBefore="start", notAfter="end")
        yield raw, context, conn


@pytest.mark.parametrize("code,outcome", [(10, "expired_certificate"), (62, "hostname_mismatch"),
                                          (18, "self_signed"), (20, "certificate_untrusted")])
def test_certificate_failure_stops_http(transport, code, outcome):
    raw, context, conn = transport
    error = ssl.SSLCertVerificationError("verification failed")
    error.verify_code = code
    error.verify_message = "verification failed"
    context.wrap_socket.side_effect = error
    result = check_https("demo.example", "192.0.2.1")
    raw.connect.assert_called_once_with(("192.0.2.1", 443))
    context.wrap_socket.assert_called_once_with(raw, server_hostname="demo.example")
    assert result["outcome"] == outcome
    assert result["hops"][0]["http"] == "skipped"
    conn.sendall.assert_not_called()


@pytest.mark.parametrize("status,outcome", [(200, "response"), (404, "client_error"), (503, "server_error")])
def test_http_response(transport, status, outcome):
    raw, context, conn = transport
    conn.recv.return_value = f"HTTP/1.1 {status} Example\r\n\r\n".encode()
    result = check_https("demo.example", "192.0.2.1")
    hop = result["hops"][0]
    assert (hop["tls"], hop["status"], result["outcome"]) == ("verified", status, outcome)
    assert set(hop["timings"]) == {"connect_ms", "tls_ms", "first_byte_ms"}


def test_redirects(transport):
    raw, _, conn = transport
    conn.recv.side_effect = [
        b"HTTP/1.1 302 Found\r\nLocation: /login\r\n\r\n",
        b"HTTP/1.1 302 Found\r\nLocation: https://other.example/\r\n\r\n",
    ]
    result = check_https("demo.example", "192.0.2.1")
    assert result["outcome"] == "redirect_outside_origin"
    assert result["hops"][1]["url"] == "https://demo.example/login"
    assert raw.connect.call_count == 2



def test_early_hints_before_final_status(transport):
    _, _, conn = transport
    conn.recv.return_value = b"HTTP/1.1 103 Early Hints\r\n\r\nHTTP/1.1 200 OK\r\n\r\n"
    assert check_https("demo.example", "192.0.2.1")["hops"][0]["status"] == 200
