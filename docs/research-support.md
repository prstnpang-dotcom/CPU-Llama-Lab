# Research support log — 2026-12-03

## Observed

Read the planning package, handoff and explicit memory note. Current user authorization supersedes the old planning-only status; it does not authorize public publishing.

Retrieved fixed-revision config.json, README.md and tokenizer_config.json to evidence/sources. File hashes are recorded in configs/model-source.json. Hugging Face revision API lists model.safetensors and tokenizer.json; listing accessibility does not prove a complete weight download. Weights and model execution remain NOT_RUN/NOT_DOWNLOADED.

Config: LlamaForCausalLM; hidden 576; 30 layers; 9 query heads; 3 KV heads; head dimension 64; intermediate 1536; vocabulary 49152; RMS epsilon 1e-5; RoPE theta 100000; rope_interleaved=false; tie_word_embeddings=true; original dtype bfloat16. Use split-half RoPE and tied output projection. Chat template and EOS must follow tokenizer/generation metadata, not blindly assume model config EOS is the only chat stop token.

## Commands actually used

```powershell
$revision = '5a33ba103645800d7b3790c4448546c1b73efc71'
Invoke-RestMethod "https://huggingface.co/api/models/HuggingFaceTB/SmolLM2-135M-Instruct/revision/$revision"
Get-FileHash evidence/sources/*
```

Expected: accessible immutable revision, Llama-compatible configuration and declared license. Observed: source downloads succeeded, architecture/config and model-card Apache-2.0 verified. No full snapshot or runtime claim follows.

## Implementation checks to preserve

- KV memory per position: 2 × 30 × 3 × 64 × 4 = 46080 bytes; capacity and active length reported separately.
- GQA mapping: query heads 0–2 map to KV head 0, 3–5 to 1, 6–8 to 2.
- BF16→FP32 expansion is exact representation of stored BF16 values, not recovery of training precision.
- RMSNorm epsilon placement and accumulation precision must match reference; softmax subtracts maximum.
- Absolute position must continue across decode; reset clears logical length; attention cannot read uninitialized capacity.
- Main benchmark excludes tokenizer and loading; output length O uses O-1 decode calls.
- Windows ASan is not evidence of leak freedom. Linux leak checks remain unexecuted until actual evidence exists.

## Contribution / next acceptance

AI research support performed retrieval, metadata inspection and these notes. User paper reading, code understanding and experimental interpretation have not been observed and remain learning gates. No research result, speedup, novelty, or admissions outcome is asserted.

Next: complete weight acquisition only when coordinated with development; validate file digest and safetensors structure, then test real inference. Full-paper method reading remains pending before final report.

## Acquisition and CPU reference update

The earlier NOT_DOWNLOADED status above is superseded by this retained chronological update. Download completed with huggingface_hub.snapshot_download at the pinned revision, allow_patterns=['*.json','*.safetensors','README.md','merges.txt','vocab.json']; no ONNX files requested. Local model directory: models/smollm2-135m. Safetensors opened successfully: 272 tensors, 269060552 bytes, SHA256 5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c. Full shapes and reference output are retained in evidence/sources/model-acquisition.json.

Default Python had NumPy but lacked torch/transformers/safetensors/huggingface_hub. The existing adjacent project virtual environment was reused read-only; no dependencies in that environment were changed. torch 2.8.0+cu126, transformers 5.24.1, safetensors 0.8.0, huggingface_hub 2.5.0. CUDA-enabled wheel does not imply GPU execution: model explicitly .cpu(), FP32 eager attention, torch.set_num_threads(1). This cross-project environment is an interim dependency; a project-local locked environment remains necessary for standalone reproduction.

Actual smoke: prompt 'The capital of France is', greedy max_new_tokens=8 yielded ' Paris. Paris is the largest city in'. PASS means Python reference load/tokenizer/generation worked; C++ real-model alignment remains NOT_RUN. No performance claim. Warnings: torch_dtype deprecated in installed Transformers (use dtype going forward); Windows distributed redirect warning did not prevent local CPU execution.

Developer received model path, hashes, shapes, environment and split-half RoPE warning directly. No benchmark ran concurrently.

## Export and reference execution

