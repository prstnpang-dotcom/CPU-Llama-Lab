"""Build evidence-linked final documents from accepted result artifacts; no experiments."""
import csv, hashlib, json, shutil
from pathlib import Path

root=Path(__file__).resolve().parents[1]
def load(p): return json.loads((root/p).read_text(encoding='utf8'))
main=load('results/derived/main-formal/report.json')
mechanism=load('results/derived/mechanism-formal/report.json')
memory=[json.loads(x) for x in (root/'results/mechanism-memory-v1/raw.jsonl').read_text().splitlines()]
e3=load('evidence/verification/e3-margin-summary/report.json')
for p in ['docs/reviews/2026-12-06/memory-result-acceptance.json','docs/reviews/2026-12-06/statistical-recomputation-acceptance.json']:
    assert load(p)['status']=='PASS'
p=next(r for r in main['results'] if r['primary_endpoint'])
b=p['comparisons']['B11/B00']
def interval(entry,key='paired_geometric_speedup'):
    return f"{entry[key]:.4f} [{entry['ci95'][0]:.4f}, {entry['ci95'][1]:.4f}]"
table='| Prompt/output | W only (B10) | K only (B01) | W+K (B11) |\n|---|---|---|---|\n'
for r in main['results']:
    table+=f"| {r['L']}/{r['O']} | "+' | '.join(interval(r['comparisons'][v+'/B00']) for v in ['B10','B01','B11'])+' |\n'
memtable='| L | Path | Active KV (bytes) | Reserved KV (MiB) | Peak working set (MiB) |\n|---|---|---|---|---|\n'
for r in memory:
    memtable+=f"| {r['L']} | {r['variant']} | {r['kv_active_bytes']:,} | {r['kv_capacity_bytes']/2**20:.2f} | {r['peak_working_set_bytes']/2**20:.2f} |\n"
