# Stack Doctor

Use Python 3.11, pytest, a local CLI, and a standalone website backed by FastAPI. Keep network probes separate from the pure, deterministic verdict engine. Tests must work offline. Verify public API documentation before integration.

Hosted probes are restricted to project-controlled demo hosts. Use bounded timeouts, rate limits, and cached public routing lookups. Do not follow off-host redirects. Keep secrets and personal data out of Git.

Propose each stage and wait for approval before editing. Keep lifecycle notes in docs/lifecycle. Run python -m pytest before each commit, show main diffs, and push to origin main. If a push fails on credentials, stop and tell the user. Do not use gh.

After each stage, append the date, request, model, reasoning effort, rationale, outcome, and stage commit hash to docs/evidence/log.md. Ask for model or effort if unavailable.
