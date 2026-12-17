# Operational amendment v1.3 — pre-formal-result, proposed

Date: 2026-12-04 (Asia/Shanghai). Status: **PROPOSED; pending independent Codex review.** It authorizes nothing by existing. Only a Codex review file that binds this document's exact SHA-256 can approve it, and only new Codex-issued pilot acceptances or formal freeze authorizations can permit execution. No formal performance output exists. Formal timing has not started, and no formal performance data informed this document.

Protocol v1.1 (`docs/protocol-v1.1.md`) and the development-selection plan v1.2 (`docs/development-selection-v1.2.md`) are not edited. Existing pilot permits, acceptances, schedules and results are not edited or reused for new execution.

## 1. Trigger: development evidence only

The mechanism (E2) development pilot `results/mechanism-pilot-v1` failed and was invalidated, and it is not retried.
- **What ran.** Four warmups succeeded: A L32/O32 at 100.52 s and 101.15 s, and B00 L32/O32 at 3.70 s and 3.64 s.
- **What failed.** The first A L128/O32 warmup hit the 300 s client timeout (`TimeoutError`, 300.031 s wall). The runner invalidated the attempt at 2026-12-03T22:31:25.861486Z. No measured row exists.
- **Evidence.** `evidence/launches/mechanism-pilot-v1/failure-diagnostic.json` and the unchanged mechanism-pilot-v1 files.
- **Retained.** The original 300 s timeout, the failure and the invalidated attempt all remain part of the record.

### Why A is slow (`src/benchmark_server.cpp`, `src/model.cpp`)

- **How A runs.** Variant A is the registered no-cache mechanism path. It calls the independent `Model::forward_full` once per output token, on the full prefix (O calls of lengths L..L+O−1). `forward_full` applies per-token GEMVs in every layer with no batched weight reuse, and projects vocabulary logits only at the last position.
- **Cost model.** A first-order multiply-accumulate (MAC) count of that path gives a ratio of 3.056 between A L128/O32 and A L32/O32. Attention is about 0.8% of MACs at L32 and 2.3% at L128.
- **Prediction.** Scaling the two measured A L32/O32 requests by that ratio predicts about 307–309 s per A L128/O32 request.
- **Conclusion.** This supports an expected-cost explanation for the timeout: the request is expected to exceed 300 s. It does **not** establish whether or when the request would have completed, and a hang is neither shown nor excluded.

Under the original 300 s timeout, every E2 A L128/O32 request would be expected to fail. E2 as registered therefore cannot execute without an operational change.

## 2. What stays exactly as registered

- **Model and computation.** Model, weights, tokenizer, dataset manifests and article selection. Numerical mode `fp32-storage-fp64-linear-v1`. Kernel `decode-fallback-v2`, tile 32. All numerical tolerances. The C++ sources and the inference binary (build commit 989a21c, `benchmark_server.exe` 0debf506…, build manifest 099f61fc…). No rebuild.
- **Variant definitions.** The A path stays the independent full-prefix recomputation; it is not optimized, batched or replaced.
- **Implementation confound, disclosed before any E2 measurement.** A uses per-token projections inside `forward_full` for every recomputed prefix, while B00 uses batched layer-major prefill plus cached decode. E2 is therefore reported as an end-to-end comparison of these two implemented strategies, not as an isolated causal KV-cache speedup. Adding a batched no-cache variant would change the registered design and is not proposed.
- **Main study (E1).** Full design with 2160 requests, as selected by the independently reviewed budget (`docs/reviews/2026-12-04/long-pilot-budget-review.json`). Same matrix, schedules generator, randomization, blocking, paired estimator, bootstrap, endpoints and interaction contrast. Request timeout **300 s** for all four paths. The longest accepted long-pilot request was 43.5 s.
- **Mechanism study (E2).** The original 72 requests: the first 6 formal articles by (doc_hash, id), L32/128, O32, A/B00, three sessions. Same endpoint descriptor, warmup policy and analysis. The E2 budget is still computed only by the unchanged `scripts/estimate_mechanism_budget.py` from a complete accepted mechanism pilot. No scope reduction and no invented duration.
- **Session discipline.** Session, warmup and cooling policy: three nominal sessions, two warmups per shape/path, at least 600 s with no benchmark process between sessions and before the separate E2 study, whole-session restart only. Timeout censoring keeps its meaning: a timeout fails and invalidates the whole attempt, and all records are kept.

## 3. Proposed operational changes