report=f'''# CPU-Llama-Lab: Correctness-Gated CPU Inference and Controlled Optimization

Technical report | 6 December 2026 | AI-assisted engineering research, not a peer-reviewed publication.

## Abstract

We implemented a checkpoint-specific C++17 CPU inference engine and evaluated workspace reuse (W) and blocked linear computation (K) using a frozen paired factorial design. Across 30 WikiText articles, six prompt/output workloads and three recorded sessions, 2,160 accepted requests supported an article-cluster analysis. At the predeclared primary workload, L128/O128, the combined path had a baseline/path speed ratio of {interval(b)} (95% percentile interval), providing no evidence of the targeted 5% gain. Longer prompts showed exploratory gains, while shorter workloads could regress. Separate experiments covered 72 end-to-end recomputation/cached-generation requests and four fresh-process memory observations. The project contributes inspectable implementation, correctness gates, retained failures and a reproducible empirical investigation; it does not introduce a new model or claim general hardware superiority.

## 1. System and numerical verification

The target is SmolLM2-135M-Instruct at revision 5a33ba10: 30 layers, hidden size 576, nine query heads, three KV heads of dimension 64, intermediate size 1536 and tied input/output embeddings. The core implements embedding, RMSNorm, SwiGLU, RoPE, causal GQA, batched Prefill, incremental Decode and explicit KV state in C++. Python handles weight export, tokenizer/chat bridging and reference verification, not the model forward computation. No GPU or CUDA is needed. GQA, RoPE and RMSNorm are established methods [1-3]; implementation is not architectural novelty.

The research mode uses FP32 storage/activations/cache and FP64 products and reductions for linear layers, returning FP32 outputs. It is neither pure FP32 arithmetic nor an entirely FP64 network. The retained strict-FP32 path failed an unchanged real-logit criterion, including 47 discrepant values at one position despite matching top-1 tokens. This failure motivated the separately named numerical mode before formal performance collection; thresholds were not relaxed.

The real-model criterion is absolute error <= 1e-4 + 1e-3 times absolute reference, with finite outputs required. All 32 development fixture/path combinations passed, with largest final-logit discrepancy {e3['max_epsilon']:.12g}. Earlier hidden-boundary diagnostics included a 0.0146484375 maximum discrepancy; final-logit agreement is not a guarantee at every internal boundary. Windows ASan evidence covers 12 accepted combinations, not Linux leak freedom or exhaustive correctness. The final harness regression run passed 74 tests.

E3 summarizes 2,560 correlated position/path entries from four original AI-assisted texts at nested lengths 32/128 and four paths. Every entry matched reference top-1 and satisfied margin > 2 epsilon; no token flip was observed. This sufficient condition is not necessary and is not a new theorem. These entries are coverage, not 2,560 independent examples. Historical manifest bytes were reconstructed from embedded JSON with the original Windows serialization and matched hash 02578d69; 27 C++/header files plus two CMake files match the final build, as does trace binary ccb2c24b. Harness files and build metadata differ and are disclosed in the lineage report. No inference was rerun to manufacture a new result.

## 2. Frozen design and statistical methods

The device is an AMD Ryzen 9 7945HX under Windows 11, approximately 15.69 GiB reported memory, MSVC 19.44.35230 and CMake 3.31.6-msvc6. Inference uses one software thread, without CPU affinity or priority pinning. Frequency and temperature were not calibrated; snapshots do not establish constant thermal conditions. Source commit 989a21c, binary 0debf506 and build manifest 099f61fc identify the tested implementation. The analysis environment uses Python 3.12 and NumPy 2.4.2.

WikiText revision b08601e0 supplies deterministic article reconstruction and hash-based selection: 12 training articles for development and 30 test articles for the formal main study. Title/text-hash overlap checks and pinned tokenization are retained. Development chose tile 32 from 16/32/64 using 36 measurements and a predeclared 1% tie rule. Ratios of tile16/tile32 and tile64/tile32 were approximately 1.0410 and 1.3980. The budget pilot selected the full design before formal outcomes. Original slow tiled results and failed pilots remain archived.

B00 is batched prefill plus cached decode with neither W nor K; B10 enables workspace reuse, B01 blocked computation and B11 both. K uses direct matrix-vector execution for one-row decode and blocked computation for multi-row prefill. Workloads cross L in 32/128/512 with O in 32/128. Three fresh-process sessions each contain 720 measured requests and 48 development warmups, with at least 600 seconds cooling between sessions. Randomized complete blocks use balanced Latin rotations. Requests run serially, with logical state reset and fixed output length; EOS is ignored for this benchmark. Request latency includes preparation, prefill, O-1 decode steps and greedy selection, excluding model load, tokenization, display and logging. It is not interactive end-to-end first-token latency.

For each article/session, we calculate log(T_B00/T_path), average sessions within article, then give each article equal weight and exponentiate. Percentile 95% intervals use 10,000 article-cluster bootstrap draws, seed 20261203, retaining all within-article sessions/conditions. Main n is 30 articles, not 2,160 independent runs. The primary endpoint is B11/B00 at L128/O128; other workloads/comparisons are exploratory, with non-simultaneous intervals and no multiplicity-adjusted significance claims. Interaction is log(T11)-log(T10)-log(T01)+log(T00). The 5% practical reference is 1.05, not an equivalence margin proven by a nonsignificant result.

An independent implementation recomputed 192 main and 22 mechanism numeric outputs without importing the production summarizers; maximum relative differences were 6.35e-13 and 5.46e-16, below 1e-12. A second seed is sensitivity only, never a replacement for the frozen seed. Intervals are conditional on the observed device/sessions, not uncertainty over all future dates or hardware.

## 3. Main results: a negative primary endpoint with workload dependence

Speed ratios above one favor the modified path. Values below are geometric estimates with 95% article-bootstrap intervals.

{table}

The primary combined estimate is {b['paired_geometric_speedup']:.6f}: approximately {(1/b['paired_geometric_speedup']-1)*100:.2f}% longer request latency as a point estimate. Its interval crosses one and lies below 1.05. This does not establish equivalence, nor a universal slowdown. B11 session-specific ratios were {', '.join(f'{v:.6f}' for v in b['per_session'].values())}; leave-one-session-out ratios ranged from {min(b['leave_one_session_out'].values()):.6f} to {max(b['leave_one_session_out'].values()):.6f}. The exploratory L512 workloads show useful gains; this does not rescue the failed primary target or justify selecting a new primary endpoint.

![Figure 1. Main n=30 articles, three repeated sessions; 95% article-bootstrap intervals. The dotted line is the predeclared 1.05 practical reference. Secondary intervals are exploratory.](figures/main-formal/workload-speedups.png)

The primary log-latency interaction is {p['interaction_log_latency']['estimate']:.6f}, interval [{p['interaction_log_latency']['ci95'][0]:.6f}, {p['interaction_log_latency']['ci95'][1]:.6f}]. A negative interaction describes deviation from multiplicative separate effects, not necessarily a combined gain over baseline. The exploratory L128/O32 interaction is particularly close to zero: its CI upper endpoint changes sign under the secondary seed. Monte Carlo sensitivity therefore prevents a robust sign claim for that secondary interaction.

## 4. End-to-end strategy and memory observations

E2 contains six selected articles, L32/128, O32 and three fresh-process sessions: 72 measured requests plus 24 warmups. B00 versus A speed ratios were {interval(mechanism['results'][0],'paired_geometric_speedup_B00_over_A')} at L32 and {interval(mechanism['results'][1],'paired_geometric_speedup_B00_over_A')} at L128. All paired generated-token hashes agreed.

These are comparisons of two complete implemented strategies. A repeatedly performs full-prefix computation with per-token projections; B00 performs batched prefill then cached decoding. Projection organization is confounded with cache use. The large ratios must not be advertised as an isolated causal KV-cache acceleration, or a comparison against an industrial inference library.

The independent memory probe uses one fixed article and one fresh process per cell; it has no inferential intervals or timing claim. Active B00 KV bytes equal 2 x 30 x (L+31) x 192 x 4, while reserved capacity is 45 MiB for both strategies. A has zero persistent active KV but still reserves capacity and computes temporary attention tensors.

{memtable}

![Figure 2. Four separate fresh-process observations. Active logical storage, reserved capacity and whole-process peak working set are different quantities; bars are observations without error intervals.](figures/mechanism/cache-memory.png)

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
'''
summary=f'''# CPU-Llama-Lab: Research Summary

6 December 2026 | AI-assisted technical project, not a peer-reviewed publication.

## Question and implementation

Can workspace reuse and blocked linear computation improve request latency in a small, correctness-gated CPU Transformer engine? The project implements SmolLM2-135M-style inference in C++17: GQA, RoPE, RMSNorm, SwiGLU, KV state, batch prefill and incremental decode. Python supplies tokenizer/export/reference bridges. The research mode retains FP32 storage with FP64 linear products/reductions; it is not pure FP32 inference.

## Research design

The frozen paired factorial study has 30 WikiText test articles, six prompt/output workloads, four paths and three repeated sessions on one Windows CPU: 2,160 measured requests plus 144 warmups. Tile32 was selected using separate development articles before formal results. Article-cluster bootstrap intervals use 10,000 draws and fixed seed20261203. Independent recomputation checked 192 main and22 mechanism numeric outputs within1e-12 relative error.

## Findings

- Primary L128/O128 B11/B00 speed ratio: {interval(b)} (95% interval). No evidence for the predeclared5% gain; this is not an equivalence result.
- Exploratory longer-prompt workloads show approximately1.21-1.29x ratios; shorter workloads can regress. Benefits depend on workload.
- Separate A/B00 strategy comparison: {mechanism['results'][0]['paired_geometric_speedup_B00_over_A']:.2f}x and {mechanism['results'][1]['paired_geometric_speedup_B00_over_A']:.2f}x at L32/128,O32. These combine batching and caching effects, not isolated causal KV speedups.
- Four independent-process memory observations distinguish45MiB reserved KV capacity from2,903,040/7,326,720 active bytes in B00. A reserves the same capacity despite zero persistent activeKV.
-32 development fixture/path logit checks passed unchanged thresholds; all2,560 correlated position/path entries matched top1. Windows ASan and74 final harness tests passed within their documented scope.

## Why the negative results matter

The original strict-FP32 numerical failure, slow tiled pilot, timed-out mechanism pilot and invalidated sleep-interrupted formal attempt remain available. A whole replacement session was used; no failed rows were selectively spliced. A near-zero secondary interaction interval is seed-sensitive and is reported without a robust sign claim. This separates verified evidence from an attractive optimization story.

## Limits and contribution

One device/model, selected English articles, no affinity/thermal control, no independent-date generalization, no industrial-framework comparison. Windows ASan does not establish Linux leak freedom. Clean-machine reproduction and the user's personal explanation/implementation mastery remain separate pending checks. AI agents supported design, code, experiments, review and writing; no unaided-authorship claim is made. The project demonstrates an auditable engineering-research workflow, not a new architecture or published research result.

## Evidence and next steps

See report-en.pdf, reproduce.md, report-evidence-map.md, claims.csv and AI_USAGE.md. Frozen raw records and independent reviews support every empirical claim. The immediate learning task is to reproduce analysis and explain the primary negative finding, paired bootstrap and E2 confound. Future quantization/SIMD/CUDA/batching work would require new correctness gates and a new protocol. GitHub publication requires user confirmation.
'''
snapshot=root/'evidence/final/pre-final-documents'
snapshot.mkdir(parents=True,exist_ok=False)
def write(rel,text):
    path=root/rel
    if path.exists(): shutil.copy2(path,snapshot/rel.replace('/','__'))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(text,encoding='utf8')
