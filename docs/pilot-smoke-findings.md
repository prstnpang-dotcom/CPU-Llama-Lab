# Development pilot smoke findings — 2026-12-04

**Result: the pipeline and token-equivalence checks passed; the tiled paths were slower on this small workload. This is not a formal performance result.** No additional measurements were run for this report.

## Scope and traceability

Two frozen WikiText train development articles, one session, L32/O32, batch1, one CPU thread, tile32, four variants, eight measurements. Same numerical mode for every path: fp32-storage-fp64-linear-v1. Each process loads a model, runs two warmup requests on that same instance, then measures one request; model loading and warmups are excluded from request_ms but included in observed process wall time. The formal main endpoint L128/O128 was NOT measured. Tile16/64 were NOT compared; tile32 is a smoke configuration, not a selected optimum.

- Raw: results/pilot-smoke-v1/raw.jsonl; SHA256 f1383bd0939e456288dfcc2443ccee83298d7c40bcfefe79a36edf719a7298a1.
- Completed run report: results/pilot-smoke-v1/report.json (PASS, eight rows, token_equivalence=true).
- Expected schedule: evidence/schedules/pilot-smoke-v1/schedule.jsonl.
- Analysis: results/derived/pilot-smoke-v1/report.json; source digest e088b5371074c1a315953edfbcc490e76434189bdcf418e4c1455ec4fda67244.
- Benchmark binary SHA256 f8e8bed22245555a2090dfa21689fd827926d36c1d47a9ac44d0461846e1e40f; build identity records commit74698d5722fc96ce3d1d33dc0b3819adafce7bec plus dirty-diff/source hashes. The commit alone does not identify the dirty build.

Analyzer verified run-report completion/raw digest, exact schedule membership/order/document hashes, model/data/tokenizer/numerical identities, finite positive timings, generated_count32 and decode_calls31, and four-path generated-token hash agreement. No failed rows were silently removed. Request timing encloses reset/preparation, prefill,31 decode calls and greedy; load/tokenization/output/hash work is outside the measured interval.

## Observed timings and paired ratios

Times below are arithmetic means of two measured requests, for descriptive accounting. Speed ratios are paired geometric means of T_B00/T_variant across articles; values below1 mean slower than baseline.

| Path | Mean request ms | Mean prefill ms | Mean decode ms | Paired speed ratio vs B00 |
|---|---:|---:|---:|---:|
| B00 | 3534.652 | 1065.321 | 2469.331 | 1.00000 |
| B10 workspace | 3535.389 | 1076.930 | 2458.457 | 0.99977 |
| B01 tiled | 6290.407 | 1190.871 | 5099.534 | 0.56189 |
| B11 combined | 6245.854 | 1154.513 | 5091.340 | 0.56589 |

B11 took about1.767 times baseline request latency (about76.7% more) on these two paired observations. B10 did not show an observable overall improvement here. The tiled paths' decode duration was approximately twice B00's, and prefill was also slower. This is a real negative development observation; it must not be rewritten as a speedup.

Possible next diagnostic, not an established mechanism: the tiled kernel's per-call scratch allocation and extra indexing/loop overhead may be poorly suited to single-token decode. This inference comes from code structure plus the observed timing split; no hardware performance counters established cache misses or memory bandwidth as the cause. Workspace scope and allocation counts also need separate instrumentation before interpreting the near-unity B10 estimate.

## Statistical limits

The script reports article-bootstrap intervals with10000 draws: B10[0.98231,1.01754], B01[0.55952,0.56427], B11[0.55846,0.57342]. With only TWO articles, the bootstrap distribution has only three possible values of the article-average log ratio (probabilities1/4,1/2,1/4). More draws do not create more independent information. These intervals are not reliable population uncertainty estimates and their narrowness must not be used to claim robust effects. There is only one session, so leave-one-session sensitivity is unavailable and between-session variability is unmeasured.

The exploratory log-latency interaction estimate is -0.00733, with bootstrap interval[-0.01595,0.00130]. This does not establish a useful interaction. Do not apply the formal practical-significance/5% decision rule to this two-article smoke test. No claims about other lengths, devices, compilers, tiles or model families follow.

## Budget information

Observed total subprocess wall time for the eight records was123.015 seconds, including model loading and two warmups each; mean15.377 seconds per condition. The sum excludes runner preflight/hash checks and gaps outside each subprocess. B00/B10 processes averaged about11.23/11.27 seconds, B01/B11 about19.59/19.42 seconds.

If EVERY row had exactly this short workload and the same process/warmup policy, repeating288/720/2160 rows would take approximately1.23/3.08/9.23 hours of subprocess time. These are explicitly arithmetic workload-repetition scenarios, NOT predictions for the planned experiment. The real matrix includes L128/L512 and O128, whose prefill, attention and decode costs cannot be inferred reliably from L32/O32 alone. The smoke therefore cannot justify either triggering or rejecting the24-hour budget fallback. A future approved development pilot should include longer shapes before that decision; no such expansion was performed here.

## Research implications and next gates

Keep the negative result and its code/data identity. Continue development profiling/tile selection only on the designated development set, after reviewing the slow-path hypothesis. Any implementation change requires affected numerical, equivalence and memory checks again. All four compared paths retain the same numerical mode and time boundary. Before formal: complete broader development budget measurements, freeze tile/protocol/sample design, verify all gates and capture the final schedule. Formal runs remain blocked.

Current defensible application narrative: built a verified CPU inference/experimental pipeline and found that a plausible tiling optimization regressed a tested short workload. It is premature to claim a general speed improvement, robust optimization conclusion or completed formal study. User interpretation/learning verification remains a separate requirement.

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/analyze.py --raw results/pilot-smoke-v1/raw.jsonl --schedule evidence/schedules/pilot-smoke-v1/schedule.jsonl --out results/derived/pilot-smoke-v1-new
```

The original analysis output is already retained; the command uses a new output directory because the script refuses overwrites.
