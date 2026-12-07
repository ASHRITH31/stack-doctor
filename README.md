# Stack Doctor

When a site fails to load, which check failed first? Stack Doctor traces a single hostname from DNS to HTTP, shows the observations behind its verdict, and suggests a next step.

[Try the 11 saved scenarios](https://ashrith31.github.io/stack-doctor/). The public demo uses synthetic data and runs entirely in the browser. Use the CLI for live checks from your own network.

## One-minute demo

1. Open **Expired certificate** and expand TLS. The connection reached port 443, but verification failed before HTTP could run.
2. Select **Page missing**, then **Run replay**. HTTP returned 404 for the root path. Check the route and deployment.
3. Run **Invalid route origin**. Expand IP / BGP and HTTP. A route authorization warning can coexist with a successful HTTP response.
4. Finish with **Healthy connection** to compare the same five layers.

## Run locally

From the repository root with Python 3.11 in an activated virtual environment, install dependencies and run the offline tests.

```sh
python -m pip install -r requirements.txt
python -m pytest
python -m uvicorn stackdoctor.api:app
```

Open [the local site](http://127.0.0.1:8000/). In another terminal, replace example.com with a hostname you are authorized to check.

```sh
python -m stackdoctor example.com
python -m stackdoctor example.com --json
python -m stackdoctor example.com --port 80
```

The CLI checks one port per run. It defaults to HTTPS on 443. Port 80 stops at TCP. Other explicitly chosen ports use HTTPS. Exit codes are 0 for healthy or degraded, 1 for a failed check and 2 for invalid input. Live runs query public DNS resolvers and send routing resources to RIPEstat.

## Architecture

```text
CLI or restricted FastAPI endpoint
  |
  +-- DNS (A, AAAA, aliases, TTL)
  +-- RIPEstat (prefix, origins, RPKI, RIS visibility)
  +-- TCP (selected IP and port)
  +-- TLS + HTTP (same IP, original hostname)
  |
  +-- deterministic verdict --> text or JSON

Synthetic observations --> same verdict --> replays.json --> browser
```

A hard failure skips dependent checks. Routing data is advisory. The CLI checks transport on the first resolved address. HTTPS opens a fresh connection to that IP, follows up to three same-origin redirects, and stops timing after the final headers. A result describes one probe location and one path. DNS differences can reflect traffic distribution. Visibility below half of the relevant RIS peers triggers a configurable warning. Confidence describes the rule's interpretation of the evidence.

Stack Doctor is a diagnostic aid, not a replacement for mtr, dig, curl or a full monitoring stack. Traceroute and continuous monitoring are outside this release.

## Deployment

The Pages workflow publishes only `web/` on changes to that directory or its workflow on main. Select GitHub Actions as the Pages source. Regenerate fixtures with `python -m scripts.build_replays` after changing verdict rules and run pytest before committing.

## Authenticated live beta

The Render blueprint enables public hostnames with STACKDOCTOR_PUBLIC_HOSTS=1. Set a Google web client ID and register the service origin. In Live check, sign in and enter one public hostname. Each DNS answer must pass public-address checks before the app selects a single IP for routing and transport. The server restricts HTTPS to port 443 and follows only same-origin redirects. Each account, hostname and selected IP has a 30-second cooldown in the single worker. Restarting the process clears these limits.

### Optional restricted mode

Unset STACKDOCTOR_PUBLIC_HOSTS for the operator-enrolled mode below.

Run the FastAPI app on a single worker. The Render blueprint uses the free plan. Configure these environment variables on the server.

- `STACKDOCTOR_GOOGLE_CLIENT_ID` holds a Google web client ID. Register the exact HTTPS app origin in Google Auth Platform under authorized JavaScript origins.
- `STACKDOCTOR_DEMO_HOSTS` holds a JSON object mapping each enrolled hostname to a single approved public IP. Use only targets you operate. Keep enrollment configuration outside Git.

Open the FastAPI site and choose Live check. Sign in with Google, enter an enrolled hostname and submit. The first attempt returns a TXT challenge. Publish that value at the displayed _stackdoctor name and retry after propagation and the 30-second cooldown. The account-specific proof must remain present for each run. Removing the record revokes access after DNS caches expire.

The API validates the Google ID token and checks ownership before running the probes. DNS must contain the pinned address. The service connects to that address on port 443 and streams progress, then the report. Account and IP cooldowns are local to one server process and reset on restart. GitHub Pages serves the replay interface independently.

