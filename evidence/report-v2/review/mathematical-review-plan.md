# Document-only mathematical review plan

Scope: deepen explanations of already retained observations. No new benchmark, inference, original-test execution, frozen-source edit, or change to the original 100-file delivery manifest. This is not a new preregistration or an independent performance replication.

## Performance estimand and percentage checks

- Define speed ratio S = T_baseline/T_variant. A ratio above one favors the variant. The reported study uses an equal-article geometric mean of paired ratios, not a ratio of arithmetic total times.
- The reciprocal describes the geometric relative latency: relative latency change = 100(1/S - 1) percent. It is not exactly 100(1 - S). A transformed interval [L,U] becomes [100(1/U-1), 100(1/L-1)], reversing endpoints.
- For throughput with fixed O, O/T has reciprocal latency for that individual request. Do not equate the study's geometric ratio to aggregate tokens divided by aggregate runtime, nor sum normalized ratios.
- Prefill predicts output token 1. Generating O output tokens consumes O-1 additional decode inputs. The last generated token is not fed back in the measured request. Request timing also includes reset/setup and greedy selection. Do not present prefill timing as the complete user-visible TTFT.
- Amdahl S = 1/[(1-f)+f/a], assuming a baseline time fraction f, isolated acceleration a, and unchanged other costs. For hypothetical f=.01, a tending to infinity gives 1/.99, approximately 1.010101. This is explanatory only. Allocation-call counts are not elapsed time shares; 126/12660 does not identify f. Extra overhead or changed memory behavior can invalidate the isolated-cost model.
- Cache-complexity derivations must distinguish projection work from attention work. Cached decode removes repeated historical projections but still attends to growing history. The actual A and B00 paths also differ in batching/projection organization, so measured E2 ratios do not identify an isolated causal cache effect.

## Tensor and KV checks

- Check all dimensions against the checkpoint: D=576, Hq=9, Hkv=3, dh=64, F=1536, layers=30. Q width=576, K/V width=192. GQA grouping ratio=3, but this does not imply all compute or total process memory is three times smaller.
- KV active storage = 2 * layers * n * Hkv * dh * bytes_per_element = 46,080n bytes for FP32. With O=32, n=L+31; L32 gives 2,903,040 and L128 gives 7,326,720 bytes. Capacity n=1024 gives 47,185,920 bytes =45 MiB (binary units).
- A reports zero persistent active cache while still reserving the capacity. Temporary attention tensors and process working set remain nonzero. Peak process memory includes model, allocator and operating-system behavior.
- RoPE pairing/convention, position offsets and tensor orientation must match the implementation, not an arbitrary equivalent-looking formula. Distinguish the abstract rotation from the exact split-half convention.
- Attention scaling is sqrt(dh), and masks for cached chunks use absolute positions. Stable softmax subtracts the maximum within the permitted key range. RMSNorm uses mean square, not centered variance; SwiGLU is SiLU(gate projection) times up projection before down projection.

## Statistics checks

- For workload w and path v, r_ds=log(T00,ds/Tv,ds), article mean m_d=(1/3) sum_s r_ds, theta=(1/D) sum_d m_d, S=exp(theta). The balanced design makes equal session weighting explicit.
- Bootstrap samples D article indices with replacement; all paired paths and all observed sessions for each selected article stay together. B=10,000 and seed20261203 are fixed. Use the actual NumPy index/quantile algorithm when reproducing exact values; an analytical approximation is not claimed to reproduce those endpoints.
- Bootstrap intervals are conditional on selected articles/device/recorded sessions. Deterministic selection is not a probability sample of all prompts. The E2 six-article interval is particularly limited; no universal coverage guarantee follows from citing general bootstrap theory.
- Primary endpoint is only B11/B00 at128/128. Secondary intervals are non-simultaneous/exploratory. CI crossing1 is not equivalence. The1.05 practical threshold is not a retrospectively chosen target.
- Interaction I=mean log(T11*T00/(T10*T01)). For matched aggregation, S11=S10*S01*exp(-I). Negative interaction is less latency than multiplicative separate effects predict, not necessarily a combined gain versus baseline or a causal hardware mechanism.
- LOSO removes one recorded session, retains the same articles, and averages the remaining two. It is a sensitivity analysis, not new independent validation or an estimate over future dates.
- Secondary-seed sensitivity remains separately labeled. The near-zero128/32 interaction endpoint changes sign; do not choose the favorable seed or redefine the primary result.

## Numerical proof checks

- Let z be the reference logits, y the tested logits, epsilon=max_j|y_j-z_j|, a the unique reference maximizer, and margin=z_a-max_{j!=a}z_j. For each j!=a, y_a-y_j >= z_a-z_j-2epsilon >= margin-2epsilon. Strict margin>2epsilon therefore preserves the unique argmax.
- Equality may permit a tie; a reference tie invalidates a unique-argmax claim. Failing the sufficient condition does not imply a flip. Matching argmax does not prove small full-vector error or matched sampling distributions.
- Define relative L2 denominator and behavior at a zero reference norm. Mixed absolute/relative per-element tolerance is different from a global relative-L2 criterion.
- A linear FP64 accumulator with FP32 operands/storage/output is not an FP64 network or exact truth. FP32 rounding and non-linear operations remain. Standard gamma_n floating-point bounds require assumptions (finite values, no exceptional overflow/underflow effects, specified operation order); they are not a measured whole-network bound.
- Formal timing paths and retained diagnostic paths must keep the verified binary/source lineage. Historical manifest reconstruction with a matching digest is evidence of matching bytes, not discovery of an original file or a new inference run.

## Document acceptance evidence

- Each real worked example links to exact frozen/accepted source rows, condition and unit. Hypothetical examples are explicitly separate.
- New numeric-verification artifacts identify their script and input hashes; arithmetic-only examples do not claim a new experiment.
- New report/math appendix and PDFs retain negative primary results, all material limitations, AI assistance and pending personal mastery.
- Readable equations: define every symbol and index; label axes and units; avoid page-split proofs or clipped matrices. Cite primary sources only for their actual contribution.
