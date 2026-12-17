# CPU-Llama-Lab: Correctness-Gated CPU Inference and Controlled Optimization

Technical report | 6 December 2026 | AI-assisted engineering research, not a peer-reviewed publication.

## Abstract

We implemented a checkpoint-specific C++17 CPU inference engine and evaluated workspace reuse (W) and blocked linear computation (K) using a frozen paired factorial design. Across 30 WikiText articles, six prompt/output workloads and three recorded sessions, 2,160 accepted requests supported an article-cluster analysis. At the predeclared primary workload, L128/O128, the combined path had a baseline/path speed ratio of 0.9943 [0.9876, 1.0009] (95% percentile interval), providing no evidence of the targeted 5% gain. Longer prompts showed exploratory gains, while shorter workloads could regress. Separate experiments covered 72 end-to-end recomputation/cached-generation requests and four fresh-process memory observations. The project contributes inspectable implementation, correctness gates, retained failures and a reproducible empirical investigation; it does not introduce a new model or claim general hardware superiority.

## 1. System and numerical verification

The target is SmolLM2-135M-Instruct at revision 5a33ba10: 30 layers, hidden size 576, nine query heads, three KV heads of dimension 64, intermediate size 1536 and tied input/output embeddings. The core implements embedding, RMSNorm, SwiGLU, RoPE, causal GQA, batched Prefill, incremental Decode and explicit KV state in C++. Python handles weight export, tokenizer/chat bridging and reference verification, not the model forward computation. No GPU or CUDA is needed. GQA, RoPE and RMSNorm are established methods [1-3]; implementation is not architectural novelty.

The research mode uses FP32 storage/activations/cache and FP64 products and reductions for linear layers, returning FP32 outputs. It is neither pure FP32 arithmetic nor an entirely FP64 network. The retained strict-FP32 path failed an unchanged real-logit criterion, including 47 discrepant values at one position despite matching top-1 tokens. This failure motivated the separately named numerical mode before formal performance collection; thresholds were not relaxed.

The real-model criterion is absolute error <= 1e-4 + 1e-3 times absolute reference, with finite outputs required. All 32 development fixture/path combinations passed, with largest final-logit discrepancy 8.01086425781e-05. Earlier hidden-boundary diagnostics included a 0.0146484375 maximum discrepancy; final-logit agreement is not a guarantee at every internal boundary. Windows ASan evidence covers 12 accepted combinations, not Linux leak freedom or exhaustive correctness. The final harness regression run passed 74 tests.

E3 summarizes 2,560 correlated position/path entries from four original AI-assisted texts at nested lengths 32/128 and four paths. Every entry matched reference top-1 and satisfied margin > 2 epsilon; no token flip was observed. This sufficient condition is not necessary and is not a new theorem. These entries are coverage, not 2,560 independent examples. Historical manifest bytes were reconstructed from embedded JSON with the original Windows serialization and matched hash 02578d69; 27 C++/header files plus two CMake files match the final build, as does trace binary ccb2c24b. Harness files and build metadata differ and are disclosed in the lineage report. No inference was rerun to manufacture a new result.

## 2. Frozen design and statistical methods

The device is an AMD Ryzen 9 7945HX under Windows 11, approximately 15.69 GiB reported memory, MSVC 19.44.35230 and CMake 3.31.6-msvc6. Inference uses one software thread, without CPU affinity or priority pinning. Frequency and temperature were not calibrated; snapshots do not establish constant thermal conditions. Source commit 989a21c, binary 0debf506 and build manifest 099f61fc identify the tested implementation. The analysis environment uses Python 3.12 and NumPy 2.4.2.

WikiText revision b08601e0 supplies deterministic article reconstruction and hash-based selection: 12 training articles for development and 30 test articles for the formal main study. Title/text-hash overlap checks and pinned tokenization are retained. Development chose tile 32 from 16/32/64 using 36 measurements and a predeclared 1% tie rule. Ratios of tile16/tile32 and tile64/tile32 were approximately 1.0410 and 1.3980. The budget pilot selected the full design before formal outcomes. Original slow tiled results and failed pilots remain archived.

