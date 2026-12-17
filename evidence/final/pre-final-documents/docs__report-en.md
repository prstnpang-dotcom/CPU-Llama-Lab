# CPU-Llama-Lab: Correctness-Gated CPU Inference and Controlled Optimization

> **PRE-RESULT DRAFT (historical as of 2026-12-06).** It contains no formal results. It will be finalized in step 8 of `docs/coordination/REMAINING_EXECUTION.md` from accepted analyses only.

Technical report. Working research draft, 4 December 2026. Formal performance collection and final analysis are not yet complete. This document is not a peer-reviewed publication.

## 1. Purpose and research questions

CPU-Llama-Lab implements a small, inspectable C++ inference engine and uses it to study numerical correctness, workspace lifetime and blocked linear computation. Its purpose is to connect mathematical descriptions of Transformer inference with executable code and reproducible measurements. The implementation follows an existing checkpoint architecture; it does not introduce a new attention mechanism, trained model or benchmark dataset.

The primary question is whether workspace reuse and blocked linear computation improve warm-model request latency, separately and together, under a fixed numerical mode. A second question concerns cache reuse: how does cached generation compare with repeated full-prefix computation, and how do active cache length and allocated capacity differ? The numerical investigation asks where discrepancies arise relative to a pinned reference implementation and whether observed logit errors could change the selected token.

These questions require distinct evidence. Unit and reference tests establish implementation behavior over their tested inputs. Timed requests estimate performance within a specified device and workload. Neither kind of evidence alone establishes model quality, general hardware superiority, or the user's independent mastery of every implementation detail.

## 2. Implementation and numerical scope

The target is HuggingFaceTB/SmolLM2-135M-Instruct at revision `5a33ba103645800d7b3790c4448546c1b73efc71`. Its configuration contains 30 layers, hidden size 576, nine query heads, three key/value heads, head dimension 64, intermediate size 1536 and vocabulary size 49152. Input embeddings and the output projection share weights. Original BF16 checkpoint values are expanded to FP32; this conversion does not recover precision absent from the checkpoint.

The CPU inference path includes embedding lookup, RMSNorm, gated feed-forward computation, rotary position embeddings, grouped-query attention, causal masking and an explicit KV cache. True batch prefill processes prompt positions by layer. Incremental decoding consumes one new token at a time. Runtime paths separate workspace reuse W and blocked linear computation K into B00, B10, B01 and B11. B00 includes preallocated KV storage and batch prefill; it is not an intentionally uncached or token-by-token prompt baseline.

The final research numerical mode stores weights, activations and cache entries in FP32 while computing linear products and reductions in FP64 before returning FP32 outputs. Other operators retain their implemented FP32 behavior. This is neither a wholly FP64 network nor pure FP32 arithmetic. Every main comparison uses this same mode. The revised blocked-kernel family uses the baseline matrix-vector path for one-row inputs and the blocked implementation for multiple prompt rows, preserving the specified reduction order.

GQA, rotary embeddings and RMSNorm follow established methods and the checkpoint configuration. Their implementation is engineering work, not an architecture contribution. The original GQA paper also studies checkpoint conversion and uptraining, which are outside this project's scope. [GQA](https://aclanthology.org/2023.emnlp-main.298/), [RoFormer](https://arxiv.org/abs/2104.09864), [RMSNorm](https://arxiv.org/abs/1910.07467).

## 3. Verification and numerical diagnosis

The operator criterion is elementwise absolute error <= 1e-5 + 1e-4 times the absolute reference value. The real-model logits criterion is absolute error <= 1e-4 + 1e-3 times the absolute reference value. Finite values are required. Agreement of the largest-logit token is reported separately and cannot override a failed numerical criterion. Hidden-state tolerances are diagnostic heuristics; they are not global error guarantees. The retained synthetic 32/128-prefix diagnostics included a hidden-boundary maximum absolute discrepancy of 0.0146484375, which must not be concealed by the much smaller final-logit discrepancy. Each boundary retains its own absolute and relative error record.

The original strict-FP32 linear implementation failed the unchanged logits threshold on two synthetic development prefixes. Forty-seven discrepant logits occurred at one position, although top-1 tokens agreed. A projection decomposition suggested that propagated hidden-state differences, rather than only the final dot product, contributed to the mismatch. This failure remains archived. The FP64 linear-reduction candidate was selected using development correctness diagnostics, before formal performance observations; tolerances were not relaxed.