Coordinated file ownership with development: research wrote scripts/export_weights.py and scripts/reference_model.py. Export is deliberately restricted to the verified source SHA256 so a different checkpoint cannot silently inherit the pinned revision label. JSON manifest is authoritative; text index has no header and each line is name rank dimensions offset nbytes. Exported 272 tensors, 538060032 bytes; whole-file SHA256 2d9fbf971d7e10ddf4f2be6d2a34db7cfffaaa54fc01c56f19edefa9e1acae25. Independently checked each block hash, contiguous offsets, shape-byte counts and absence of trailing bytes.

Commands (with the existing reference Python interpreter):

```powershell
python -X utf8 scripts/export_weights.py --model-dir models/smollm2-135m --out models/smollm2-fp32
python -X utf8 scripts/reference_model.py --model-dir models/smollm2-135m --ids 504,3575,282,4649,314 --out evidence/reference/france
```

Reference generated all-position logits [5,49152], hidden layer boundaries, IDs and metadata; final-position argmax=7042. Developer is implementing C++ comparison; it is not yet accepted. Export rerun after hash guard must be confirmed in the next check.

Additional checkpoint-specific traps verified: tokenizer EOS is <|im_end|>, ID2. apply_chat_template adds a default system message when absent and an assistant prefix when add_generation_prompt=True. Do not tokenize the rendered template with duplicated special tokens; preserve template bytes and newline behavior. Attention dot products scale by 1/sqrt(head_dim)=1/8, not 1/sqrt(hidden_size). Q/K are rotated, V is not. No standalone lm_head is required for tied embeddings.

Final follow-up: hash-guarded exporter and provenance-enhanced reference script were rerun successfully; whole-file export hash unchanged. Independent review was notified. Selected primary methods now checked: GQA PDF §2.1–2.2; RoFormer HTML §3.1–3.2; RMSNorm HTML §4. Full-paper and figure review remain pending.

## Export validation gate

Added and ran export_weights.py --out models/smollm2-fp32 --verify-only. PASS: 272 tensors / 538060032 bytes. Checks supported schema/dtype/endian, pinned source hash, model configuration, unique tensor names, positive integer shapes, contiguous ranges, shape-byte counts, per-block and file hashes, trailing data and exact text-index agreement. Independent reviewer requested malformed-input checks. This Python preflight gate supplements C++ checks; it does not imply the raw C++ loader itself validates JSON/SHA256.

## Independent environment setup underway

pip cache list torch returned no locally built wheel. Created project-local .venv with Python 3.12.0; installed official torch 2.8.0+cpu wheel (619.4 MB) from download.pytorch.org, avoiding CUDA package duplication. Pinned remaining reference packages installation is underway; no old project files or environment modified.

The 16-token fixed-prefix C++ smoke was actually run. max_abs=0.00010013580322265625; relative_L2=2.0261854842829052e-6; top1 agrees at 16/16 positions; all logits finite. Evidence: evidence/reference/prefix16/comparison.json, including executable digest. This exploratory smoke uses declared provisional thresholds; it is not a formal tolerance freeze or a broad correctness proof.

## Evidence correction and fail-fast inspection

Parent reported a failed build followed by stale-binary tests in development. prefix32 comparison did not capture its executable digest before execution; current executable has since changed. The numerical observation is retained, but marked PROVISIONAL_UNBOUND_BINARY_NOT_CURRENT_SOURCE_ACCEPTANCE and must be repeated after successful build. prefix16 did record an executable digest, but that only binds the tested binary, not proof it represents later source edits.

Inspected scripts: build.ps1 explicitly checks LASTEXITCODE after configure/build and exits before later stages on failure. verify.py checks subprocess return codes and hashes executable, but does not itself build or prove source freshness. chat.py checks READY/replies and final cleanup but does not itself build; use a successful build gate first. doctor.py treats diagnostic subprocess output as information, not an acceptance test. export/reference scripts do not launch build subprocesses. Requested developer notification after successful repair before repeating model comparisons.

## Successful independent environment and corrected comparison

Project .venv installation completed; pip check PASS; exact package inventory saved to requirements-reference-win.lock.txt, reproduction steps in docs/reference-environment.md. Local torch2.8.0+cpu 5-token logits exactly matched earlier CPU execution using the CUDA-enabled wheel (maxabs=0 on this prefix only).

