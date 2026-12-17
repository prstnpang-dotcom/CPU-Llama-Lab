# Numerical modes and current evidence

Authoritative amendment: [protocol-v1.1.md](protocol-v1.1.md). Updated 2026-12-04.

| Mode | Storage/activations/KV | Linear reduction | Evidence boundary |
|---|---|---|---|
| strict-fp32-v1 | FP32 | FP32 | Failed unchanged real-logit criterion on two synthetic prefixes; archive retained |
| fp32-storage-fp64-linear-v1 | FP32 | FP64 operands/product/accumulator, FP32 output | Development operator/layer/logit and four-path checks passed within their recorded scope; see versioned gates |

The new mode is selected for accuracy on development diagnostics, not for measured speed. All future W×K comparisons use this same mode. No formal performance runs have been used for selection.

Operator gate is 1e-5+1e-4*abs(ref); logit gate is 1e-4+1e-3*abs(ref). Do not use the hidden smoke tolerance for logits. Layer diagnostics report each boundary's finite status, max absolute error, relative L2 and worst location. The hidden smoke tolerance is heuristic; it is not proof of global error control. A final-logit argmax match is insufficient for acceptance.

Original failures, projection diagnostic and position31 boundary errors: evidence/numerical-failure-fp32. Candidate128 result: evidence/reference/prefix128-diagnostic-double/layer-comparison.json. Original strict model must not be retrospectively relabeled using candidate results. Subsequent batch-prefill and natural-English development checks are recorded separately with source and executable hashes; they do not relabel the original failure.

## 2026-12-04 runtime-path checks

The8 frozen natural English development prefixes passed four-path validation (32 executions): every output element meets the unchanged HF logits criterion, and B10/B01/B11 outputs exactly equal B00. Maximum absolute discrepancy8.0108642578125e-5. Evidence: evidence/verification/natural-fourpath-v1/report.json, bound to the completed variants build. This expands correctness coverage, not a proof for all future inputs or a performance finding.

## Revised kernel development gate

The decode-fallback-v2 kernel passed the same8 English prefixes across4 paths, max absolute logit error8.0108642578125e-5, exact numeric equality across paths. Evidence: evidence/verification/natural-fourpath-kernel-v2/report.json. Its retained margin diagnostics are in evidence/numerical-margin-kernel-v2/report.json: all2560 position-path entries have matching top1 and satisfy margin>2epsilon. The four paths and nested prefixes overlap; this is coverage, not2560 independent observations or a general correctness theorem.
