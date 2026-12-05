# Test

Run python -m pytest. Stage 1 uses synthetic DNS messages, mocked resolver failures, and mocked sockets. Cases include dual-stack answers, resolver differences, NXDOMAIN, partial and total timeout, and TCP success, timeout, and refusal.

Stage 2 mocks sockets and certificate verification failures. Cases cover expired, mismatched, self-signed and untrusted certificates, HTTP 200/404/503, informational headers, and redirect scope.
Stage 3 uses mocked RIPEstat responses for validation states, partial multi-origin data, cache reuse, IPv6 visibility, missing routes, timeouts and the batch request limit.
