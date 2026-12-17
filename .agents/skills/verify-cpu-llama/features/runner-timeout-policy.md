# Bounded request timeout policy

The resident client timeout is a registered, bounded policy: 300 s for main-study stages (`tile-selection`, `long-pilot`, formal main) and 1200 s for mechanism work (`mechanism-pilot`, formal E2, the E2 memory probe). It comes only from the bound pilot acceptance or formal freeze. There is no command-line override.

## Sub-features

- `timeout-values` accepts only 300 (main) or 1200 (mechanism), bounded to (0, 1200]. Booleans, strings, NaN, infinities and other numbers are rejected.
- `timeout-acceptance` requires a pilot acceptance with `timeout_seconds` and `operational_amendment_sha256` equal to the SHA-256 of `docs/operational-amendment-v1.3.md`.
- `pilot-exact-scope` checks the acceptance against every key in `run_policy.PILOT_SCOPE_KEYS`:
  - stage, schedule hash, expected rows;
  - build manifest, exe and kernel;
  - runner, client, `run_policy_hash` and `session_validation_hash`;
  - `timeout_seconds` and `operational_amendment_sha256`;
  - a `allowed_tile` that is an int, not a bool.

  The runner adds `helper_hashes()` (SHA-256 of the actually imported `run_policy` and `session_validation` modules) to its identity, so a helper edited after review fails the check before execution.
- `timeout-freeze` requires a freeze with `timeout_seconds`, bound role `operational_amendment`, `identity.amendment_hash` and role `run_policy`. `formal_gate.load_freeze` rejects any of these missing or wrong.
- `timeout-no-override` means `run_experiments.py` has no `--timeout` option, and both `BenchmarkClient(...)` call sites pass the resolved `timeout` variable.
- `timeout-identity` means the runner adds `timeout_seconds` and `amendment_hash` to the identity written into every raw row and report.

## How to get to it (user POV)

- Write or review a pilot acceptance and run `scripts/run_experiments.py --stage <stage> --acceptance <file> ...`.
- Generate a freeze with `scripts/freeze_study.py` and load it with `--phase formal --freeze`.
- Try `scripts/run_experiments.py --timeout 5 ...` (refused by argparse).

## Driving it with unittest and the CLI

- **Policy and binding.** `.venv\Scripts\python.exe -X utf8 tests/test_runner_policy.py`. Expect `OK`. The classes `TimeoutPolicy` and `test_runner_cli_cannot_override_and_uses_bound_timeout` cover these sub-features.
- **Pilot scope.** In the same file, the class `PilotAcceptanceScope` covers each missing scope key, a simulated post-review edit of `run_policy.py` or `session_validation.py` (temporary mutated copy) rejected by key name, and the runner AST binding.
- **Freeze gate.** `.venv\Scripts\python.exe -X utf8 tests/test_formal_gate.py`. Expect `OK`. This includes `test_timeout_and_amendment_binding` (13 rejection cases, including helper identity hashes) and `test_post_freeze_run_policy_mutation_rejected_before_execution`.
- **Real CLI refusal.** `.venv\Scripts\python.exe -X utf8 scripts/run_experiments.py --out x --acceptance y --timeout 5`. Expect exit code 2 and `unrecognized arguments: --timeout 5`. Nothing is written, because argparse exits before any file access.

## Gotchas

- Acceptances issued before v1.3 lack the new fields, and they bind the pre-v1.3 runner hash, so the v1.3 runner refuses them by design.
- The 1200 s bound limits waiting only. `request_ms` is measured inside `benchmark_server`. A timeout still fails and invalidates the whole attempt.
