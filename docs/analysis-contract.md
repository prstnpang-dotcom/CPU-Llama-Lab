# Schedule and analysis contract (development implementation)

Status: tested on synthetic known effects only; no empirical speed claim. Formal execution and formal analysis remain blocked until a separately implemented, accepted immutable freeze gate exists.

## Schedule

scripts/make_schedule.py reads the frozen article manifest and writes a new, non-overwriting schedule. Pilot uses12 development articles×6 shapes×4 paths×1 session=288 measurements. draft-formal full/reduced produce2160/720 planning rows; neither authorizes execution. Warmup policy is two separate development warmups per shape/path/session, excluded from those counts. Within article/shape/session blocks all4 paths occur. Shuffled blocks use randomized Latin rotations to balance path positions across every4 blocks. Paths are not all run sequentially by variant. Schedule, seed and input-manifest hashes are retained.

## Raw row contract

Required fields: run_id, phase (pilot or synthetic), doc_id, doc_hash, order_index, session_id, L, O, variant, warmup(boolean), status='ok', correctness_status='PASS', request_ms, prefill_ms, decode_ms, generated_count=O, decode_calls=O-1. Required fixed identity: numerical_mode,git_commit,exe_hash,protocol_hash,source_hash,model_hash,dirty_diff_hash,dataset_revision,manifest_hash,tokenizer_hash,threads,tile. Values must be explicit and nonempty; use the hash of an empty diff if clean, not a missing field. Actual code/binary hashes replace synthetic marker strings in real runs. Each measurement identity must be homogeneous; tile is the common selected configuration, including baseline rows where it is not active.

Request timing includes reset/necessary preparation, prefill, decode and greedy, excludes loading/tokenizer/logging; request_ms must be at least prefill_ms+decode_ms. All times use milliseconds. Failed/timeouts are retained in raw; normal estimate generation refuses them rather than silently dropping them. A later failure-summary path must explicitly report exclusions/censoring before any incomplete dataset interpretation.

## Statistical computation

For each shape and B10/B01/B11 relative to B00, calculate per-document/session log ratios, average sessions within article, then articles equally, exponentiate. Bootstrap10000 article draws with seed20261203; retain all observed sessions/conditions within each sampled article. Report95% percentile intervals, per-session estimates, leave-one-session-out sensitivity, and log-latency factorial interaction. A synthetic100ms/80ms input yields1.25; reversed yields0.8. Half article ratios2 and half0.5 give geometric1, not arithmetic1.25. Secondary workload intervals are exploratory/non-simultaneous. Three sessions do not represent all future dates.

Reject duplicate run IDs/conditions, missing pair cells, mixed identity or phase, invalid numeric times, incorrect O-1 accounting, non-PASS correctness, unsupported modes/threads and formal phase. Pilot CLI requires the exact expected schedule and rejects missing entire articles/blocks, extra rows or altered condition fields including document hash and execution order. This schedule check is necessary because a rectangular dataset alone cannot reveal a completely missing article.

```powershell
.\.venv\Scripts\python.exe -X utf8 tests/test_analysis.py
.\.venv\Scripts\python.exe -X utf8 scripts/make_schedule.py --phase pilot --out configs/schedules/new-pilot
.\.venv\Scripts\python.exe -X utf8 scripts/analyze.py --raw results/raw/pilot.jsonl --schedule configs/schedules/pilot-v1/schedule.jsonl --out results/derived/pilot-new
```

Only the tests and stored draft schedules have been executed; the example pilot analysis command needs actual raw measurements. Evidence: evidence/verification/analysis-synthetic-v2. Formal command intentionally fails; do not remove its guard merely to produce a report.

## Pre-pilot strengthening

Pilot CLI also requires a completed run report (default raw-file sibling report.json, or --run-report): status PASS, token_equivalence true, raw SHA256 and row count match, complete identity agrees. Each measurement requires fixed_length=true and token_output_hash; paired four-path hashes must agree. Raw rows are not rewritten after completion. Same-instance warmups must precede timed measurement; the initial benchmark's cold-workspace behavior was corrected before pilot. Latest synthetic evidence: analysis-synthetic-v3 (nine test methods). Mathematical fixture success is not evidence that hardware noise, corpus sampling or timing boundaries are unbiased.