B00 is batched prefill plus cached decode with neither W nor K; B10 enables workspace reuse, B01 blocked computation and B11 both. K uses direct matrix-vector execution for one-row decode and blocked computation for multi-row prefill. Workloads cross L in 32/128/512 with O in 32/128. Three fresh-process sessions each contain 720 measured requests and 48 development warmups, with at least 600 seconds cooling between sessions. Randomized complete blocks use balanced Latin rotations. Requests run serially, with logical state reset and fixed output length; EOS is ignored for this benchmark. Request latency includes preparation, prefill, O-1 decode steps and greedy selection, excluding model load, tokenization, display and logging. It is not interactive end-to-end first-token latency.

For each article/session, we calculate log(T_B00/T_path), average sessions within article, then give each article equal weight and exponentiate. Percentile 95% intervals use 10,000 article-cluster bootstrap draws, seed 20261203, retaining all within-article sessions/conditions. Main n is 30 articles, not 2,160 independent runs. The primary endpoint is B11/B00 at L128/O128; other workloads/comparisons are exploratory, with non-simultaneous intervals and no multiplicity-adjusted significance claims. Interaction is log(T11)-log(T10)-log(T01)+log(T00). Bootstrap follows the general resampling principle [6]; geometric averaging summarizes normalized ratios [7], not total throughput or total time saved. Neither reference establishes actual coverage for this selected workload. The 5% practical reference is 1.05, not an equivalence margin proven by a nonsignificant result.

An independent implementation recomputed 192 main and 22 mechanism numeric outputs without importing the production summarizers; maximum relative differences were 6.35e-13 and 5.46e-16, below 1e-12. A second seed is sensitivity only, never a replacement for the frozen seed. Intervals are conditional on the observed device/sessions, not uncertainty over all future dates or hardware.

## 3. Main results: a negative primary endpoint with workload dependence

Speed ratios above one favor the modified path. Values below are geometric estimates with 95% article-bootstrap intervals.

| Prompt/output | W only (B10) | K only (B01) | W+K (B11) |
|---|---|---|---|
| 32/32 | 0.9984 [0.9933, 1.0035] | 0.9664 [0.9606, 0.9727] | 0.9626 [0.9564, 0.9690] |
| 32/128 | 0.9988 [0.9930, 1.0046] | 0.9868 [0.9742, 0.9964] | 0.9901 [0.9834, 0.9967] |
| 128/32 | 0.9882 [0.9807, 0.9958] | 0.9873 [0.9813, 0.9936] | 0.9862 [0.9783, 0.9942] |
| 128/128 | 0.9925 [0.9861, 0.9990] | 0.9925 [0.9873, 0.9974] | 0.9943 [0.9876, 1.0009] |
| 512/32 | 1.0097 [1.0029, 1.0167] | 1.2795 [1.2701, 1.2882] | 1.2859 [1.2758, 1.2962] |
| 512/128 | 1.0059 [1.0003, 1.0121] | 1.2111 [1.2046, 1.2180] | 1.2096 [1.2029, 1.2163] |


The primary combined estimate is 0.994292: approximately 0.57% longer request latency as a point estimate. Its interval crosses one and lies below 1.05. This does not establish equivalence, nor a universal slowdown. B11 session-specific ratios were 0.995780, 1.000801, 0.986349; leave-one-session-out ratios ranged from 0.991053 to 0.998287. The exploratory L512 workloads show useful gains; this does not rescue the failed primary target or justify selecting a new primary endpoint.

![Figure 1. Main n=30 articles, three repeated sessions; 95% article-bootstrap intervals. The dotted line is the predeclared 1.05 practical reference. Secondary intervals are exploratory.](figures/main-formal/workload-speedups.png)

The primary log-latency interaction is -0.009317, interval [-0.017006, -0.001738]. A negative interaction describes deviation from multiplicative separate effects, not necessarily a combined gain over baseline. The exploratory L128/O32 interaction is particularly close to zero: its CI upper endpoint changes sign under the secondary seed. Monte Carlo sensitivity therefore prevents a robust sign claim for that secondary interaction.

## 4. End-to-end strategy and memory observations

E2 contains six selected articles, L32/128, O32 and three fresh-process sessions: 72 measured requests plus 24 warmups. B00 versus A speed ratios were 26.6790 [26.5351, 26.8345] at L32 and 39.2491 [38.9255, 39.5319] at L128. All paired generated-token hashes agreed.

These are comparisons of two complete implemented strategies. A repeatedly performs full-prefix computation with per-token projections; B00 performs batched prefill then cached decoding. Projection organization is confounded with cache use. The large ratios must not be advertised as an isolated causal KV-cache acceleration, or a comparison against an industrial inference library.

