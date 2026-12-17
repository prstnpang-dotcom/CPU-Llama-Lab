# Research protocol v1.1 — numerical-mode amendment

Date: 2026-12-04 (Asia/Shanghai). Status: documented development amendment; **formal study NOT FROZEN / NOT AUTHORIZED TO RUN BY THIS DOCUMENT**. P2 correctness gates remain required. This revision changes the computational scope, not the original evidence. The original v1.0 plan checksum is 454381f95ab4325b5b2afd3e7f9d0ce9ab99a658027b2bed011f5d043e045313. Other design choices below are retained from that plan.

## Change and evidence basis

Original strict FP32 reductions failed the planned logits criterion on the synthetic 32- and 128-token development prefixes: 47 values at position31. Preserve evidence/numerical-failure-fp32; do not relabel it as success. Fixed-prefix projection decomposition indicated propagated hidden-state discrepancy dominated selected failing logits. One separately built candidate, FP64 accumulation inside linear projections, passed the unchanged logits criterion on those prefixes. These are development correctness observations, not a formal result or a speed-based selection. No formal performance dataset has been used to select this amendment.

The selected research mode is **fp32-storage-fp64-linear-v1**: model weights, hidden activations, KV cache and operator outputs are FP32; each linear projection multiplies converted FP64 operands and accumulates in FP64, then converts each output element to FP32. Attention score/value reductions, RMSNorm and nonlinear operations retain their explicitly implemented FP32 behavior. This is neither an all-FP64 model nor pure-FP32 arithmetic. Inspect compiler flags and the actual kernel for every build; no fast-math or unrecorded FMA contraction changes. Original **strict-fp32-v1** remains a separate diagnostic mode with its recorded failed gate.

## Research questions and matched controls

RQ1 remains the effect of workspace reuse W and blocked matrix multiplication K on request latency, including their interaction and workload dependence. All four B00/B10/B01/B11 paths must use the SAME fp32-storage-fp64-linear-v1 mode, checkpoint, token IDs, batch1, thread count, dtype boundaries, compiler settings and timing contract. A speed ratio comparing a new mixed-precision optimization with old strict-FP32 B00 is prohibited. B00 must use reasonable preallocated KV storage and batch prefill; do not manufacture a slow baseline. K preserves each output's reduction order in k; any changed accumulation semantics creates another mode and requires a new protocol.

A (no-cache recomputation) is mechanism validation, not the main optimization denominator. RQ2 reports fixed-prefix errors and token stability; it cannot call every free-generation difference after the first token divergence a floating-point error.

## Numerical and behavioral gates — unchanged thresholds

- Operator FP32 output vs independent small FP64 reference: every element abs(error) <= 1e-5 + 1e-4*abs(reference), all finite.
- Real-model logits vs pinned HF CPU FP32 eager reference: every element abs(error) <= 1e-4 + 1e-3*abs(reference), all finite. Also report maxabs, relative L2 and top1; top1 agreement does not override a failed numeric gate.
- Hidden-boundary atol1e-3/rtol1e-4 is a diagnostic smoke criterion only, not a mathematical error bound or formally justified acceptance standard. Keep every layer's absolute/relative errors. Previously observed hidden maxabs0.0146484375 must not be hidden by an aggregate PASS.
- Internal four-path fixed-prefix and generation token IDs must agree; discrepancies block output-preserving speed claims and require diagnosis.
- Batch prefill must match full recomputation and sequential decode, including nonzero cache offsets, chunk boundaries, causal future perturbation, reset and exact capacity. A loop calling decode per token does not meet the batch-prefill implementation gate.
- Model/schema/hash validation, release and Windows ASan checks, EOS/chat/context and numerical gates precede P3 performance measurement. Linux leak checking remains separate and unexecuted unless demonstrated.

## Development inputs and pilot isolation

Synthetic repeated-ID fixtures remain mechanism tests. New fluent English fixtures are original AI-assisted development prose, explicitly not independently sampled corpus documents or formal WikiText articles. Freeze text, UTF-8 SHA256, tokenizer files, token IDs and prefix hashes before the first comparison. Test every declared fixture; retain failures, do not select only favorable prefixes. Their texts can be retained locally because they contain no third-party corpus extracts. They do not replace the planned 12 WikiText train articles for workload pilot/tile selection.

Pilot planning/data acquisition can proceed during P2. Timed pilot starts only after the relevant P2 evidence is accepted. Formal runs additionally require P3 review, four paths aligned, tile/config selection completed solely on development data, immutable formal manifest/schedule and protocol hash. Formal data may be acquired and hashed without observing formal performance, but must not tune tolerances/mode/tile. Main study remains train-vs-test article-disjoint (title and normalized-text hash); no slices of a development article become independent formal samples.

## Retained experiment and analysis contract

Main endpoint L128/O128, paired B11/B00 warm-model request latency. Secondary L in {32,128,512}, O in {32,128}. Include reset/necessary preparation, prefill, O-1 decode calls and greedy; exclude loading/tokenizer/rendering/log writing. Report first workspace allocation separately. Fixed-length benchmark ignores EOS for length accounting; chat obeys EOS.

Full matrix: 30 articles × 6 shapes × 4 paths × 3 time sessions = 2160 requests. If development pilot projects >24 hours, choose the predeclared reduced matrix BEFORE seeing formal performance: 15 articles × 4 shapes (L32/128,O32/128) × 4 paths × 3 sessions = 720. No significance-driven expansion. Each article/shape/session is a complete paired block; randomize path order and balance positions. No concurrent benchmark processes. Record prior path, environment, power/background-load information, failures and 300-second timeout censoring.

Compute log(T_B00/T_B11), average sessions within article, then articles equally, exponentiate. Bootstrap articles (not tokens or repeated lengths) 10000 times, seed20261203, preserving all within-article structure. Report 95% interval, each session and leave-one-session sensitivity; three sessions cannot characterize all future dates. Retain 5% practical reference and the original interval interpretation rules; do not infer equivalence from non-significance. Interaction is log(T11)-log(T10)-log(T01)+log(T00). No cache-bandwidth explanation is called measured without suitable evidence.

## Freeze checklist and provenance

Before formal: accepted P2/P3 report; code revision plus dirty diff/source hashes; binary hash; numerical_mode; model/tokenizer/weight hashes; dataset and article manifest hashes; shapes; tile; threads; compiler/floating-point flags; allocation instrument mode off; schedule; timeout policy; analysis tests; protocol hash. Every raw run records this identity. Formal runner must fail closed if any gate/config identity is missing or mismatched. This document does not certify these checks have passed.

Protocol amendment and literature work were AI-assisted; user understanding and personal contribution remain learning gates. The experimental-design skill informed paired/blocking and pseudoreplication checks. Method-tool reference (metadata checked 2026-12-04): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner (2026), [Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents](https://doi.org/10.48550/arXiv.2609.00065). This is a workflow source, not evidence of model novelty or project performance.
