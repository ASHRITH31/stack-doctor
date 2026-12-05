# Build

Stage 1 queries A and AAAA on two public recursive resolvers. It retains TTL and ordered CNAME evidence. Differences in TTL alone are expected. TCP receives a selected numeric address and makes one connection, defaulting to port 443.

Stage 2 uses a verified TLS connection to the selected numeric IP with the original hostname for SNI, SAN verification, and HTTP Host. HTTPS starts at / and records each redirect, following up to three within the same origin. DNS timing is recorded separately. HTTPS total time ends after final response headers or an error, and excludes response body transfer.

Stage 3 uses RIPEstat [Network Info](https://stat.ripe.net/docs/data-api/api-endpoints/network-info), [AS Overview](https://stat.ripe.net/docs/data-api/api-endpoints/as-overview), [RPKI Validation](https://stat.ripe.net/docs/data-api/api-endpoints/rpki-validation) and [Routing Status](https://stat.ripe.net/docs/data-api/api-endpoints/routing-status). Checked 2026-12-05.

Each distinct resolved address gets an advisory result. The default low-visibility threshold is below half of the full-table RIS peers for the matching address family. This configurable heuristic describes collector observations. Network Info uses snapshots. Cache successful queries in five-minute windows. Each batch allows up to 32 distinct queries and stops starting queries after 15 seconds.
