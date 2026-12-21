# Build

Stage 1 queries A and AAAA on two public recursive resolvers. It retains TTL and ordered CNAME evidence. Differences in TTL alone are expected. TCP receives a selected numeric address and makes one connection, defaulting to port 443.

Stage 2 uses a verified TLS connection to the selected numeric IP with the original hostname for SNI, SAN verification, and HTTP Host. HTTPS starts at / and records each redirect, following up to three within the same origin. DNS timing is recorded separately. HTTPS total time ends after final response headers or an error, and excludes response body transfer.

Stage 3 uses RIPEstat [Network Info](https://stat.ripe.net/docs/data-api/api-endpoints/network-info), [AS Overview](https://stat.ripe.net/docs/data-api/api-endpoints/as-overview), [RPKI Validation](https://stat.ripe.net/docs/data-api/api-endpoints/rpki-validation) and [Routing Status](https://stat.ripe.net/docs/data-api/api-endpoints/routing-status). Checked 2026-12-05.

Each distinct resolved address gets an advisory result. The default low-visibility threshold is below half of the full-table RIS peers for the matching address family. This configurable heuristic describes collector observations. Network Info uses snapshots. Cache successful queries in five-minute windows. Each batch allows up to 32 distinct queries and stops starting queries after 15 seconds.

Stage 4 connects DNS, routing context for all addresses, and transport checks against the first address in DNS result order. TCP checks one requested port, defaulting to 443. HTTPS opens a fresh verified connection to that same numeric address. Port 80 checks TCP only. The report keeps raw evidence and a deterministic verdict. A later confirmed failure takes precedence over an earlier advisory. CLI exit codes are 0 for healthy or degraded, 1 for a failed check, and 2 for invalid input.

Run python -m stackdoctor HOST or python -m stackdoctor HOST --json from the checkout.

Stage 5 serves a custom static frontend from web/ and the FastAPI app. Run python -m uvicorn stackdoctor.api:app locally. Use python -m scripts.build_replays to regenerate saved synthetic reports after verdict changes.

Live targets are operator-configured hostname-to-public-IP pairs in the STACKDOCTOR_DEMO_HOSTS JSON environment variable. The default list is empty. A run requires DNS to include the configured pin and limits transport to that IP on 443. Use one server process for the shared concurrency gate and 15-second cooldown. Live runs display a pending message until the completed report arrives.
Stage 7 adds an authenticated FastAPI interface for enrolled hostnames. An account-specific DNS TXT record proves control. Server pins constrain transport. The browser receives newline-delimited progress events and the final verdict.
Stage 7B enables signed-in public hostname checks on the FastAPI service. Validate the entire DNS answer set, pin one address and use port 443. Retain the earlier enrolled mode as the default when the explicit public flag is absent.

## Stage 8A and 8B · Homepage and results

The approved desktop mockups informed the responsive homepage, Playground and results view.
The static GitHub Pages site links to the hosted service for live checks. FastAPI serves
the same files with sign-in and streamed checks. Only the theme is stored locally.
The dashboard labels a successful HTTPS response as reachable when missing routing
observations are the only concern. Explicit warnings and failed checks retain priority.
The map illustrates the product and does not represent measured routes. The interface
does not assume the server's region. API and CLI verdicts are unchanged.