The revised kernel passed all 32 combinations of eight frozen English development prefixes and four runtime paths. Each logit satisfied the same reference criterion, and the four paths produced exactly equal outputs. The largest absolute discrepancy was 0.000080108642578125. These texts were original AI-assisted development prose, not independently sampled evaluation articles. Their overlapping 32- and 128-token prefixes cannot be treated as independent observations.

For each tested position, the numerical diagnostic records epsilon, the largest absolute logit discrepancy, and the reference top-two margin. A unique reference maximum with margin > 2 epsilon is sufficient to preserve its argmax against the compared vector; the converse is false. All 2560 position-path entries in this development check satisfied the sufficient condition and had matching top-1 tokens. The four repeated paths and nested prefixes substantially overlap, so this count is a coverage description rather than a statistical sample size. No real token flip is claimed.

Floating-point non-associativity and differences between batched and sliced operations motivate these checks. They do not excuse violations of the project's predeclared thresholds. The pinned reference is a numerical comparator, not mathematical ground truth. [PyTorch 2.8 numerical accuracy](https://docs.pytorch.org/docs/2.8/notes/numerical_accuracy.html).

## 4. Data and experimental design

Development measurements were recorded on Windows 11 with an AMD Ryzen 9 7945HX (16 physical cores, 32 logical processors), approximately 15.69 GiB of physical memory reported by Windows, MSVC 19.44.35230 and CMake 3.31.6-msvc6. The reference/analysis environment uses Python 3.12.0. The inference configuration uses one software thread. WMI clock fields are snapshots and are not treated as measured constant execution frequency; calibrated CPU temperature was unavailable. Formal-session environment records will be checked against these development conditions.

The workload source is WikiText at revision `b08601e04326c79dfdd32d625aee71d232d685c3`. Articles are reconstructed using top-level headings, normalized deterministically, tokenized with the fixed model tokenizer and selected by a recorded hash rule. Twelve training articles form the development set; thirty test articles form the initial formal pool. Title and normalized-text hashes are checked for overlap. Full text and token arrays remain in ignored local storage; public manifests record provenance and hashes.

Development selects a single common tile from 16, 32 and 64 using B11 at prompt length 128 and output length 128 on all twelve development articles. The objective is mean log request time. Candidates within 1% of the minimum are treated as a practical tie and the smallest tile is selected. This rule is not a statistical equivalence test and does not establish that the selected tile is individually optimal for B01. All 36 measured conditions are retained, with two warmups before each condition on the same resident model.

A separate long pilot uses two development articles, six prompt/output shapes and all four paths. Its purpose is budget estimation, not formal inference. The predeclared full main design contains 2160 requests: thirty articles, six shapes, four paths and three sessions. If the development estimate, including initialization, warmups, operational allowance and cooling, exceeds 24 hours, the predeclared reduced design retains fifteen articles, four shapes and three sessions, giving 720 requests. The primary 128/128 endpoint is retained. No formal outcome is used for this decision.

Each main session starts a fresh model process and performs development-input warmups. Measured requests reset logical cache state and run serially in randomized complete blocks. Request time includes reset/preparation, prefill, O-1 incremental decode calls and greedy selection; model loading, tokenization, display and log writing are outside the boundary. Generation has fixed output length and ignores EOS for timing, whereas the interactive chat interface obeys its stopping rules. Sessions are separated by at least ten minutes without benchmark execution. They are recorded time periods, not necessarily different dates or independent samples of all operating conditions.

An interrupted process invalidates the complete session attempt. Its raw records remain retained, and any restart requires a fresh reviewed attempt rather than partial stitching. The freeze binds source, executable, model, tokenizer, data, schedule, numerical mode, selected tile, analysis and runner identities. A separate independent authorization is required; generating a freeze file does not permit execution.

## 5. Statistical estimands and result interpretation

For each article and session, the main contrast is log(T_B00 / T_B11). Session values are averaged within article, articles receive equal weight, and exponentiation yields the paired geometric speed ratio. Article bootstrap resampling uses 10000 draws with seed 20261203, retaining all sessions and conditions for each sampled article. Each session and leave-one-session sensitivity are reported separately. Secondary workload intervals are exploratory and not simultaneous confidence statements.

