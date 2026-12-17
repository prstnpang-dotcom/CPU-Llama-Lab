# Stale RUNNING attempts and reviewed orphan recovery

If a runner process vanishes, its attempt stays RUNNING. Harness v1.3 refuses to continue until a reviewed orphan observation and a Codex resume permit that binds it are supplied. It then invalidates the attempt explicitly and reruns the whole nominal session.

## Sub-features

- `orphan-refuse` refuses to run: with `--resume` but no `--orphan-record`, a RUNNING attempt stops the runner, and an orphan record without a RUNNING attempt is rejected.
- `orphan-record` requires a record with schema `orphan-observation-v1`, status `ORPHAN_OBSERVED`, matching `out`, `session_id`, `attempt_id` and the current RUNNING report SHA-256. It also requires `observed_absent_utc` (timezone-aware, not in the future), `actual_process_end_utc: null`, a non-empty list of integer `absent_pids` and an `observer`.
- `orphan-permit` checks the resume permit, which binds `status`, `resume_allowed`, `identity_hash`, `freeze_sha256`, `session_id`, `next_attempt` (an int), `previous_attempt_report_hash` and `orphan_record_sha256`.
- `orphan-invalidate` writes `<attempt>/orphan-invalidation.json`, marks the state attempt `INVALIDATED` with `invalidation: orphan`, and leaves the stale report bytes unchanged. The new attempt reruns all warmups and measurements.
- `orphan-cooling` measures formal cooling from the later of the last known end and `observed_absent_utc`. The next attempt's report binds `cooldown_anchor_provenance` (record path and SHA-256), and validation re-reads and checks it (see `session-cooldown-validation.md`).

## How to get to it (user POV)

- An interrupted run leaves `results/<study>/state.json` with a RUNNING attempt, and leaves `evidence/PILOT_RUNNING.lock` behind.
- The operator records the observation, gets Codex review and permit, clears the lock by recorded manual review, and reruns with `--resume --resume-permit <permit> --orphan-record <record>`.

## Driving it with unittest

- **Recovery checks.** `.venv\Scripts\python.exe -X utf8 tests/test_runner_policy.py`. Expect `OK`. The classes `StaleRunning` and `ResumePermit` cover refusal, eleven invalid-record mutations, missing `actual_process_end_utc`, inconsistent states, whole-session permit scope, and rejection of a boolean `next_attempt`.
- **Real-runner orchestrator recovery integration: PENDING (NOT_RUN).** The full run of a resident benchmark, a vanished process, the orphan record, a Codex permit and a whole-session retry under v1.3 has not been driven. It needs the benchmark identity step and Codex authorization. The pre-v1.3 manual equivalent (long-pilot attempt-1 P0, followed by the accepted attempt-2) is recorded in `evidence/recovery/`.

## Gotchas

- `actual_process_end_utc` must be present and null. Never put a detection time there.
- A file's last-write time is only a last observed write, not proof of process lifetime.
- The permit hash check uses the RUNNING report bytes, so do not edit the stale report before issuing the permit.
