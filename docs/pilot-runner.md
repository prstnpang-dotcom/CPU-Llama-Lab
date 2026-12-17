# Resident runner contract (`scripts/run_experiments.py`)

Status, 2026-12-04: this file describes harness **v1.3 candidate** (operational amendment `docs/operational-amendment-v1.3.md`). The candidate is pending Codex review and is not authorized for execution until Codex issues new acceptances or freezes that bind it. Writing this document is not evidence that any command ran.

## History (kept, not rewritten)

| Harness | Used for | Process model |
|---|---|---|
| Original process-per-condition runner | 8-row `results/pilot-smoke-v1` (negative B11/B00 development observation) | Fresh process, model load and two warmups per condition; not a cross-condition resident runner |
| Pre-v1.3 resident runner (commit 989a21c, snapshot `evidence/harness-snapshots/pre-v1.3`) | `results/tile-selection-v1`; `results/long-pilot-v1` (orphaned attempt-1, accepted attempt-2); `results/mechanism-pilot-v1` | Resident, 300 s client timeout. Mechanism pilot v1 failed on that timeout. |

Those results, permits and reports stay unchanged. The pre-v1.3 runner hash (`8fca612d…`) is bound into each of them.

## What one invocation does

1. **Mode and stages.** Stages: `tile-selection`, `long-pilot`, `mechanism-pilot`, or `--phase formal` with `--freeze`. Formal requires a frozen, independently authorized freeze (`scripts/formal_gate.py`).
2. **Identity and authorization.**
   - Identity binds commit, dirty diff, source snapshot, exe, build manifest, protocol, model, tokenizer, dataset manifest, schedule, acceptance, runner, analysis and client hashes.
   - It also binds the tile (except in tile selection) and, in v1.3, `timeout_seconds` and `amendment_hash`.
   - In v1.3, identity also binds the helper hashes `run_policy_hash` and `session_validation_hash`, computed from the imported modules.
   - A pilot acceptance must match exactly the keys in `run_policy.PILOT_SCOPE_KEYS`: stage, schedule, row count, build manifest, exe, kernel, runner, client, `run_policy_hash`, `session_validation_hash`, `timeout_seconds` and `operational_amendment_sha256`. It must also match the tile. A helper edited after review is therefore rejected before execution.
3. **Timeout policy (v1.3).** The bounded client timeout comes only from the bound acceptance or freeze: 300 s for main-study stages and 1200 s for mechanism and E2 work (`scripts/run_policy.py`). There is no command-line option to change it.
4. **Lock.** One process holds `evidence/PILOT_RUNNING.lock` for the whole invocation.
   - v1.3 writes a JSON lock: schema, PID, process creation time, token, stage and output directory. It is released only by the token owner.
   - An existing lock, whether JSON, legacy (plain PID) or foreign, makes the runner refuse to run. The runner never deletes or takes over a lock; clearing one is a recorded manual review.
5. **Sessions.**
   - Each nominal session runs in a fresh resident `benchmark_server` process, with model load outside the timers.
   - For non-selection stages, each shape/path is warmed twice on the first development article. Every measured request then resets logical KV.
   - Warmups go to `warmups.jsonl`, measurements to `raw.jsonl`, both append-only with fsync.
   - Generated tokens are stored as hashes only.
6. **Completion and failure.** At the end, within-session token equivalence and `scripts/session_validation.py` must pass before the attempt is accepted. On exception, the attempt is marked INVALIDATED with its end time, and the top-level report says `NEEDS_RESUME`.

## Retries and orphans (whole-session only)

- **No partial reuse.** A failed or invalidated nominal session is retried only as a complete new attempt (`<session>-attempt-N+1`, new process, all warmups). Rows are never appended across attempts.
- **Resume permit.** A retry needs `--resume --resume-permit` from Codex that binds status PASS, `resume_allowed`, the identity hash, the freeze hash (null for pilots), the session, `next_attempt`, the previous attempt's report hash and, in v1.3, `orphan_record_sha256` (null unless an orphan was resolved).
- **Orphans (v1.3).** A RUNNING attempt whose process vanished is never resumed, accepted or retried automatically.
  - Without `--orphan-record`, the runner stops.
  - The record must be a reviewed `orphan-observation-v1` naming the output directory, session, attempt, current RUNNING report hash, `observed_absent_utc`, absent PIDs, observer, and `actual_process_end_utc: null`.
  - With a matching record and permit, the runner writes `orphan-invalidation.json` in the attempt directory, marks the attempt INVALIDATED in the state file and leaves the stale report bytes unchanged.
- **Cooling.** Formal cooling (≥600 s) is measured from the later of the last known process end and any reviewed orphan observed-absent time. Reports record `cooldown_anchor_utc`, its source, and `cooldown_seconds`. Validators reject null, non-finite or mismatching values with ValueError.
- **Legacy recovery.** The long-pilot attempt-1 recovery (P0) was a manual, reviewed procedure under the pre-v1.3 runner. Its records are in `evidence/recovery/`.

## Candidate commands after Codex review (not executed)

```powershell
# Fresh mechanism pilot v2 under amendment v1.3, given a new Codex acceptance (path illustrative):
.\.venv\Scripts\python.exe -X utf8 scripts/run_experiments.py --stage mechanism-pilot --schedule evidence/schedules/mechanism-pilot-v1/schedule.jsonl --acceptance docs/reviews/2026-12-04/mechanism-pilot-v2-acceptance.json --tile 32 --out results/mechanism-pilot-v2
.\.venv\Scripts\python.exe -X utf8 scripts/estimate_mechanism_budget.py --raw results/mechanism-pilot-v2/raw.jsonl --schedule evidence/schedules/mechanism-pilot-v1/schedule.jsonl --out results/derived/mechanism-pilot-v2/budget.json
```

Launch timed runs as one hidden, detached process with stdout, stderr and process-identity records, as used for long-pilot attempt-2. Run no compilation, inference or heavy analysis concurrently. Analysis refuses a missing or failed report, or a changed raw digest. Formal analysis uses the runner-produced `accepted_sessions.json`.
