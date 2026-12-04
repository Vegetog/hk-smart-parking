# Verification and benchmarks

Use the host development setup in the [README](../README.md), including the MySQL service. Run the following from the repository root.

```sh
uv run pytest -q
uv run python backend/manage.py makemigrations --check --dry-run
uv run python backend/manage.py benchmark_queries --rows 50000
```

The test suite uses a separate MySQL database named `test_hk_parking`. Concurrency cases open independent connections. The ledger benchmark creates a temporary table, seeds a repeatable workload and compares the same latest-50 query before and after indexing by player and timestamp. It records query plans, sample times and result IDs in `docs/evidence/query-benchmark.json` and checks for identical results.

For a running instance, inspect balances and stored operational data with `uv run python scripts/verify_ledger.py` and `uv run python scripts/audit_operations.py`. Generated diagnostic files under `docs/evidence/` are local output.
