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
