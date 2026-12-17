# W/K static and harness review — 2026-12-04

Reviewed implementation preserves k-order for every output; tiled kernel blocks token/output axes, not numerical mode. B00 already reuses buffers between layers, and W additionally persists nine activation/projection buffers across calls. Scores/probabilities/kernel scratch/pointer lists remain allocated. Instrumented evidence reports only 126 fewer decode new/new[] calls out of 12660 for cold-prefill+15decode; it is not a warm-request count, OS allocation count or performance gain. K adds scratch allocations. No zero-allocation claim accepted.

Benchmark now warms the same Model twice, then times reset/preparation/prefill/greedy/O-1 decode, excluding load/logging. Warmup first duration contains inference plus initialization, not isolated workspace initialization. Instrumentation links only allocation_probe, not benchmark.

Runner reviewed with corrections: project-wide lock, matching independent acceptance/executable/build hashes, numerical mode, model preflight, development-only schedule, prefix hashes, complete four-variant groups, resumable identity/condition checks, immutable failure rows and latest RUNNING/FAIL/PASS lifecycle. Raw token IDs are not written; only hashes; errors omit token-bearing command strings. Per-row correctness refers to prior acceptance; four-path token equivalence remains PENDING until run summary passes. Analysis requires matching PASS summary/raw hash and complete expected schedule.

Independent synthetic analysis: 9 methods passed, including geometric mean/reverse, article bootstrap/session sensitivity, malformed/missing/mixed data, schedule identity and run-report gate. This is software validation, not empirical speed evidence.

Release and ASan build core/variant-test source hashes match (variants-build-comparison.json). Independent ASan full12-combination test is in progress with fixed900s timeout; no pilot permission issued until final status is recorded.

Independent ASan12 combinations completed exit0, all PASS, no sanitizer stderr; executable hash09915b5f09d2cc8302ed328ffe7e12e9cac5685fabeaceb6f8496940197508e5 unchanged. Pilot acceptance issued only for bounded8-row development smoke; no formal permission. Reviewer CPU tasks ended.