After developer reported repaired Release build and CTest success, reran comparisons using scripts/compare_reference.py. It validates exported weights, checks process exit/timeout, records executable hash before execution and confirms unchanged after, and saves source/reference hashes. Both prefix32 and france-local-env passed; results in comparison-rechecked.json. Executable SHA256 fa20912b95f1880ac38325822cbd996d75e31b245e12a776c40cd33d0a03e0df. 32-token maxabs=0.00018310546875, relative_L2=2.407110741842189e-6, top1=32/32; 5-token maxabs=8.392333984375e-5, relative_L2=2.359204245294677e-6, top1=5/5. Old unbound result remains retained and marked provisional. No performance benchmark or formal inference claim follows from these limited prefix tests.

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/compare_reference.py --reference evidence/reference/prefix32
.\.venv\Scripts\python.exe -X utf8 scripts/compare_reference.py --reference evidence/reference/france-local-env
```

## Layer and operator differential checks

Coordinated trace layout with developer: HF-compatible [31,T,576], embedding boundary 0, block boundaries 1–29, final RMSNorm boundary 30. Implemented compare_layers.py with per-element criterion abs(delta)<=1e-3+1e-4*abs(reference), finite checks, every-boundary maxabs/relative-L2/error location, first failed boundary, logits error and binary/source/reference hashes. Thresholds are exploratory smoke thresholds, not frozen formal research tolerances.

Executed 32 and 128 token synthetic repeated-prefix tests. All 31 boundaries passed on both; no nonfinite outputs; logits maxabs=0.00018310546875 for both, top1 32/32 and 128/128. 128-token relative logits L2=2.0978055151942876e-6. Trace binary digest 1cb95fcb0aacdc2d6768766ebc88a972fb5cb3c1996d489435b8d23e189725b9. Evidence: evidence/reference/prefix32/layer-comparison.json and prefix128/layer-comparison.json. These inputs are explicitly synthetic and do not replace diverse natural-text testing.

Implemented compare_ops.py with independent NumPy FP64 oracles for RMSNorm, stable softmax at large offsets, SwiGLU including ±100 inputs, and split-half RoPE at absolute position7. All four fixtures passed per-element atol1e-5/rtol1e-6; output includes expected and actual values, finite, maxabs and relative L2. Evidence: evidence/verification/ops-numpy.json. This is four targeted fixtures, not exhaustive operator coverage.

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/compare_layers.py --reference evidence/reference/prefix32
.\.venv\Scripts\python.exe -X utf8 scripts/compare_layers.py --reference evidence/reference/prefix128
.\.venv\Scripts\python.exe -X utf8 scripts/compare_ops.py
```

## Required correction: planned logits criterion FAIL

The initial layer script incorrectly reused a generic exploratory mixed tolerance for logits. Parent required the distinct planned criteria: operators atol1e-5+rtol1e-4*abs(ref); logits atol1e-4+rtol1e-3*abs(ref). After correcting this distinction, both 32 and 128 traces FAIL the logits gate: 47 elements, all at position31. Top1 agreement does not override numerical failure. Four operator fixtures pass the planned criterion. Initial broad PASS language above is superseded by this explicit correction.

Hidden-boundary tolerance atol1e-3/rtol1e-4 was selected as a provisional engineering smoke criterion before inspecting new trace outputs, to allow scale-dependent residual accumulation; it has no empirical calibration or formal error-bound justification and is NOT a frozen research acceptance threshold. All boundaries satisfy it, but maximum absolute hidden discrepancy across all positions is 0.0146484375, not <1e-3. Report absolute and relative values together.

Failure diagnostic: vocabulary1658 at position31: reference -0.008633613586, C++ -0.008745658211; error1.120446e-4 exceeds tolerance1.086336e-4. FP64 projection from respective final hidden vectors attributes about -1.156876e-4 to hidden-state propagation; C++ final projection rounding is +2.1276e-6 and HF projection rounding -1.5153e-6. Similar results for IDs8176/10938. This is a decomposition on selected elements, not a proof of the first causal operation. Position31 embedding is exact; error begins by first block and accumulates through later boundaries. Raw failure reports archived under evidence/numerical-failure-fp32 before any diagnostic rebuild. No tolerance relaxation authorized; developer is investigating bounded numerical variants separately.

## Bounded diagnostic: FP64 linear accumulation

