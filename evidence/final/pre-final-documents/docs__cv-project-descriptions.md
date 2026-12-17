# CV wording: evidence-limited working versions

> **PRE-RESULT (historical as of 2026-12-06).** It contains no formal findings. Evidence-linked bilingual variants will be produced in step 9 of `docs/coordination/REMAINING_EXECUTION.md`.

These drafts describe verified engineering work and explicitly retain AI assistance. Final formal research findings will be added only after acceptance. They are not evidence that the user has independently implemented or can orally defend every module; personal learning checks remain pending. Do not replace the wording with “independently built” or a claimed speedup without supporting evidence.

## Concise / 精简版

**English:** CPU-Llama-Lab — an AI-assisted C++ CPU inference project implementing a fixed LLaMA-style checkpoint, KV caching and batch prefill, with reference-aligned numerical tests and reproducible experimental tooling.

**中文：** CPU-Llama-Lab：在 AI 辅助协作下构建 C++ CPU 推理项目，实现固定 LLaMA 风格模型的 KV Cache 与批量 Prefill，建立参考数值对齐和可复现实验流程。

## Medium / 中等版

**English:** Developed an AI-assisted C++ CPU inference research project covering GQA, RoPE, RMSNorm, KV caching and batch prefill. Established fixed-checkpoint reference tests, retained and diagnosed an original numerical failure, and designed paired workspace/kernel experiments with article-level bootstrap analysis and explicit execution gates.

**中文：** 在 AI 辅助协作下开展 C++ CPU 大模型推理研究项目，覆盖 GQA、RoPE、RMSNorm、KV Cache 与批量 Prefill；建立固定权重的参考数值对齐，保留并定位原始数值失败，设计 workspace 与分块计算的配对实验、文章级 bootstrap 分析及执行门禁。

## Detailed / 详细版

**English:** Built an AI-assisted, checkpoint-specific C++ CPU inference engine and a controlled research workflow for workspace reuse and blocked linear computation. Validated all32 development fixture-path combinations against a pinned Hugging Face reference under unchanged logit tolerances, with exact agreement across runtime paths. Investigated an initial strict-FP32 failure and adopted a declared FP32-storage/FP64-linear-reduction mode. Implemented version-bound data selection, randomized paired schedules, article-cluster resampling and fail-closed session validation; formal performance conclusions remain pending.

**中文：** 在 AI 辅助协作下构建面向固定 checkpoint 的 C++ CPU 推理内核及 workspace 复用、分块线性计算的受控研究流程。32 个开发样例与运行路径组合均通过固定 Hugging Face 参考的原定 logits 容差，路径间输出逐值一致；定位初始严格 FP32 模式的数值失败，明确采用 FP32 存储与 FP64 线性累加模式。实现版本绑定的数据选择、随机配对调度、文章级重采样和失败即停止的会话校验；正式性能结论尚待完成。

The final detailed version must replace the pending-results sentence with the actual accepted estimate and uncertainty, including a slowdown or inconclusive interval if that is the observed outcome. A technical report is not a publication.
