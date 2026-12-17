# Related work: source-grounded implementation brief

Checked 2026-12-03. This is a focused source screen, not a systematic literature review or a claim of novelty. Paper metadata/abstracts and selected methods were read; full-paper/figure review and published experiments have NOT been independently reproduced.

| Source | Established contribution / relevance | Reading depth | Project boundary |
|---|---|---|---|
| Ainslie et al., EMNLP 2023, [GQA](https://aclanthology.org/2023.emnlp-main.298/) | Intermediate number of KV heads between MQA and MHA; paper also investigates uptraining. | Publisher metadata, abstract, PDF §2.1–2.2 | Implement checkpoint-defined GQA; do not claim training recipe reproduction or architecture invention. |
| Su et al., [RoFormer](https://arxiv.org/abs/2104.09864), arXiv v5 | Rotary position embedding connects absolute rotations with relative-position dependence in attention. | Metadata, abstract, HTML §3.1–3.2 | Match checkpoint layout and absolute cache positions; no evidence here of improved model quality or extrapolation. |
| Zhang and Sennrich, [RMSNorm](https://arxiv.org/abs/1910.07467), 2019 | Normalization based on root mean square rather than mean-centering. | Metadata, abstract, HTML §4 Eq.4 | Implement inference operation with checkpoint epsilon; do not reuse reported training speed as our inference result. |
| [SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/5a33ba103645800d7b3790c4448546c1b73efc71) | Actual model/config/tokenizer target | Downloaded fixed config, model card and tokenizer config; model listing inspected | BF16 weights expanded to FP32 do not recover original training precision. Model card declares Apache-2.0. |
| [llama2.c](https://github.com/karpathy/llama2.c) | Small pure-C inference implementation useful as an architectural comparison | Repository overview; no code audit or reproduction | Our C++ implementation is not automatically novel because it is small. Copying code requires explicit provenance/license review. |
| [llama-bench](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md) | Existing benchmark separates prompt processing and token generation and exposes thread/repetition settings | README interface | External comparison optional; freeze commit/config before execution; never compare unlike precisions as a fair speedup. |
| [PyTorch numerical accuracy](https://docs.pytorch.org/docs/2.8/notes/numerical_accuracy.html) | Relevant reference for floating-point differences | Root independently read PyTorch2.8 official page on2026-12-04: non-associativity, batched vs sliced computations, intermediate overflow | Reference framework is not exact mathematical truth; freeze installed version and compare fixed prefixes. This does not excuse failure of the predeclared project tolerances. |

## Selected-method evidence

GQA §2.2 defines groups sharing one K/V head and includes MQA/MHA as limiting cases. Its checkpoint conversion includes uptraining; our unchanged pretrained checkpoint does not reproduce that training experiment. RoFormer §3.1–3.2 rotates projected Q/K to encode relative displacement through their inner product; the paper default theta and pair layout are not a substitute for the checkpoint configuration. RMSNorm §4 removes mean-centering; our epsilon and bias behavior must follow the actual model implementation. These are method checks, not a complete paper evaluation.

## Immediate research actions

1. Verify the known shape/stride matrix example and failure behavior before adding operators.
2. Compare split-half RoPE at nonzero positions, GQA head mapping, and causal future perturbations on synthetic inputs.
3. Only after actual-model alignment, study workspace reuse × blocked matmul with the existing paired 2×2 protocol. The experimental contribution is measurement and diagnosis in a declared environment, not invention of GQA/RoPE/cache.
4. Read full original methods before writing final report descriptions. No paper-derived performance percentage is a project result.

分析采用 norman-paper-reading 技能｜作者：N同学｜小红书：N同学｜B站/抖音：耐心的N同学
Analysis performed using the norman-paper-reading skill | Author: N同学 | Xiaohongshu: N同学 | Bilibili/Douyin: 耐心的N同学

## Statistical-method sources checked2026-12-04

- B. Efron (1979), Bootstrap Methods: Another Look at the Jackknife, Annals of Statistics7(1),1-26, DOI https://doi.org/10.1214/aos/1176344552. Read original-paper abstract and Section2 through the empirical-distribution resampling procedure in the University of Washington hosted original PDF: https://sites.stat.washington.edu/courses/stat527/s14/readings/ann_stat1979.pdf . This supports the bootstrap principle. The project's article-cluster choice is its explicit design choice, not a claim that this paper proves coverage for three sessions or this sample size.
- Philip J. Fleming and John J. Wallace (1986), How not to lie with statistics: the correct way to summarize benchmark results, Communications of the ACM29(3),218-221, DOI https://doi.org/10.1145/5666.5673. Read original four-page paper's Rules2/3 and examples using the UNSW-hosted original PDF: https://cgi.cse.unsw.edu.au/~cs9242/20/papers/Fleming_Wallace_86.pdf . It distinguishes normalized-ratio summaries from meaningful totals of raw runtimes. Our paired geometric speed ratio is a declared estimand; it is not total throughput or a justification for hiding per-workload variation. ACM web retrieval failed; the original-paper copy was accessible.

## Matrix-kernel background checked by root2026-12-04

Kazushige Goto and Robert A. van de Geijn (2008), Anatomy of High-Performance Matrix Multiplication, ACM Transactions on Mathematical Software34(3),Article12, DOI https://doi.org/10.1145/1356052.1356053 . Author-hosted original PDF: https://www.cs.utexas.edu/~flame/pubs/GotoTOMS.pdf . Root read the abstract/introduction and shape-taxonomy excerpts. This is background for shape-aware, layered matrix-kernel design, not evidence that CPU-Llama-Lab implements GotoBLAS or measured cache/TLB behavior. Its performance results are not project results. The frozen bounded kernel selection is unchanged.
