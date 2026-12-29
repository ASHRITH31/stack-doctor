# Evidence log

## Entry template

- Stage
- Date
- Request
- Model
- Reasoning effort
- Rationale
- Outcome
- Stage commit hash

## Stage 0 · Set up

- Date: 2026-12-04
- Request: Create a public Stack Doctor repository and establish the approved project setup.
- Model: GPT-6.2 Astra
- Reasoning effort: Medium
- Rationale: A separate checkout keeps the project's history independent. The user selected the model and effort.
- Outcome: Public repository created. Python 3.11.9 ran the offline setup test successfully. Setup pushed to main.
- Stage commit hash: bdb37cc06348b26a4cbe272884d9ac21520667e7

## Stage 1 · DNS and TCP

- Date: 2026-12-04
- Request: Implement the approved DNS and TCP probes and offline tests.
- Model: GPT-6.2 Astra
- Reasoning effort: Medium (user selection)
- Rationale: Preserve observations per resolver and address family. Connect to one explicit numeric address to keep the TCP result attributable.
- Outcome: Nine offline tests passed on Windows with Python 3.11.9. The DNS fixture correction is recorded in the Debug lifecycle note.
- Stage commit hash: 68d394e

## Stage 2 · TLS and HTTP

- Date: 2026-12-05
- Request: Continue with the proposed TLS and HTTP checks and deterministic fault tests.
- Model: GPT-6.2 Astra
- Reasoning effort: Medium (user selection)
- Rationale: Use verified TLS and the same socket for HTTP so certificate and response evidence refer to the selected IP. Bound the redirect count, response headers, and run time.
- Outcome: 18 offline tests passed on Python 3.11.9. No live target was probed.
- Stage commit hash: 2370db1

## Stage 3 · IP and routing context

- Date: 2026-12-05
- Request: Build the approved routing layer and verify the RIPEstat API definitions first.
- Model: GPT-6.2 Astra
- Reasoning effort: Medium (user selection)
- Rationale: Preserve each observed origin and report route authorization separately from peer visibility. Cache repeated queries and keep unavailable routing data advisory.
- Outcome: Verified the four endpoint documents. All 25 offline tests passed. Live API responses were not exercised.
- Stage commit hash: ad6fd4a

## Stage 4 · Verdict engine and CLI

- Date: 2026-12-05
- Request: Implement the approved deterministic verdict, CLI, JSON report and offline scenarios.
- Model: GPT-6.2 Astra
- Reasoning effort: Medium (user selection)
- Rationale: Keep the verdict independent of network calls and retain raw observations, endpoint identity, and advisory warnings when a later check fails.
- Outcome: CLI help ran successfully and all 34 offline tests passed on Python 3.11.9. Live probes were not exercised.
- Stage commit hash: 70b73b7

## Stage 5 · Custom website

- Date: 2026-12-05
- Request: Build the approved custom website with saved scenarios, verdicts, layer evidence and restricted live checks.
- Model: GPT-6.2 Astra
- Reasoning effort: Medium (user selection)
- Rationale: Static replay reports work independently of live probes. Operator-configured address pins restrict the hosted endpoint to the intended host and address.
- Outcome: 37 offline tests passed with two dependency deprecation warnings. JavaScript syntax passed. The local preview returned HTTP 200 and the expired certificate replay expanded correctly in the browser. No project-controlled live target has been configured.
- Stage commit hash: c570f42

## Stage 6 · Review and ship

- Date: 2026-12-07
- Request: Review mobile behavior, finish the README and demo script, and deploy the public replay site.
- Model: GPT-6.2 Astra
- Reasoning effort: Medium (user selection)
- Rationale: Use the existing GitHub repository and Pages to serve the static replay files independently of the live backend.
- Outcome: 37 offline tests passed with two dependency deprecation warnings. GitHub Actions verified tests and deployment. Checked the 404 replay locally at 375 pixels and the routing warning on the public site at 390 pixels.
- Stage commit hash: 42a90f0cbb50157a907ff2a128c591baf2131d95

## Stage 7 · Authenticated diagnostics (deployment pending)

- Date: 2026-12-07
- Request: Build the approved authenticated live beta for verified domains.
- Model: GPT-6.2 Astra
- Reasoning effort: Medium (user selection)
- Rationale: Bind a Google account to a DNS TXT proof and an operator-approved IP. Preserve the public replay experience while preparing a separate live service.
- Outcome: 42 offline tests passed with two dependency warnings. A live CLI run against ashrith31.github.io returned HTTP 200 and incomplete routing data. Hosted authentication, domain verification and deployment remain unverified.
- Stage commit hash: 8e4d6b8

## Stage 7B · Public hostname checks (hosting pending)

- Date: 2026-12-07
- Request: Allow signed-in checks of public hostnames over HTTPS with rate limits and live progress.
- Model: GPT-6.2 Astra
- Reasoning effort: Medium (user selection)
- Rationale: Validate all DNS addresses before network probes and limit each account, hostname and selected destination independently.
- Outcome: 56 tests passed with two dependency warnings. Local API verification used mocked identity and live DNS, routing and HTTPS, returning HTTP 200 for ashrith31.github.io. Render and Google sign-in still require hosted verification.
- Stage commit hash: 6a51be4

## Stage 8A · Design