The geometric ratio summarizes normalized performance; it is not total throughput or the ratio of aggregate request times. Bootstrap resampling is grounded in the empirical-distribution principle, while the choice to resample articles reflects this study's repeated-measure structure. Neither method removes the limitations of one machine and three recorded periods. [Fleming and Wallace, 1986](https://doi.org/10.1145/5666.5673), [Efron, 1979](https://doi.org/10.1214/aos/1176344552).

The practical reference is a 5% improvement. A confidence interval crossing one cannot exclude no benefit or slowdown. An interval wholly below one indicates a slower path under the frozen conditions. Failure to demonstrate improvement is a valid outcome. Workspace-only, kernel-only and combined contrasts are reported alongside the log-latency interaction; no favorable workload is substituted for the predeclared primary endpoint.

## 6. Development observations and remaining empirical work

The earlier two-article 32/32 smoke pilot found the original combined tiled path slower than its matched baseline: its paired geometric speed ratio was approximately 0.566. This negative result is retained. A bounded kernel microbenchmark subsequently measured 550 fixed-shape records and helped motivate the revised one-row fallback. Microbenchmarks are mechanism probes and do not establish natural-workload gains. The formal study must provide that separate evidence. Completed development selection chose tile 32: tile 16 and tile 64 had geometric request-time ratios of 1.0410 and 1.3980 relative to tile 32, respectively. Neither alternative fell inside the predeclared 1% tie band. All 36 measured conditions passed output-equivalence checks. These candidate comparisons concern B11 at128/128 on the development articles, not formal improvement over B00.

Formal main results, the 72-request cache-mechanism experiment and fresh-process working-set measurements are not yet available in this draft. The cache study is separate from the W x K primary denominator. Theoretical FP32 KV storage is 46080 bytes per active token for this configuration; allocated capacity and active length must be reported separately. A no-cache path can still reserve unused persistent cache storage in a shared engine, so no zero-allocation claim follows from its algorithmic label. The A path computes temporary keys and values during each full-prefix forward pass even though its persistent-cache active length is zero; this snapshot is not a count of all temporary attention tensors.

**E2 implementation confound (disclosed before any E2 measurement).** The two E2 paths differ in more than whether a KV cache exists.
- **A** runs the independent full-sequence path `Model::forward_full` once per output token, over the full prefix. That path applies per-token matrix-vector projections in every layer and never reuses a loaded weight row across tokens.
- **B00** runs one layer-major batched prefill, which reuses weights across prompt tokens, followed by O−1 incremental cached decode calls.

The E2 comparison is therefore an end-to-end comparison of two implemented inference strategies: full-prefix recomputation with per-token projections versus batched prefill plus cached decoding. It is not an isolated causal estimate of the speedup attributable to the KV cache alone, because batched-versus-per-token projection is confounded with cache use. All 72 registered conditions and both kernels stay unchanged; no batched no-cache variant was added after observing development timings.

The development mechanism pilot v1 failed when the first A L128/O32 warmup reached the original 300 s client timeout. A first-order cost model predicts about 307–309 s for that request. The proposed pre-result operational amendment v1.3 would bound mechanism requests at 1200 s; it is pending independent review.

## 7. Contribution and disclosure

The prospective contribution is a source-traceable implementation and a controlled empirical investigation with retained failures, not a new Transformer algorithm or an industrial performance claim. The project uses AI agents for design support, implementation, execution, review and writing. Independent agent review is a technical checking layer, not external peer review. The user's independent understanding, reproduction and oral explanation remain separate learning requirements and must be completed before claiming unaided mastery in an application.

Final report results and figures will be generated from accepted raw records. Claim-level evidence links and the user's contribution boundary will accompany the completed report.

The current runner requests one software inference thread but does not explicitly pin that thread to a physical core or set process priority. Windows scheduling, core migration and thermal conditions are therefore not fully controlled. Environment snapshots and real cooling intervals document the conditions; they do not prove constant frequency or temperature. Introducing affinity after development selection would change the configuration and require a separately reviewed protocol and pilot, so the current configuration is retained.