write('docs/report-en.md',report)
write('docs/summary-en.md',summary)
write('docs/AI_USAGE.md','''# AI assistance and personal contribution boundary

The user selected the graduate-application/research objective, authorized CPU scope and directed continuation. No evidence currently establishes independent implementation of every module or successful oral defense.

AI agents assisted experimental design, implementation, debugging, execution, research support and writing. Claude Code executed earlier development and formal experiments. On6December2026 the user authorized Codex to complete memory measurements, analyses and reports. A separate Codex review agent checked memory results and independently recomputed statistics without importing the production summarizers. Root executed analyses and wrote documents. Two support agents later reached platform limits; their completed evidence was retained, and root continued execution.

Independent agent review is an engineering validation layer, not external peer review, independent human authorship or evidence of user mastery. The final learning-checkpoint remains pending. No claim of a novel Transformer architecture, peer-reviewed publication, sole authorship or industrial performance is authorized. CV wording must retain AI assistance and project-level results until the user demonstrates personal contributions.
''')
write('docs/cv-project-descriptions.md',f'''# Evidence-backed CV project descriptions

Use as project-level, AI-assisted descriptions. Personal module ownership and oral-defense mastery are pending; do not add "independently built". Claim IDs map to claims.csv.

## Concise / 精简

**English:** CPU-Llama-Lab — AI-assisted C++ CPU inference research project; implemented and validated a SmolLM2 inference pipeline and evaluated optimizations through2,160 paired requests, retaining a negative primary result and reproducible evidence. [ENG01,NUM01,FORMAL01,METHOD01]

**中文：** CPU-Llama-Lab：AI辅助的C++大模型CPU推理研究项目，完成SmolLM2推理链路与正确性验证，通过2,160次配对请求评估优化，保留主指标未改善的负结果及可复现证据。[ENG01,NUM01,FORMAL01,METHOD01]

## Medium / 中等

**English:** Developed an AI-assisted C++17 CPU inference study covering GQA, RoPE, KV caching and batch prefill/decode. Evaluated workspace reuse and blocked kernels in a frozen30-article factorial design with article-cluster bootstrap and independent recomputation. The primary speed ratio was0.9943 (95%CI0.9876-1.0009), with workload-dependent exploratory gains; documented numerical failures and recovery evidence. [ENG01,NUM01,NUM02,METHOD01,FORMAL01]

**中文：** 在AI辅助下开展C++17 CPU推理工程研究，覆盖GQA、RoPE、KV Cache和批量Prefill/Decode；以30篇文章的冻结因子设计评估工作区复用和分块内核，采用文章级bootstrap并独立重算。主指标速度比0.9943（95%区间0.9876–1.0009），如实报告负结果、负载差异、数值失败与恢复证据。[ENG01,NUM01,NUM02,METHOD01,FORMAL01]

## Detailed / 详细

**English:** Built an AI-assisted, correctness-gated C++17 inference research artifact for SmolLM2-135M, using FP32 storage with FP64 linear accumulation. Retained the strict-FP32 failure and verified32 development fixture/path comparisons. Completed a predeclared2,160-request paired factorial study,72 additional strategy-comparison requests and4 fresh-process memory observations; used10,000 article-cluster bootstrap draws and a separate independent recomputation. Distinguished a negative primary endpoint from exploratory long-prompt gains, and separated active KV storage from reserved capacity. Produced a technical report, source-data figures and reproduction guide with explicit AI-contribution and single-device limitations. [ENG01,NUM01,NUM02,METHOD01,FORMAL01,E201,MEM01]

**中文：** 在AI辅助下构建面向SmolLM2-135M的C++17 CPU推理研究项目，采用FP32存储及FP64线性累加；保留严格FP32失败证据并完成32组开发集数值对齐。完成预先声明的2,160次配对因子实验、72次策略比较及4项独立进程内存观测，使用10,000次文章级bootstrap和独立复算。区分主指标负结果与长Prompt探索性收益，核对KV活跃量和预留容量，产出技术报告、数据关联图表与复现说明，并明确AI贡献及单设备限制。[ENG01,NUM01,NUM02,METHOD01,FORMAL01,E201,MEM01]
''')
claimpath=root/'docs/claims.csv'
with claimpath.open(encoding='utf8',newline='') as f: claims=list(csv.DictReader(f)); fields=list(claims[0])
for r in claims:
    if r['claim_id']=='METHOD01': r.update(status='SUPPORTED_FORMAL',scope='Frozen factorial design;30article clusters and three repeated sessions; bootstrap10000 seed20261203; not independent dates',evidence='evidence/freezes/main-v1/freeze.json; evidence/verification/formal-analysis-recompute/comparison.json')
    if r['claim_id']=='FORMAL01': r.update(claim='Primary B11/B00 speed ratio0.9942916653,95%CI[0.9875875436,1.0008510795];5% target not supported',status='SUPPORTED_FORMAL',evidence='results/derived/main-formal/report.json; docs/reviews/2026-12-06/statistical-recomputation-acceptance.json',scope='One device,30selected articles; secondary long-prompt gains exploratory',personal_contribution_limit='AI-assisted execution and analysis; user mastery pending')
    if r['claim_id']=='E201': r.update(claim='End-to-end A/B00 ratios26.678995 and39.249056 atL32/128,O32',status='SUPPORTED_FORMAL',evidence='results/derived/mechanism-formal/report.json; docs/reviews/2026-12-06/statistical-recomputation-acceptance.json',scope='Six selected articles; batching and cache use confounded; not isolated causal cache gain',personal_contribution_limit='AI-assisted experiment; no independent user implementation claim')