- Date: 2026-12-21 (recorded with implementation)
- Request: Produce homepage and results mockups for first-time visitors.
- Model: Astra (user selection)
- Reasoning effort: Medium (user selection)
- Rationale: Show the purpose immediately and distinguish reachability from incomplete evidence.
- Outcome: Two preview images approved in chat. No repository changes during design.
- Stage commit hash: None for previews. Implementation followed in a2143a8.

## Stage 8B · Frontend

- Date: 2026-12-21
- Request: Implement the approved homepage and results dashboard.
- Model: Astra (user selection)
- Reasoning effort: Medium (user selection)
- Rationale: Reuse existing reports, authentication and transport controls while making saved examples easy to explore.
- Outcome: 56 pytest checks passed with two dependency warnings. Four Node tests passed. Local Edge checks covered 11 replays, 55 layer selections, widths from 320 to 1440 pixels, theme switching, static mode, mocked identity, a simulated streamed report and HTTP 401. No production login was exercised in this stage.
- Stage commit hash: a2143a8

## Stage 8C · Production integration

- Date: 2026-12-21
- Request: Connect the redesigned frontend to the hosted backend and verify Google sign-in and a real hostname check.
- Model: Astra (user selection)
- Reasoning effort: Medium (user selection)
- Rationale: Validate the deployed flow in a returning browser and distinguish incomplete routing evidence from a connectivity failure.
- Outcome: Versioned assets restored missing controls after deployment. Verified the expired-certificate replay and a signed-in live check of www.google.com. DNS, TCP and TLS passed, HTTP returned 200, the prefix originated by AS15169 was visible to 323 of 324 peers, and RPKI was unavailable. The dashboard reported Website reachable with partial routing data. Google sign-in was verified only for the test account.
- Stage commit hash: 5d46f39

## Stage 8D · Quality and public access review

- Date: 2026-12-21
- Request: Check accessibility, responsiveness, sessions, error recovery, all saved scenarios and public access readiness.
- Model: Astra (user selection)
- Reasoning effort: Medium (user selection)
- Rationale: Exercise the actual frontend offline with deterministic identity and transport fixtures, including responses that a hosted proxy can return.
- Outcome: 56 Python tests passed with two dependency warnings. Four Node report tests passed. Edge covered 11 scenarios, 55 layer selections and six viewport widths. Nine automated accessibility scans reported no violations after fixes. Authentication and failures were simulated. The Render deployment and wider Google access were not changed.
- Stage commit hash: 576eb77

## Stage 8E · Release verification

- Date: 2026-12-21
- Request: Deploy the quality fixes, verify production functionality and review public access and service-wide limits on the free plan.
- Model: Astra (user selection)
- Reasoning effort: Medium (user selection)
- Rationale: Verify the deployed controls, session recovery and real HTTPS report separately from the saved scenarios.
- Outcome: Render deployed 39b2980. Verified 11 listed scenarios, the 404 replay, hostname validation and a signed-in www.youtube.com report with all five layers passing. Google remained in Testing. The service has per-account and destination cooldowns but lacks an aggregate concurrency cap.
- Stage commit hash: 39b2980

## Research step 2 · Local client and worker

- Date: 2026-12-26
- Request: Implement a small two-process exchange with correlated observations and tests.
- Model: Astra (user selection)
- Reasoning effort: Medium (user selection)
- Rationale: Use standard-library HTTP on loopback to observe both endpoints independently before introducing a coordinator or Docker.
- Outcome: One local run verified HTTP 200, the echoed request ID and greeting in 9.0174 ms. Reply preparation measured 0.001 ms. These are single observations. Offline pytest passed 61 tests with one opt-in skip and two existing dependency warnings. All six research tests passed with local sockets enabled. Production code and deployment configuration were unchanged.
- Stage commit hash: 926dabd

## Research step 2B · Public research replay

- Date: 2026-12-26
- Request: Incorporate the recorded client and worker exchange into the website.
- Model: Astra (user selection)
- Reasoning effort: Medium (user selection)
- Rationale: Replay the captured observations in the browser so visitors can inspect one exchange without executing local experiments on the server.
- Outcome: 61 offline Python tests passed with one opt-in skip and two dependency warnings. Four Node tests passed. Edge checked six widths, the timeline, dark mode, navigation, existing reports and accessibility with no automated findings. Verified the published GitHub Pages replay through response verification at 390 px. Render still served the previous version. No server or deployment configuration changes.
- Stage commit hash: 5074a56

## Research step 2B · Local run instructions

- Date: 2026-12-26
- Request: Continue the Research Lab development and summarize the developments.
- Model: Astra (user selection)
- Reasoning effort: Medium (user selection)
- Rationale: Add a direct way for a visitor to reproduce the local experiment and inspect their own request ID and timings.
- Outcome: Added a copyable Python command and tested its interaction. Browser checks passed at six widths with no automated accessibility findings. Node report tests passed. Python suite passed 61 tests with one opt-in skip and two dependency warnings.
- Stage commit hash: f0a3f1a

## Research step 2B · Published script cache refresh

- Date: 2026-12-26
- Request: Continue Step 2B and list the developments.
- Model: Astra (user selection)
- Reasoning effort: Medium (user selection)
- Rationale: Ensure visitors who previously opened the Research Lab load the updated copy-command handler.
- Outcome: Bumped the lab script cache tag. Rechecked the published page and confirmed its v2 tag and run instructions. Python suite passed 61 tests with one opt-in skip and two dependency warnings. Browser suite passed with no automated accessibility findings.
- Stage commit hash: 1095eed