The independent memory probe uses one fixed article and one fresh process per cell; it has no inferential intervals or timing claim. Active B00 KV bytes equal 2 x 30 x (L+31) x 192 x 4, while reserved capacity is 45 MiB for both strategies. A has zero persistent active KV but still reserves capacity and computes temporary attention tensors.

| L | Path | Active KV (bytes) | Reserved KV (MiB) | Peak working set (MiB) |
|---|---|---|---|---|
| 32 | A | 0 | 45.00 | 519.61 |
| 32 | B00 | 2,903,040 | 45.00 | 522.51 |
| 128 | A | 0 | 45.00 | 520.70 |
| 128 | B00 | 7,326,720 | 45.00 | 529.34 |


![Figure 2. Four separate fresh-process observations. Active logical storage, reserved capacity and whole-process peak working set are different quantities; bars are observations without error intervals.](figures/mechanism-v2/cache-memory.png)

## 5. Failures, limitations and reproducibility

The old short tiled pilot had a speed ratio near 0.566 (about 1.77 times slower). A 550-record microbenchmark showed that retained scratch alone did not explain the one-row regression; the direct decode fallback addressed that path. No hardware counter evidence establishes a cache-bandwidth explanation. Formal results show that improvements remain workload dependent.

Mechanism pilot v1 timed out at 300 seconds; the pre-result, independently accepted v1.3 amendment increased only mechanism timeout to 1,200 seconds. Main session3 attempt1 was interrupted by an Application API sleep. Its entire 223-row attempt, including a sleep-spanning timing and failure, was invalidated and preserved; no rows were stitched into the accepted attempt2. Accepted sessions had no relevant power events in their checked windows. A reviewed keep-awake wrapper was added for the replacement session and subsequent work; it cannot prevent explicit user/application sleep. This operational difference remains a potential session confound, addressed descriptively by session/leave-one-session sensitivity rather than erased.

The study is restricted to one device, one model, one thread configuration and selected English workloads. It does not measure accuracy on downstream tasks, production concurrency, energy use, calibrated thermal behavior, SIMD/CUDA acceleration or industrial parity. Top-p and repetition-penalty CLI options remain unimplemented; chat uses a Python tokenizer bridge and replays the chat template across turns. Linux leak testing, a clean-machine rebuild and the user's personal mastery check remain unverified. Existing runner sleep/plausibility detection and stale intermediate status labels are documented post-study limitations; the frozen harness was not retrospectively edited.

All accepted raw rows, frozen identities, failed attempts, analysis scripts, source-data tables and separate review artifacts are linked in the evidence map and reproduction guide. Deterministic numerical analysis can be reproduced from accepted rows; timing and rendered image/PDF bytes are environment dependent. The working tree contains later harness/documentation changes; the frozen binary/source identities, not the present dirty tree alone, define the experiment. Public release has not been authorized, and complete model weights/private corpus data must not be uploaded with the project.

## 6. Contribution and references

This is an AI-assisted engineering research artifact. The user selected the objective and authorized scope; agents assisted design, implementation, execution, review and writing. Claude executed earlier development/formal runs; Codex completed memory/analysis/documents with a separate reviewer and independent statistical recomputation. Agent review is not external peer review. No claim of unaided implementation or oral-defense mastery is made. Application value rests on the evidence and on subsequent demonstrated understanding, not on a promised admission outcome.

[1] Ainslie et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. EMNLP 2023, 4895-4901. https://aclanthology.org/2023.emnlp-main.298/

[2] Su et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864. https://arxiv.org/abs/2104.09864

[3] Zhang and Sennrich. Root Mean Square Layer Normalization. NeurIPS 2019. https://arxiv.org/abs/1910.07467

[4] Hugging Face. SmolLM2-135M-Instruct model card (Apache-2.0); exact checkpoint revision in reproduction guide. https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct

[5] PyTorch 2.8 numerical accuracy notes: floating-point operations are not associative and mathematically equivalent calculations need not be bitwise identical. https://docs.pytorch.org/docs/2.8/notes/numerical_accuracy.html

[6] Efron. Bootstrap Methods: Another Look at the Jackknife. Annals of Statistics7(1),1-26,1979. https://doi.org/10.1214/aos/1176344552

[7] Fleming and Wallace. How Not To Lie With Statistics: The Correct Way To Summarize Benchmark Results. Communications of the ACM29(3),218-221,1986. https://doi.org/10.1145/5666.5673
