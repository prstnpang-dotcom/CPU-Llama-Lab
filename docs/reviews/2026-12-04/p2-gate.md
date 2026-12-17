# P2 engineering gate review — 2026-12-04

Status: PASS for entry into P3 implementation/development pilot, not formal research completion. This is for fp32-storage-fp64-linear-v1 only. Original strict-fp32-v1 failures remain failures. Personal learning PENDING separately.

Basis: independent real full/cache/batch/chunk/capacity16 Release and Windows ASan passed; independent 32token chunk1/5/17/32 outputs bitwise equal and satisfy unchanged elementwise HF logit gate; live batch chat/multiturn/reset and malformed batch recovery passed; zero-output chat passed. Protocol v1.1 justified development-based numerical-mode change, same mode for all optimization controls, unchanged thresholds and no formal-data tuning.

Reviewed researcher/developer evidence additionally shows all 16 natural whole/chunk cases and actual capacity1024 tests passing on pinned P2 binaries. Independent exhaustive repeats are running and will be appended; their results are not yet claimed. Any failure reopens this gate.

Provenance: P2 commit 74698d5; exact source hashes p2-source-snapshot.json. Later dirty W/K files are not tested by these P2 binaries. compare_batch collects source at report completion, so its dynamic source field must not be used as build provenance when concurrent source edits occurred. Executable hash and pinned commit snapshot govern this review.

Harness repair independently proven: reuse previous PASS output, then malformed schema input produces latest FAIL, preserves previous attempt and stops before build/inference (failure-lifecycle.json).

WikiText preparation independently checked: article-boundary fixture preserves subsections; 12 development/30 formal title/doc hashes disjoint; 126 prefix hashes reproduce. No formal inference performed. Data-manifest evidence is preparation, not experimental result.

Conditions for P3: same numerical mode, reasonable batch-prefill B00, explicit W scope/allocation measurement, K reduction order preserved, tile selection only development inputs, serial timing, O-1 decode accounting. Formal runs still require reviewed four-path correctness, pilot/tile decisions, frozen protocol/data/schedule and identity checks. Windows ASan is not Linux leakage proof.

Independent repeats now completed: capacity1024 PASS with unchanged binary; all 16 natural whole/chunk cases PASS, maxabs8.0108642578125e-05. Full independent confirmation supports gate; no provisional repeats remain. Natural report dynamic source hashes explicitly annotated as not build provenance.
