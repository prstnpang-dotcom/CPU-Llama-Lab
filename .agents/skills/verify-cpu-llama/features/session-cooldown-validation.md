# Session cooldown anchor, provenance and validation

Formal sessions need at least 600 s with no benchmark process before the next process starts. v1.3 makes the anchor explicit, bounds it by every known preceding end, binds orphan provenance, and rejects malformed values with ValueError.

## Sub-features

- `cooldown-anchor`: the runner anchor is the later of `state.last_process_end_utc` and every reviewed orphan `observed_absent_utc`. The formal wait loop uses this anchor.
- `cooldown-report`: v1.3 session reports record `cooldown_anchor_utc`, `cooldown_anchor_source` (`last_process_end_utc` or `orphan_observed_absent:<attempt>`), `cooldown_anchor_provenance` (for orphans: record path, record SHA-256, observed time, `actual_process_end_utc: null`), `cooldown_seconds`, `prev_attempt_end_utc` and `prev_session_end_utc`.
- `cooldown-bounds` (in `run_policy.validate_report_cooldown`, used by `session_validation`), each case rejected with ValueError:
  - an anchor that is null while `prev_session_end_utc` or `prev_attempt_end_utc` is known;
  - an anchor earlier than the latest known preceding end;
  - a null anchor on a retry attempt (attempt N > 1, including a first-session orphan restart);
  - a `last_process_end_utc` source that differs from `prev_attempt_end_utc`;
  - an unknown or missing source;
  - an orphan anchor whose provenance is missing, mismatched, or whose record bytes, time, status, `out` or `actual_process_end_utc` disagree;
  - null, NaN, string or boolean `cooldown_seconds`, a mismatch beyond 1e-6 s, or a value below the minimum.
- `cooldown-legacy`: pre-v1.3 reports keep their previous-end semantics, but may not omit or predate a known preceding end. The accepted long-pilot and tile-selection reports still validate.
- `cooldown-formal-analysis`: `analyze_formal.collect` requires a finite `cooldown_seconds` of at least 600 and a parseable `prev_session_end_utc` for sessions 2 and 3, failing closed with ValueError.

## How to get to it (user POV)

- Run a formal study where a later session follows an earlier session or an orphaned attempt. Session validation and the analyzer refuse insufficient, missing, inconsistent or unprovenanced cooling.

## Driving it with unittest

- **Policy and session cooldown.** `.venv\Scripts\python.exe -X utf8 tests/test_runner_policy.py`. Expect `OK` for the classes:
  - `CooldownAnchor`: anchor choice, provenance from state, attempt numbering, cooldown arithmetic.
  - `SessionCooldown`: complete synthetic session reports, including:
    - `test_codex_counterexamples_now_rejected`, which loads `evidence/verification/operational-v1.3-codex-partial-review/adversarial-cooldown.json` verbatim;
    - known-end bounds;
    - legacy gaps;
    - 12 provenance mutations plus an insufficient-cooldown case;
    - first-session orphan restart.
- **Formal analysis.** `.venv\Scripts\python.exe -X utf8 tests/test_formal_analysis.py`. Expect `OK`, including None, NaN and string cooldown cases.

## Gotchas

- Orphan record paths are resolved from the repository root. Validate from the root, as every runner and analyzer command does.
- Inter-study cooling (main study to E2) is not visible to the next study's state. It is documented by the orchestration layer (`evidence/inter-study-cooldown.json`, see `docs/formal-runbook.md`).