Developer introduced a separate CPULAB_DOUBLE_ACCUM build that uses FP64 accumulation inside linear projections while storing weights/activations in FP32. It does not alter the original baseline or silently widen tolerances. Following successful build notification, research independently ran 128-prefix compare_layers with build/diagnostic-double/Release/trace.exe and separate evidence/reference/prefix128-diagnostic-double output. PASS under planned logits criterion: maxabs9.250640869140625e-5, relativeL2 1.4110929523029904e-6, top1=128/128; 31 boundaries finite and pass exploratory hidden criterion. Binary SHA256 a32e313bba867fd90849fdacd781912e71db656b8d0667844c119990f166540b.

Developer separately reports the 32-prefix candidate result in evidence/diagnostic-double/prefix32. This research task did not redundantly rerun that result. Reviewer notified for independent verification. Interpretation: this candidate reduces observed numerical differences on these test prefixes; it is not proof that FP64 is a universal fix, not a performance result, and not the original strict-FP32 baseline passing. Original 47-element failures retained.

## 2026-12-04 protocol v1.1, English batch validation and corpus preparation

Read prior work log/research-support and actual implementation. Used experimental-design skill plus randomization/blocking reference to document numerical-mode amendment, paired factorial controls and formal-data isolation; verified skill citation metadata from its original arXiv record. Wrote docs/protocol-v1.1.md and docs/numerics.md. Independent reviewer accepted amendment logic; formal remains blocked until required gates/freeze. No tolerances widened. Original strict-FP32 failures preserved.

Created four original AI-assisted fluent-English development paragraphs (library/research/software/weather), each tokenized without special tokens to32/128. Froze all8 prefixes before first inference: evidence/development-english-v1/manifest.json SHA256 4d6fa69083538203526932c58e84f87ad92650ed1ebe134006264eb8e62e2974. Text-file and tokenizer hashes retained; these are not independent sampled corpus articles. prepare_development.py generated all8 HF references. New compare_batch.py ran each whole-batch and chunk7 (nonzero offsets) using successful research build;16/16 finite/unchanged-plan logit criteria PASS, whole/chunk outputs exactly equal for every fixture. Maximum absolute error8.0108642578125e-5. Full output identities/errors/commands in evidence/verification/natural-batch-v1/report.json. Developer and reviewer notified before further core edits.

Prepared WikiText separately without formal inference: pinned dataset revision b08601e04326c79dfdd32d625aee71d232d685c3, retained source hashes/license card, reconstructed article boundaries, deterministically selected12 train development plus30 test formal articles, disjoint by normalized title and body hash. All42 unique;126 prefix hashes validated. Manifest SHA256 3c0248f2db455fdd88646cff29f2f87873644e3cdb9b5da444b022b3b49593dc. Added pyarrow23.0.1 and updated dependency lock; source and private text/token directories ignored by Git. Source hash guards prevent mislabeled local inputs; private files refuse differing overwrites. Re-execution after guards produced exactly the same manifest digest. See docs/data-preparation.md and evidence/verification/wikitext-manifest.json. Only tokenization/preparation occurred; no formal performance/result inspection or tile tuning.

Personal/AI contribution: text fixtures, script implementation, retrieval and test execution were agent-assisted; no user mastery or independent authorship asserted. Current evidence supports defined engineering checks, not a general speedup or admission guarantee.

## 2026-12-04 schedule and statistical validation (synthetic only)

Coordinated raw schema with development and corrected timing contract: request includes reset/necessary preparation+prefill+decode+greedy, not blindly sum only component times. Implemented make_schedule.py, analyze.py and tests/test_analysis.py. Generated pilot288 and planning-only formal2160/reduced720 schedules; random blocks with balanced Latin path positions. Formal execution/analysis refuses until immutable freeze gates are implemented and accepted.

Analysis computes within-article/session paired log ratios, geometric mean, article-cluster bootstrap10000 seed20261203, per-session/leave-one sensitivity and factorial log-latency interaction. Known100/80→1.25, reverse→0.8 and heterogeneous ratio geometry tested. Five test methods with malformed variants pass: duplicate/missing pair/mixed mode-version/nonfinite/timeout/wrong decode count/non-PASS/formal rejected; expected-schedule check rejects wholly missing articles. Pilot CLI mandates expected schedule. No real benchmark findings generated. Evidence: evidence/verification/analysis-synthetic-v1 including test transcripts, hashes and explicitly synthetic raw/report. Independent review requested; docs/analysis-contract.md describes contract and current limitations.