1. **Mechanism-only bounded request timeout of 1200 s.**
   - **Scope.** Every request (warmup and measured) of the mechanism pilot, of formal E2, and of the E2 fresh-process memory probe. The timeout applies to the whole study, never per variant, so A and B00 within E2 share one censoring bound and there is no differential censoring between them.
   - **Rationale.** 1200 s is about 3.9× the model-predicted A L128/O32 cost.
   - **What it is not.** A request bound, not a target; it does not change `request_ms`, which the server measures internally. A request that exceeds 1200 s still fails and invalidates its attempt.
   - **Main-study timeout.** Stays 300 s.
   - **No free choice.** The runner accepts only these two registered values: 300 for main and 1200 for mechanism, bounded to (0, 1200]. It has no command-line override. The value comes only from the bound pilot acceptance (`timeout_seconds` plus `operational_amendment_sha256`) or from the formal freeze (`timeout_seconds` plus the amendment role and `identity.amendment_hash`), and it enters every raw row's identity.
2. **One fresh mechanism pilot v2 after approval.**
   - **Shape.** A complete 8 warmups + 8 measurements in a new output directory (`results/mechanism-pilot-v2`), using the unchanged eight-row schedule bytes (`evidence/schedules/mechanism-pilot-v1/schedule.jsonl`, e40ebf4c…), tile 32, under a new Codex acceptance that binds the v1.3 harness hashes, `timeout_seconds: 1200` and this amendment's hash.
   - **No reuse.** It does not resume `results/mechanism-pilot-v1`, does not reuse that identity, and never appends or stitches old rows.
   - **If v2 fails** (any timeout, failure or invalidation): stop and review. There are no escalating timeouts and no repeated attempts.
3. **Harness hardening (runner v1.3), no change to the timed path.**
   - **Orphan recovery.** A RUNNING attempt left by a vanished process is never silently resumed, accepted or retried. Resuming requires a reviewed `orphan-observation-v1` record (`actual_process_end_utc: null`) whose SHA-256 the resume permit binds, along with the previous report hash. The stale report bytes stay unchanged.
   - **Cooling anchor.** Cooling is measured from the later of the last known process end and the reviewed observed-absent time. The observed-absent time is never earlier than the unknown real exit, so this is conservative.
   - **Cooldown validation.** Null, non-finite or mismatching cooldown values are rejected with a ValueError.
   - **Lock.** The run lock is JSON (PID, process creation time, token, stage, output). It is released only by its owner and never removed automatically. A legacy or foreign lock may be cleared only manually after a recorded review.
   - **Invariance.** The `warm()` function and the measured-request loop are AST-identical to the pre-patch harness. The client `scripts/persistent_benchmark.py` is unchanged. Harness revisions are identified separately from the binary build commit; see `evidence/harness-snapshots/pre-v1.3`.

## 4. Pre-result discipline (experimental-design checklist)

- **Before outcomes.** The decision precedes every formal outcome and every E2 measurement. It uses only failed-pilot lifecycle facts and an implementation cost model, not any comparison between variants.
- **Unit and design unchanged.** The experimental unit (article), the replication level, the blocking (session) and the randomized, position-balanced paired blocks are unchanged. There is no outcome-dependent change to matrix, articles, shapes or tolerances, and no significance-driven expansion.
- **Not a choice among results.** The censoring bound is set at the study level and is identical for both E2 arms. Nothing in the amendment chooses among observed results.
- **Stopping rule fixed in advance.** One fresh pilot. On failure, stop for review.
- **Disclosed deviation.** The formal main study will run under harness v1.3, while its budget pilot ran under the pre-patch harness. The measured-request path and the client are invariant (AST and hash checks), and the budget identity checked by the formal gate covers exe, build manifest and dataset manifest. The deviation is reported, not hidden.

## 5. Binding into future artifacts

- **Freezes.** Future main and mechanism freezes must bind this document's SHA-256: the bound role `operational_amendment`, `identity.amendment_hash` and `operational_amendment_sha256`. They must also bind `scripts/run_policy.py` (role `run_policy`) and `timeout_seconds` (300 main, 1200 mechanism). `scripts/formal_gate.py` rejects any freeze missing these or carrying another timeout.
- **Helper hashes.** Freezes also bind `identity.run_policy_hash` and `identity.session_validation_hash`. The gate cross-checks them against the `run_policy` and `session_validation` roles and against the imported `run_policy` module.
- **Pilot acceptances.** New pilot acceptances must bind the exact scope that `scripts/run_policy.py` `PILOT_SCOPE_KEYS` checks:
  - stage, schedule hash, expected rows;
  - build manifest, exe and kernel;
  - runner, client, `run_policy_hash` and `session_validation_hash`;
  - `timeout_seconds` and `operational_amendment_sha256`;
  - `allowed_tile`.

  The runner places the helper hashes in every identity, so a helper edited after review is rejected before any execution.
- **Cooldown acceptance.** A v1.3 session report's `cooldown_anchor_utc` may never be null or earlier than a known preceding end (previous accepted nominal session or last known process end). A retry attempt (attempt N > 1) must carry an anchor. An anchor later than every known end must be a reviewed orphan observation whose record path and SHA-256 are bound in `cooldown_anchor_provenance` and verified at validation. Legacy reports may not omit or predate a known preceding end either.
- **Authority.** Only Codex may issue these authorizations. The executor issues none.