claims.append(dict(zip(fields,['MEM01','Four fresh processes distinguish active KV from45MiB reserved capacity','SUPPORTED_DESCRIPTIVE','results/mechanism-memory-v1/raw.jsonl; docs/reviews/2026-12-06/memory-result-acceptance.json','One article, four cells, no timing or inferential memory claim','AI-assisted measurement; user explanation pending'])))
shutil.copy2(claimpath,snapshot/'docs__claims.csv')
with claimpath.open('w',encoding='utf8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(claims)
write('docs/report-evidence-map.md','''# Final claim-to-evidence map

| Report claim | Primary artifact | Separate check / limit |
|---|---|---|
| Main2160+144 accepted | results/main-formal-v1/accepted_sessions.json | docs/reviews/2026-12-06/main-formal-result-acceptance.json |
| E2 72+24 accepted | results/mechanism-formal-v1/accepted_sessions.json | docs/reviews/2026-12-06/mechanism-formal-result-acceptance.json |
| Main ratios/CIs/session/interaction | results/derived/main-formal/report.json | evidence/verification/formal-analysis-recompute/comparison.json |
| E2 strategy ratios/CIs | results/derived/mechanism-formal/report.json | same independent recomputation; E2confound disclosed |
| Memory4cells | results/mechanism-memory-v1/raw.jsonl | docs/reviews/2026-12-06/memory-result-acceptance.json |
| E3 2560positions and lineage | evidence/verification/e3-margin-summary/report.json | originalcomparison/margin hashes and reconstructedhistoricalmanifest; correlatedcoverage |
|32logitchecks/ASan12 | docs/reviews/2026-12-04/formal-prerequisites.json | originalbuild/ASan/naturalcomparison evidence bound within |
|74harness tests | evidence/verification/final-tests/stderr.txt | stdout and exit captured in WORK_LOG/final verification |
| Negative pilot/tile selection | results/derived/pilot-smoke-v1/report.json; results/derived/tile-selection-v1/report.json | retained development studies, not formal primary result |
| Sleep-invalidated attempt | results/main-formal-v1/session-3-attempt-1 | docs/reviews/2026-12-05/sleep-recovery-acceptance.json |
| Figures | docs/figures/*/provenance.json and plotted-values.* | source hashes and numeric values; renderedbytes environmentdependent |
| Claim wording / ownership | docs/claims.csv; docs/AI_USAGE.md | user mastery remains NOT_ESTABLISHED |

Paths are relative to the repository root. Full hashes are in the artifact JSON files and final manifest. No future/planned experiment is used as evidence.
''')
old=(root/'README.md').read_text(encoding='utf8')
write('README.md',f'''# CPU-Llama-Lab

AI-assisted C++17 CPU inference engineering research for SmolLM2-135M. No CUDA required.

## Verified results

Main study:2,160 requests+144warmups; primaryL128/O128 B11/B00 **{interval(b)}** (95%article-bootstrap interval), no evidence for5%gain. Longer-prompt gains are exploratory. Separate strategy study72+24 and4fresh-process memory observations are accepted; statistics independently recomputed. Personal mastery remains unverified.

## Deliverables

- [Research report](docs/report-en.md) / [PDF](docs/pdf/report-en.pdf)
- [Summary](docs/summary-en.md) / [PDF](docs/pdf/summary-en.pdf)
- [Reproduction guide](docs/reproduce.md)
- [Evidence map](docs/report-evidence-map.md), [claims](docs/claims.csv), [AI disclosure](docs/AI_USAGE.md)
- [Chinese/English CV descriptions](docs/cv-project-descriptions.md)
- [Live checkpoint](docs/coordination/CURRENT_CHECKPOINT.md)

The frozen binary/source identities define the completed experiments. Do not overwrite evidence builds or rerun accepted studies merely to inspect them. See the reproduction guide for fresh output commands. Public GitHub upload requires confirmation.

## CPU chat and checks

```powershell
.venv/Scripts/python.exe scripts/export_weights.py --out models/smollm2-fp32 --verify-only
.venv/Scripts/python.exe scripts/chat.py --max-new-tokens 64
.venv/Scripts/python.exe -m unittest discover -s tests -p 'test_*.py'
```

Chat supports /reset,/quit, greedy and temperature/top-k sampling. It uses a Python tokenizer bridge and replays the full template each turn; top-p and repetition penalty are not implemented. The accepted research numerical mode is FP32 storage/FP64 linear accumulation. The original strict-FP32 path has a retained numerical failure. WindowsASan is not a Linux leak check.
''')
print('DOCUMENTS_WRITTEN; final independent document and PDF review still required')
