# Test

Run python -m pytest. Stage 1 uses synthetic DNS messages, mocked resolver failures, and mocked sockets. Cases include dual-stack answers, resolver differences, NXDOMAIN, partial and total timeout, and TCP success, timeout, and refusal.

Stage 2 mocks sockets and certificate verification failures. Cases cover expired, mismatched, self-signed and untrusted certificates, HTTP 200/404/503, informational headers, and redirect scope.
Stage 3 uses mocked RIPEstat responses for validation states, partial multi-origin data, cache reuse, IPv6 visibility, missing routes, timeouts and the batch request limit.
Stage 4 exercises the CLI with mocked probes, including DNS and TCP short-circuiting, certificate expiry, HTTP 404/503, advisory RPKI with HTTP 200, and the explicit port 80 check.
Stage 5 verifies replay consistency, static delivery, target rejection, pinned diagnosis dispatch, cooldown and DNS changes before probing. The local browser preview displayed the expired-certificate verdict with expandable TLS evidence and skipped HTTP.
Stage 7 verifies anonymous access rejection, invalid credentials, DNS ownership challenges, address changes, account and target cooldowns and streamed reports with mocks. A separate live CLI check of ashrith31.github.io returned HTTP 200 with partial routing evidence.
Stage 7B covers mixed DNS answers, special-use and transition addresses, port selection, and per-account, hostname and address limits. A local API run with mocked identity reached ashrith31.github.io over verified HTTPS and returned HTTP 200.
