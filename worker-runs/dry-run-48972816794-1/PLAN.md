# Synthetic worker plan — dry-run-48972816794-1

## Objective
Prove one bounded worker cycle without selecting or modifying a real task.

## Scope
- Create exactly one synthetic task for this workflow run.
- Produce auditable plan, diff, test, and report artifacts.
- Open a pull request only after exact-head CI succeeds.

## Explicit exclusions
- No provider keys, credentials, or provider calls.
- No generated-code execution, deployment, or automatic merge.
- No direct push to main.