Independent review follow-up: analysis provenance strengthened with mandatory dataset_revision/manifest_hash/tokenizer_hash, per-article doc_hash consistency, and exact expected-schedule doc_hash/order_index matching. Added malformed-data/schedule tests;6 test methods now PASS. Updated synthetic proof retained separately at evidence/verification/analysis-synthetic-v2, preserving v1 history. Development was notified of the raw-schema additions. No benchmark evidence was substituted by these fixtures.

## 2026-12-04 pre-pilot timing audit and analysis gate strengthening

Inspected benchmark.cpp: steady_clock and O-1 decode accounting were correct, and measured request includes reset and greedy. Identified that the first version rebuilt Model per process and timed its first request, mixing workspace initialization into the warm-model estimand. Informed developer/reviewer; revised benchmark now performs two warmups on the SAME loaded Model before the measured request, separately reports warmup_first_ms/warmup_second_ms and load_ms. This does not claim machine caches are fully controlled.

Prepared pilot-smoke-v1: first2 development article IDs, L32/O32, all4 variants,8 measurements. Filtered the frozen randomized full-pilot schedule preserving relative order; renumbered order_index and retained parent_order_index. This small sample is for integration/runtime budgeting, not robust performance inference. Parent owns run_experiments.py and execution; no formal run authorized.

Strengthened analysis checks after coordination: fixed_length true; generated-token hash consistency across all paths in each pair block; pilot CLI requires complete PASS run report, token_equivalence true, matching raw hash/count and full identity. Raw PENDING per-row labels remain immutable and are interpreted through the completed report. Added known session sensitivity values, O=1 accounting, incorrect timing boundary and RUNNING/FAIL report negative tests. Nine test methods PASS, evidence/verification/analysis-synthetic-v3. Synthetic checks verify the mathematical and validation plumbing, not unbiased runtime measurement or corpus representativeness.

Natural four-path correctness comparison is underway using successful variants build-manifest and binary hashes; no pilot timing should run concurrently.

## Four-path pre-pilot acceptance evidence

Natural development four-path validation completed:8 frozen prefixes×B00/B10/B01/B11=32 runs, all unchanged HF logits criteria PASS; every path's outputs exactly equal B00 for its fixture. Maximum absolute reference discrepancy8.0108642578125e-5. Evidence/verification/natural-fourpath-v1/report.json binds the successful variants build manifest, executable, model and input/reference hashes. This verifies these workloads only; no speed statement follows. Research CPU work ended before parent starts any pilot timing.

## 2026-12-04 completed development pilot analysis (no expansion)

Parent completed8-row development smoke and requested analysis only. Ran analyze.py against raw and exact expected schedule; PASS provenance/completeness/accounting/token-equivalence gates. Saved results/derived/pilot-smoke-v1/report.json and docs/pilot-smoke-findings.md. Observed paired ratios: B10/B00 0.99977, B01/B00 0.56189, B11/B00 0.56589. Combined tiled path is about1.767× slower on these two L32/O32 observations; do not call it speedup. All failures/negative implications retained.

Two articles and one session cannot support robust bootstrap inference; described the discrete three-point resampling support and missing session sensitivity. Total observed subprocess wall123.015s; repeating only this short shape2160times would give9.23h, explicitly not a full-matrix budget prediction. No basis yet for24h fallback decision without longer development shapes. No additional inference/timing or formal study was run. Parent and reviewer notified.

## 2026-12-04 pre-result completion audit and selector

Re-read original E2/E3 requirements. Added docs/research-completion-checklist.md: E2 remains72 requests plus active/capacity KV and fresh-process peak working-set evidence; E3 needs margin/epsilon sufficient-bound counts. Existing short correctness checks do not replace mechanism experiments. E2 article ordering will be lexicographic doc_hash, with id tie-break, frozen before outcomes. Development will provide A no-cache budget probes; no formal data used.

Implemented analyze_development.py with frozen-manifest12-article/36-candidate completeness, scheduled tile/order, report/hash/identity gates and predeclared1% smallest-tile tie rule. Five synthetic unittest methods PASS, including1.009/1.011 boundary, failed/missing/duplicate/mixed output/identity/order and wrong article set rejection. These are software tests only. formal_gate.py remains an unaccepted draft and cannot authorize formal timing. Microbenchmark report was read:550 rows PASS; inferential performance claims remain pending final selection/formal study.

