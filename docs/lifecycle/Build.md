# Build

Stage 1 queries A and AAAA on two public recursive resolvers. It retains TTL and ordered CNAME evidence. Differences in TTL alone are expected. TCP receives a selected numeric address and makes one connection, defaulting to port 443.

Stage 2 uses a verified TLS connection to the selected numeric IP with the original hostname for SNI, SAN verification, and HTTP Host. HTTPS starts at / and records each redirect, following up to three within the same origin. DNS timing is recorded separately. HTTPS total time ends after final response headers or an error, and excludes response body transfer.
