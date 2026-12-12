# Test record — dry-run-48972816794-2

- Local worker contract: python -m unittest discover -s tests -p test_worker_dry_run.py.
- Repository CI: the read-only Tests workflow is dispatched against the newly pushed branch and must succeed for its exact head SHA.
- No provider, network, or generated-code test is performed.
