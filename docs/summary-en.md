# CPU-Llama-Lab: Research Summary

6 December 2026 | AI-assisted technical project, not a peer-reviewed publication.

## Question and implementation

Can workspace reuse and blocked linear computation improve request latency in a small, correctness-gated CPU Transformer engine? The project implements SmolLM2-135M-style inference in C++17: GQA, RoPE, RMSNorm, SwiGLU, KV state, batch prefill and incremental decode. Python supplies tokenizer/export/reference bridges. The research mode retains FP32 storage with FP64 linear products/reductions; it is not pure FP32 inference.

## Research design

The frozen paired factorial study has 30 WikiText test articles, six prompt/output workloads, four paths and three repeated sessions on one Windows CPU: 2,160 measured requests plus 144 warmups. Tile 32 was selected using separate development articles before formal results. Article-cluster bootstrap intervals use 10,000 draws and fixed seed 20261203. Independent recomputation checked 192 main and 22 mechanism numeric outputs within 1e-12 relative error.

## Findings

- Primary L128/O128 B11/B00 speed ratio: 0.9943 [0.9876, 1.0009] (95% interval). No evidence for the predeclared 5% gain; this is not an equivalence result.
- Exploratory longer-prompt workloads show approximately 1.21-1.29x ratios; shorter workloads can regress. Benefits depend on workload.
- Separate A/B00 strategy comparison: 26.68x and 39.25x at L32/128,O32. These combine batching and caching effects, not isolated causal KV speedups.
- Four independent-process memory observations distinguish 45 MiB reserved KV capacity from 2,903,040/7,326,720 active bytes in B00. A reserves the same capacity despite zero persistent active KV.
- 32 development fixture/path logit checks passed unchanged thresholds; all 2,560 correlated position/path entries matched top-1. Windows ASan and 74 final harness tests passed within their documented scope.

## Why the negative results matter

The original strict-FP32 numerical failure, slow tiled pilot, timed-out mechanism pilot and invalidated sleep-interrupted formal attempt remain available. A whole replacement session was used; no failed rows were selectively spliced. A near-zero secondary interaction interval is seed-sensitive and is reported without a robust sign claim. This separates verified evidence from an attractive optimization story.

## Limits and contribution

One device/model, selected English articles, no affinity/thermal control, no independent-date generalization, no industrial-framework comparison. Windows ASan does not establish Linux leak freedom. Clean-machine reproduction and the user's personal explanation/implementation mastery remain separate pending checks. AI agents supported design, code, experiments, review and writing; no unaided-authorship claim is made. The project demonstrates an auditable engineering-research workflow, not a new architecture or published research result.

## Evidence and next steps

See report-en.pdf, reproduce.md, report-evidence-map.md, claims.csv and AI_USAGE.md. Frozen raw records and independent reviews support every empirical claim. The immediate learning task is to reproduce analysis and explain the primary negative finding, paired bootstrap and E2 confound. Future quantization/SIMD/CUDA/batching work would require new correctness gates and a new protocol. GitHub publication requires user confirmation.