## 2026-12-04 revised kernel and pre-formal analysis gates

Finalized kernel-v2 build ran all8 original English prefixes across4 paths via compare_variants.py;32/32 PASS under unchanged1e-4+1e-3*abs(reference) logits rule, all path outputs exactly equal B00, maximum absolute error8.0108642578125e-5. Evidence evidence/verification/natural-fourpath-kernel-v2/report.json binds executable and build snapshot. Server version independently returned fp32-storage-fp64-linear-v1 / decode-fallback-v2. CPU released for independent ASan; no timed selection started by research.

Added role-bound formal gate, full Cartesian matrix and contiguous balanced pairing validation, model/data/tokenizer/build identity checks, selection/budget/correctness result cross-checks. Added analyze_formal.py entrypoint, preserving default analyze.py formal refusal; accepted session identity/cooling/order checks and shared session_validation warmup validation precede analysis. Evidence research-gates-v1 retains16 analysis,3 budget and2 freeze synthetic methods PASS. These tests are not formal performance observations. The runtime and freeze still require independent authorization, which has not yet been issued.

E3 diagnose_margins.py ran on archived old-kernel fourpath logits only, retaining per-position max error, top2 margin, sufficient-bound and actualargmax; evidence/numerical-margin-legacy-v1. Repeat on final new-kernel arrays remains pending while ASan occupies CPU. No free-generation flips have been invented or claimed.

Root independently verified original-paper metadata/abstracts (GQA ACL EMNLP2023, RMSNorm arXiv1910.07467/NeurIPS2019, RoFormer2104.09864v5) and read PyTorch2.8 numerical_accuracy official documentation on2026-12-04. Updated related-work row to fixed2.8 URL and actual reading status. Non-associativity/batched-vs-sliced/overflow documentation motivates diagnosis but never waives this project's unchanged numerical acceptance thresholds.

## 2026-12-04 research helpers ready for unified snapshot

New-kernel E3 margin analysis completed from retained arrays:32 fixture-path records,2560 position-path entries, all top1 matches and all satisfy reference margin>2epsilon. Minimum margin0.00025177001953125; largest epsilon8.0108642578125e-5. These entries duplicate four paths and nested32/128 prefixes; they are not2560 independent sampled observations. evidence/numerical-margin-kernel-v2/report.json binds comparison and executable. Independent review authorized this lightweight analysis during correctness-only ASan, not timing.

Research helpers now include reviewed selector/budget/formal gate/accepted-session analysis and separate E2 analysis, deterministic freeze generator and E2 budget probe. Main formal entrypoint verifies shared warmups and attempt chain. Latest19 analysis methods and3 gate methods PASS; original strict mode failure remains unchanged. E2 freeze additionally binds fresh-process memory_probe. Development resolves protocol path from the formal freeze rather than an inconsistent CLI default. Awaiting unified final snapshot/build and independent scoped permit before any tile timing; no formal authorization is implied.

## 2026-12-04 completed development tile selection

All36 tile-selection measurements and72 warmups completed, runnerPASS with token equivalence. Research independently reran the frozen analyzer into evidence/verification/tile-selection-research/report.json. Predeclared selected tile32; mean log request_ms for16/32/64 were9.710295829613115/9.670110832524607/10.005136071573355. Ratios to the best are1.0410033389667135/1/1.3979756683532518; only32 qualifies within1%. This is B11 development selection at128/128, not formal speedup evidence and not proof B01 is optimally tuned. Raw hashf878f43d8280d1bc3adc24e8f79d41943e5fc15dfc2d6bbcb543c4c2b476db72; buildhash099f61fc5dce92e4e6459a834bb7d982a6e15244677894dccc1759654407ee6c.

Generated long-pilot48 schedule (sha ea58f05558e92ec7a3df677258a6d8a085375f40dd1dedcfe9194a0f88e718eb) and mechanism-pilot8 schedule (sha e40ebf4c14931e0daf53a2f14d24751eec231f61c512a7601e69a76ca30d2bd5), both tile32. Before any E2pilot timing, independent reviewer approved retaining the frozen generator's metadata label error with a sidecar: mechanism actual seed20261204 while original metadata says20261203. Original metadata/script unchanged; metadata-correction.json records actual seed and script/schedule/originalmetadata hashes. Longpilot correctly uses20261203. Exact schedule hashes govern upcoming permits. No formal result has been observed.
