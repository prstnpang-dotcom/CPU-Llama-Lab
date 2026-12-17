# Technical-report evidence map and blueprint

> **PRE-RESULT (historical as of 2026-12-06).** The main data are now accepted (`docs/reviews/2026-12-06/main-formal-result-acceptance.json`), but there is no analysis yet. The map will be updated in step 8 of `docs/coordination/REMAINING_EXECUTION.md`.

Internal working material, 2026-12-04. The output is a bounded engineering research technical report, not a new benchmark proposal or a peer-reviewed publication. The benchmark-paper-template skill was inspected for reproducibility coverage; its novelty framing is not adopted. The paper-writer evidence discipline governs final prose. Independent review will check final citations and claims.

| Section | Supported judgment | Evidence | Open requirement |
|---|---|---|---|
| Motivation and scope | An interpretable CPU implementation permits controlled correctness and allocation/kernel experiments | Original project plan; docs/protocol-v1.1.md | No claim that prior frameworks lack these capabilities |
| Architecture and methods | Fixed checkpoint, split-half RoPE, GQA, tied projection; FP32 storage with FP64 linear reduction | configs/model-source.json; export manifest; docs/numerics.md; related-work.md | Final code snapshot and compiler flags |
| Data and experimental design | Frozen article-disjoint train development/test formal workloads; paired W x K and article clustering | data/manifests/wikitext-v1/manifest.json; protocols; schedules | Chosen tile/design and final freeze |
| Correctness and numerical diagnosis | Original strict mode failed; revised mode passed unchanged development logits threshold | evidence/numerical-failure-fp32; natural-fourpath-kernel-v2; reference comparisons | Final margin summary, all ASan acceptance |
| Development findings | Old tiled short pilot was slower; bounded microdiagnosis separates shapes and allocation lifetimes | results/pilot-smoke-v1; results/micro-kernel-v1 | Selection/long-pilot results; no formal claim |
| Main results | No main empirical conclusion available yet | Formal raw and accepted sessions not yet collected | Complete accepted matrix, derived analysis and figures |
| Cache mechanism | Theoretical KV per position46080 bytes, capacity distinct from active length | Original plan and model config | E272 measurements and fresh-process working set |
| Discussion | One device, few sessions, warm-model fixed-length latency; no quality or industrial superiority claim | Frozen measurement scope and observed evidence | Result-specific limits after analysis |
| Reproducibility and disclosure | Explicit source/data/executable hashes, guarded runners, independent automated review | Retained commands/logs/gates | Raw-to-figure rerun and claim audit |

Final manuscript paths are docs/report-en.md and docs/summary-en.md. Figures will use PNG paths relative to those documents; all numbers must derive from retained raw/derived files. ASCII math is preferred for reliable PDF rendering. Claims.csv links each statement to exact evidence and distinguishes measured results from implementation descriptions. CV variants must identify AI collaboration and avoid certifying the user's independent mastery before the separate learning/defense checks.

Additional optimization background: Goto and van de Geijn2008, Anatomy of High-Performance Matrix Multiplication (ACM TOMS34(3),Article12, DOI10.1145/1356052.1356053), independently checked by root at abstract/introduction/shape-taxonomy depth. Use only to situate shape-aware matrix kernels; do not claim GotoBLAS reproduction, cache/TLB counter measurements, or inherited speedups.
