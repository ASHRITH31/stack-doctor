# Test

Run python -m pytest. Stage 1 uses synthetic DNS messages, mocked resolver failures, and mocked sockets. Cases include dual-stack answers, resolver differences, NXDOMAIN, partial and total timeout, and TCP success, timeout, and refusal.

Stage 2 mocks sockets and certificate verification failures. Cases cover expired, mismatched, self-signed and untrusted certificates, HTTP 200/404/503, informational headers, and redirect scope.
Stage 3 uses mocked RIPEstat responses for validation states, partial multi-origin data, cache reuse, IPv6 visibility, missing routes, timeouts and the batch request limit.
Stage 4 exercises the CLI with mocked probes, including DNS and TCP short-circuiting, certificate expiry, HTTP 404/503, advisory RPKI with HTTP 200, and the explicit port 80 check.
Stage 5 verifies replay consistency, static delivery, target rejection, pinned diagnosis dispatch, cooldown and DNS changes before probing. The local browser preview displayed the expired-certificate verdict with expandable TLS evidence and skipped HTTP.
Stage 7 verifies anonymous access rejection, invalid credentials, DNS ownership challenges, address changes, account and target cooldowns and streamed reports with mocks. A separate live CLI check of ashrith31.github.io returned HTTP 200 with partial routing evidence.
Stage 7B covers mixed DNS answers, special-use and transition addresses, port selection, and per-account, hostname and address limits. A local API run with mocked identity reached ashrith31.github.io over verified HTTPS and returned HTTP 200.

## Stage 8B · Browser and presentation checks

Run the existing Python suite and `node --test tests/report.test.cjs`. The latter
checks layer priority, skipped checks and the distinction between partial routing
observations and an actual warning. To review the UI, serve the app locally and
open the Playground. Select each layer in each saved report and check the evidence.
Check narrow screens, dark mode, keyboard entry and modal dismissal. Use mocked
Google sign-in and streamed responses for local UI checks. Production sign-in and
deployment verification remain separate.

## Stage 8D · Offline browser checks

Use Node 22 or newer and an installed Edge browser. From the repository root,
install the optional tools once and run these commands in PowerShell.

```powershell
npm.cmd install --prefix .venv/ui-check --ignore-scripts --no-audit --no-fund playwright-core@1.66.1 axe-core@4.14.1
$env:NODE_PATH = (Resolve-Path .venv/ui-check/node_modules).Path
node tests/browser.cjs
node --test tests/report.test.cjs
.venv/tools/python.exe -m pytest -q
```

The browser script serves local files through Playwright request interception.
It substitutes Google sign-in and the API with fixtures, blocks other page requests
and does not require a running server. The browser suite is separate from pytest.
It exercises every replay and layer, light and dark views, keyboard controls,
mobile evidence focus, sign-out, HTTP 401/429/503, aborted and malformed streams,
a simulated timeout, navigation during a check and the static replay page.
The overflow checks use 320, 390, 768, 850, 1024 and 1440 CSS pixels.

## Research step 2 · Client and worker

Run python -m pytest for offline checks using a mock HTTP connection.
The client rejects a wrong status, missing or mismatched ID, or wrong body.
To include the real loopback test in PowerShell, run the following from
the repository root with the project Python environment active.

~~~powershell
$env:STACKDOCTOR_LOOPBACK = "1"
try { python -m pytest research/tests } finally { Remove-Item Env:STACKDOCTOR_LOOPBACK }
~~~

The loopback test checks the shared ID and each process's own event order.
It makes no timing threshold or global log ordering assumption.
