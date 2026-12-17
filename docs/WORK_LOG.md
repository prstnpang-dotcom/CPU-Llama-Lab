# Work log
## 2026-12-03 P0/P1 implementation
Read approved research plan, tooling assessment, handoff, planning log and related memory note. User authorized development in current chat. Existing MSVC/CMake reused; no system installation.
Implemented owning 1–3D tensor, overflow and index checks, fixed-order FP32 matmul, stdin CLI, independent Python arithmetic cases and CTest.
Commands: scripts/build.ps1; scripts/doctor.py --out evidence/environment.json; scripts/verify.py --suite tiny --out evidence/verification/skill-proof; scripts/build.ps1 -Preset asan.
Observed: release and ASan CTest 2/2; Python 12 cases PASS. Retained build transcripts under evidence/verification/build and source/binary hashes in skill-proof/report.json.
Failure: initial ASan executables could not locate runtime DLL (0xc0000135); fixed process-local PATH in build.ps1, added /DEBUG; rerun passed. Windows ASan does not prove absence of leaks; Linux leak checks NOT_RUN.
Independent review found finite inputs can overflow to infinity; CLI now rejects nonfinite output before serialization, with regression case. This validation stays outside future timed kernel boundaries and must be symmetric across variants.
No pretrained C++ forward/chat/performance experiments yet. P1 independent review pending. User learning/independent reproduction not observed. Implementation and execution were agent-assisted.

## 2026-12-03 P2 implementation and review corrections
Added RMSNorm, stable SwiGLU/softmax, split-half RoPE, fixed-model weight loader, GQA incremental decode, reset, sequential prefill, independent layer-major full forward, greedy token server and Python multi-turn chat.
Real 5-token HF smoke: max abs 8.3923e-5, relative L2 2.3592e-6, 5/5 argmax matched (exploratory; not a frozen tolerance study). Research agent extends this independently.
Review fixed NaN-blind test assertions, RMS sum overflow, full tensor shape validation, decode internal-error reset, and output path protection. Chat first failed due Transformers returning a dict; return_dict=False corrected it; failed and repaired transcripts retained.
IMPORTANT RETRACTION: initial independent-full-cache.txt is INVALID for full-path evidence. A duplicate variable name caused compilation failure; a shell command did not check build exit and executed an old test binary. Source corrected, build log retained, and verify_model.py now enforces fail-fast subprocess returns with executable SHA256 before/after. Authoritative replacement: evidence/verification/real-failfast/report.json and commands.json (PASS). It tests 16token full-vs-cache, future-token causality, reset, chunk5+11 prefill and capacity16. Full capacity1024 remains NOT_RUN.
Stochastic sampler utilities added (greedy/tie, temperature/top-k support); CLI chat remains greedy. No optimization benchmark or numerical performance claims.
User mastery checkpoints remain pending; all changes/tests above were AI-assisted.

## Sampling API clarification (2026-12-03)
Development API intentionally uses temperature=0 as explicit greedy selection; negative/nonfinite temperatures fail. top_k=0 means full vocabulary; top_k>vocabulary fails rather than silently clipping. This differs from the initial E0 prose (strictly positive temperature with separate greedy and clipping large k), and is recorded as an API revision before any formal experiments. Greedy remains the only formal research generation mode; stochastic chat is demonstrative. String suffixes such as 0.7junk now fail. No result-based tolerance adjustment occurred.

Local Git initialized; no remote configured, no push. .gitignore excludes models, venv, build, raw binary/npz tensors. Current tree is uncommitted and evidence uses content/executable hashes.

Sampling API correction: parent review rejected the provisional E0 deviation. Public chat now uses --sampling greedy|sample, strictly positive finite --temperature, and clips top-k above vocabulary. Internal server temperature0 remains a private greedy sentinel. Previous API revision paragraph is superseded; no formal experiment used it. Added large-k regression.

## Frozen numerical issue and bounded diagnostic
The original strict-FP32 path FAILS the planned logits inequality abs(error)<=1e-4+1e-3*abs(reference) on 32/128 fixed-prefix inputs: 47 failing values at position31. Matching argmax is insufficient. Evidence: evidence/numerical-failure-fp32. Projection decomposition attributes most discrepancy to propagated final-hidden error, not output projection rounding.
One bounded diagnostic was implemented: CPULAB_DOUBLE_ACCUM=ON in an isolated build/diagnostic-double. Only linear reductions use FP64 accumulation; weights/activations and other operations remain FP32. This is a distinct numerical mode, not a repair certified for the original FP32 claim. 32token diagnostic passes unchanged gate (maxabs8.3923e-5). 128 diagnostic delegated to research and must be read separately.
P2 overall remains PARTIAL / numerical gate BLOCKED for original FP32; P3 optimization and formal benchmark prohibited. No tolerances relaxed, no default-mode replacement, no speed claims.

## Actual current validation commands
- powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1
- python -X utf8 scripts/verify.py --suite tiny --out evidence/verification/skill-proof-final
- python -X utf8 scripts/verify_model.py --out evidence/verification/final-gated-release
- python -X utf8 scripts/verify_model.py --asan --out evidence/verification/real-asan-failfast
- python -X utf8 tests/test_chat_utils.py
- .venv/Scripts/python.exe -X utf8 scripts/chat.py --sampling sample --temperature 0.7 --top-k 99999 --max-new-tokens 4 --seed 42
- .venv/Scripts/python.exe -X utf8 scripts/compare_layers.py --reference evidence/reference/prefix32
Strict reference compare is expected to FAIL currently, not be suppressed.

## Remaining gates
Unfinished: original FP32 numerical gate, full capacity1024 run, batched prefill/matmul integration, W/K optimization paths, formal experiment/protocol freeze, data manifest/formal runs/analysis, performance report, publication-ready report, clean separate machine reproduction, Linux leak checks, user learning defense. Model SHA gate is Python; direct C++ loader has no cryptographic hashing. top-p/repetition penalty remain optional unimplemented. No public release.

## 2026-12-04 — protocol-v1.1 batch-prefill implementation
User authorized continued implementation. Read current logs, final independent review and maintained verification skill. Created local Git snapshot 183494b of initial implementation and retained failure evidence; no remote/publication. Ignore rules now exclude all .bin/.npz including review tensors.
Added named research/research-asan presets for fp32-storage-fp64-linear-v1; release/asan explicitly retain strict-FP32. Research support records mode selection as protocol-v1.1; old numerical failures remain unchanged.
Implemented true layer-major batch prefill, applying each projection to all incoming positions together with an output-channel/token matrix loop. Each dot retains reduction order; absolute RoPE uses prior_length+t; mask stops at prior_length+t even though the full chunk KV has been appended. Normal prefill projects vocabulary only at last input position. Debug all_logits output is opt-in and excluded from later timed kernels.
Real chat now sends one prefill command per prompt rather than token-by-token; max-new-tokens=0 performs no model forward and emits no tokens. Context overflow still rejects explicitly, not truncates.
Evidence evidence/verification/20261204-batch-research/report.json PASS: original full path stays independent; 16-token whole batch/chunk5+11/cache/full/causal/reset and malformed batch checks. This is not yet independent P2 acceptance or a speed experiment. Review and natural English HF validation ongoing. Actual capacity1024 test runs separately in build/session; final result is reported only after exit.
Verification wrapper repaired: each attempt gets its own folder, latest status starts RUNNING and becomes FAIL on exceptions, preventing stale PASS after a failed run. Report records numerical mode, executable hash and source hashes. All commands stop on build failures.

Actual capacity1024 session test completed exit0, checked 1025 rejection, reset equivalence and invalid-prefill state preservation. Evidence evidence/verification/session-1024.json binds executable/test hashes. This run was correctness-only with other development processes active; no timing result is claimed.

## 2026-12-04 — W/K implementation and current correctness evidence
P2 source snapshot 74698d5 retained. Independent research verified8 natural English prefixes (32/128) whole/chunk7 using unchanged tolerance. Actual capacity1024 passed. W/K changes are a new dirty revision, never retrospectively attached to P2 binaries.
Implemented shared output-parameter linear kernels for prefill/decode; all four paths share arithmetic. B00 preserves direct scalar accumulation for M=1 (no artificial scratch allocation); batch B00 reuses weights across incoming token rows. W retains9 activation/projection buffers across calls/requests; B00 already reuses them across layers. Scores/probabilities, kernel sums, pointer arrays and returned logits still allocate; no zero-allocation claim. K tiles token/output axes, preserves ascending k, supports tiles16/32/64.
New build identity manifest is captured before compilation and binds compiled-source snapshot, actual CMake mode, executable hashes and project/compiler settings. Verification reads that identity, not whatever source is present after runtime. Non-PASS manifests are invalid; compiled source changes during build abort completion.
Release test_variants passed all12 W/K/tile combinations on17 positions, chunk/full/decode equality and8 generated greedy IDs. Evidence variants-generation-report.json. Independent ASan and natural four-path reference checks are still running; pilot remains gated until accepted.
Separate operator-new instrumentation: B00 decode15 calls12660 allocation calls, B10=12534; B01=15825, B11=15699. W saved126 allocation calls in this fixture, roughly1% of B00 decode allocations. K introduces per-linear scratch allocations. These counts do not imply latency benefit and do not count all OS allocator events. First prefill allocations unchanged; warm request effects tested separately. Evidence allocations-variants.json.
Benchmark contract now loads model outside timer, executes2 warmups on the same model/workspace, then resets logical KV and measures one request. request_ms includes reset/preparation/greedy; load/hash/tokenizer/logging excluded. Output token count O includes first prefill prediction; decode calls O-1. Benchmarks run fixed-length even at EOS, unlike chat. No pilot executed by development agent yet.

## 2026-12-04 主智能体：pilot执行器与证据边界

新增scripts/run_experiments.py及docs/pilot-runner.md。执行器只允许development pilot；绑定review许可、build manifest、exe、模型和输入哈希；全项目互斥锁，串行追加raw，失败保留；恢复必须身份和schedule完全相同。生成token仅保留hash。最终报告确认四路径token一致，analyze核查PASS报告及raw哈希后才分析。

独立审查指出并修复：旧PASS残留、仅输出目录锁、schedule配对预检不足、resume条件未核对。raw的correctness_status表示运行前数值门槛，不能解释为每条计时都另跑HF；运行后的token一致性由报告明确确认。

已运行py_compile、--help；--phase formal在读取不存在输入之前拒绝并返回非零。pilot尚等待独立ASan准入，不把命令清单视为已执行。记录doc学习检查点为待用户完成，无能力掌握声明。

## 2026-12-04 小pilot实际完成

独立ASan十二组合PASS后取得匹配benchmark的许可，全部其他计算结束后串行执行8条（2开发文章，L32/O32，tile32）。结果results/pilot-smoke-v1/report.json PASS，四路径生成token哈希一致。正式研究未执行。每条件同Model两次warmup后测一次；process-per-condition设计不代表跨条件常驻正式runner。

实际命令：.venv/Scripts/python.exe -X utf8 scripts/run_experiments.py --schedule evidence/schedules/pilot-smoke-v1/schedule.jsonl --acceptance docs/reviews/2026-12-04/pilot-acceptance.json --out results/pilot-smoke-v1。返回0。保存构建manifest副本、raw和报告；研究/独立审查继续核对分析。

执行后加强未来runner许可：必须有schedule_hash/allowed_tile/expected_rows/build_manifest_hash结构化绑定。原许可与原raw不改写，复现需新v2许可与新目录；不伪称原run使用了后加检查。

## 2026-12-04 continued — bounded K diagnosis and resident execution
User requested continued completion through selection, long pilot and formal study. Read snapshot15cb888 and preserved its eight-row negative pilot. No formal performance has been inspected for the following choice.
Ran fixed11shape/550record microbenchmark, 2warmups and5randomized repetitions per condition, seed20261204, with exact output equality. Evidence results/micro-kernel-v1. At M1 lmhead tile32, median baseline17.0632ms / old tiled43.8115 / same-loop retained scratch44.0033 / new direct-M1 fallback17.2828. Removing allocation alone did not remove the slowdown; observed support is for avoiding the inappropriate M1 tiled path, not for any measured cache-miss claim. At M128576-square, old tile32 median13.7593ms vs baseline14.9624, so batch tiling retained for controlled selection. All poor shapes/tiles remain in raw. Micro repeats do not give article-level uncertainty.
Versioned decode-fallback-v2 leaves ascending arithmetic order intact, uses scalar baseline when M1 and only clears active scratch cells when M>1. legacy-tiled-v1 remains available in the extracted kernel and historical snapshots. B00 already had a direct M1 branch at15cb888; an independent reviewer initially read an earlier fragment, then corrected that finding using git show. Extraction may change compiler layout; no cross-version timing difference is assigned solely to one edit.
Implemented resident benchmark_server: one model/weights load, explicit warmup/measurement commands, reset and variant selection within request boundary. B10/B11 have separate retained workspace sets. A computes independent full prefixes with only final-position vocabulary projection; cached paths use O-1 decode calls, A has O recompute calls and0 decode calls. A in the shared resident process has active KV0 but still reserved KV capacity; do not claim zero allocated cache memory.
Resident smoke across B00/B10/B01/B11/A/B00 produced equal tokens and valid counters. Timings in that smoke are unusable because other correctness checks were concurrent. Release newK twelve-combination tests and natural32 comparisons pass; independent ASan pending at this entry.
Runner now requires scoped review plus matching build/source/exe/runner/client identity, one process per session, append-only attempt raw, independent warmup logs and hashes, complete pairing, real cooldown, and frozen formal authorization. Interrupted sessions require a new scoped resume permit and restart the whole nominal session. Shared session_validation checks exact planned records, warmup Counter, contiguous request indexes, variant chain, process/attempt IDs, actual time differences and hashes. Seven synthetic checks pass. Final concatenated raw is explicitly derived from accepted immutable attempt files.

## 2026-12-04 下一阶段持续执行：诊断、选型与长pilot

用户明确授权持续至研究交付完成，三智能体继续开发/研究支持/独立验收。原负结果不删。K微基准550条通过：M1路径移除scratch分配未消除退化，支持采用版本化decode fallback；没有测量cache/TLB miss。新kernel自然四路径与ASan十二组合通过，稳定源码commit989a21c后最终构建并冻结身份。

按预注册完成12开发文章×3tile=36测量（每条件两warmup）且独立复算：选择tile32，tile16/64相对最优约1.041/1.398，不属于1%平局。final allocation探针独立执行，W在限定冷5token+15decode场景减少126次普通new/new[]调用；不外推全部warm请求分配。

长pilot48已获独立许可并运行results/long-pilot-v1。首次许可allowed_tiles/allowed_tile字段不匹配被preflight拒绝，未计时；原许可和拒绝证据保留，v2修正许可后继续，没有更改源码。正式数据尚未用于计时/调参。将以完整longpilot预算规则决定2160/720，机制E2仍72条，三会话及跨study600秒冷却按预注册执行。

主智能体补架构图、下载/复现指南和PDF渲染器；方法报告、claims/CV草稿仍明确formal待完成，未将AI产出当作用户已掌握。计时期间仅轻量文档操作，不运行构建/绘图/额外推理。

## 2026-12-04｜Codex协调、Claude Code唯一执行者接管

用户明确要求改由本机Claude Code推进，Codex协调/独立审查。原development/research/review三个智能体已中断；当前没有本项目Python或benchmark进程，未终止用户其他Claude桌面进程。

读取handoffs/CPU-Llama-handoff-20261204/START_HERE.md及相关交接/恢复协议。Claude Code2.1.317原为未登录，用户完成官方登录后auth status确认已登录；没有将凭据保存到项目。已实际调用claude-opus-5-5、--effort xhigh，以原项目目录为cwd并额外提供交接目录读取权限，session a3dfe2d8-6c1b-4bf2-9f5d-8e1db3185d42。当前调用仅Read/Glob/Grep，只读恢复审查，没有重跑实验。

独立核对长pilot：48条warmup、32/48条measurement，accepted_sessions为空，报告/state仍RUNNING，锁PID17940已不存在。判定ORPHANED_INCOMPLETE_NOT_PASS。实际退出时间/根因未知，不能把当前检测时间伪称进程结束时间。原raw/state/report/lock备份与hash保存evidence/recovery/orphan-long-pilot-20261204，原文件未改动。必须按整nominal session重启为新attempt，包括全部warmup，禁止32+16拼接。待Claude建议与Codex复核后签发恢复许可。

公开上传仍未授权；实际验证前不得标完成。Claude命令行输出保存evidence/claude，不包含认证凭据。

## 2026-12-04 P0 — long-pilot attempt-1 orphan invalidation (Claude sole executor; Codex reviews)

Long-pilot attempt-1 at results/long-pilot-v1 was found orphaned: report/state still RUNNING, accepted_sessions empty, 48/48 warmups and 32/48 measurements (request_index 80), no failed/error row, so the runner's exception path never ran. Termination cause and actual process end time are UNKNOWN. Codex first observed the orphan at 2026-12-03T21:32:10.4650855Z (evidence/recovery/orphan-long-pilot-20261204/audit.json); Claude re-observed at 2026-12-03T21:41:39.7710860Z that runner PID17940 and server PID57080 were absent and no python/benchmark/compiler process existed. raw.jsonl last observed write 2026-12-03T20:35:08.6078057Z is only a last observed write, not proof of process lifetime.

Rehash matched: raw 3669954e…, warmups 7c8a6dec…, environment 78e6000d…, 32/48 lines. New full backup evidence/recovery/orphan-long-pilot-20261204-p0-full with metadata-manifest.json (all 8 hashes match); the earlier Codex backup is unchanged. The first manifest attempt failed because Get-FileHash was unavailable in that PowerShell host; no source changed and the manifest was produced with Python. Live 20-field resume identity equals stored identity; identity hash 596b72210b981b724f8e0e2e5a560115afde61e77b3117a342686e18a11a90c7.

Only two files changed: attempt-1 report.json (998bc0f3… → f22ab2e2…, now INVALIDATED with session_end_utc/actual_process_end_utc null, analysis_eligible=false, stitching_allowed=false, provenance) and state.json (524c4582… → 0d9f12fa…, attempts[0] INVALIDATED, no last_process_end_utc). raw/warmups/environment bytes are unchanged; the attempt directory as a whole is not byte-identical because its report changed. Top-level report.json stays stale RUNNING (unchanged) until the runner restarts. Stale lock evidence/PILOT_RUNNING.lock (17940) intentionally kept. Machine-readable review for Codex: evidence/recovery/long-pilot-v1-attempt-1-recovery-review.json (PREPARED_PENDING_INDEPENDENT_REVIEW, not a permit).

No benchmark, build, inference or frozen-file change. Pending gate: Codex independent review and Codex-issued resume permit; then fresh process recheck, recorded lock removal and a task-owned hidden detached full attempt-2 (all 48 warmups + 48 measurements; never stitching the 32 old rows). Attempt-1 data are excluded from budget and analysis but retained.

## 2026-12-04 P1 — long-pilot attempt-2 launched (running; not accepted)

Codex accepted P0 and issued docs/reviews/2026-12-04/long-pilot-resume-permit-attempt-2.json (sha256 3c567733…). Rechecked before launch: permit, attempt-1 report f22ab2e2…, state 0d9f12fa…, raw/warmups/environment, top-level report, recovery review 7c5fdc4b…, lock 2a50ac54…, exe, build manifest, runner, client, analysis, acceptance v2, schedule, protocol and dataset manifest all matched; a Python replay of the runner's permit check found no mismatched field. The launching PowerShell was verified not to be inside a Windows job object. Limitation retained: lack of failed/error rows in attempt-1 does not prove that no exception handler began; its cause and end time stay unknown.

Incident: the first launcher run (evidence/recovery/long-pilot-v1-attempt-2/) aborted at its first hash check because the helper name H resolved to PowerShell's built-in alias H (Get-History). It had only created that directory and copied itself; lock, results and processes were untouched and no runner started (launcher-incident.json). The launcher was corrected (non-alias helper names, parse/command-resolution check) and run once into evidence/recovery/long-pilot-v1-attempt-2-launcher-run-2/.

That run: process scan 2026-12-03T21:50:27.5914831Z found PIDs 17940/57080 absent and no execution-type process or text match outside the launcher's own ancestor chain (preflight.json). The stale lock was archived (stale-PILOT_RUNNING-17940.lock, lock-removal-record.json) and only that exact file was removed at 21:50:28.2038906Z after a final hash recheck. Hidden Start-Process launch at 21:50:28.2049821Z of the exact full-session command with --resume and the Codex permit; stdout/stderr redirected to stdout.txt/stderr.txt; exact command and PIDs in launch.json.

Survival check 2026-12-03T21:51:03.4788486Z (survival-check.json), after the launching call returned: launcher (venv redirector) PID 60560 → runner interpreter PID 36936 (= new lock content) → benchmark_server PID 69352, all alive. state: attempt-1 INVALIDATED, attempt-2 RUNNING, accepted_sessions empty; attempt-2 identity hash 596b7221…; 8 warmups so far, all ok from PID 69352; attempt-1 files unchanged. The run continues detached; only lightweight reads during timing. Acceptance still requires the complete attempt-2 (48 warmups + 48 measurements, PASS report) and Codex's independent validation; no budget, mechanism pilot or analysis has been started.

## 2026-12-04 P2/P3 — long pilot accepted, main budget, mechanism pilot launched

Recovered long pilot accepted: attempt-2 completed 48 warmups + 48 measurements in one process (session wall 1703.8 s). Codex independently ran session_validation and checked exact schedule order, 96 contiguous request indexes, paired token hashes, accepted-attempt mapping, derived raw, attempt-1 preservation and lock release: PASS (docs/reviews/2026-12-04/long-pilot-attempt-2-result-review.json). Top-level report 0ea0aaad…, derived raw 58b41c02…, attempt-2 report afad19f9…. Codex accepted the earlier launcher alias abort as a pre-execution tooling failure, not a measured attempt. Development pilot only, not formal effect evidence.

P2 main budget: process scan 2026-12-03T22:20:40.7288278Z showed no execution-type process outside the executor shell chain and no lock. Ran unchanged scripts/estimate_budget.py (619144ba…) on the accepted raw and frozen schedule: `.venv/Scripts/python.exe -X utf8 scripts/estimate_budget.py --raw results/long-pilot-v1/raw.jsonl --schedule evidence/schedules/long-pilot-v1/schedule.jsonl --out results/derived/long-pilot-v1/budget.json`, exit 0, stderr empty; stdout/stderr/run record in evidence/budget-runs/long-pilot-v1/. Output results/derived/long-pilot-v1/budget.json (7c62105c…): selected_design **full** (2160 requests). Full total 51043.9 s (request 39011.0 s, initialization+warmup 2525.6 s, 20% allowance 8307.3 s, cooling 1200 s) is below the preregistered 86400 s threshold; reduced would be 12822.3 s. This is the preregistered max-of-two development rule, not a statistical bound; independent budget review is pending.

P3 mechanism pilot: verified the existing independently issued docs/reviews/2026-12-04/mechanism-pilot-acceptance-v2.json (a5f436ca…) without creating a review PASS. It passes the runner's exact scope check (stage, schedule e40ebf4c…, 8 rows, build manifest, exe, kernel, runner, client, allowed_tile 32). Also checked: supersedes v1, metadata-correction 9762bd40…, original metadata, generator script, selection review and evidence files. The 8-row schedule uses the first two development articles with matching doc/prefix hashes, complete A/B00 blocks and the accepted position counts; output absent. Record: evidence/launches/mechanism-pilot-v1-gate-verification.json (EXECUTOR_VERIFIED_CONSISTENT; not a review). Hidden Start-Process launch at 2026-12-03T22:22:52.9889398Z of `--stage mechanism-pilot --schedule evidence/schedules/mechanism-pilot-v1/schedule.jsonl --acceptance docs/reviews/2026-12-04/mechanism-pilot-acceptance-v2.json --tile 32 --out results/mechanism-pilot-v1`. Launch evidence is in evidence/launches/mechanism-pilot-v1/: preflight with hashes and process scan, launch.json, stdout/stderr, and survival-check.json. Survival check 22:23:22.7126040Z: launcher 26268 → interpreter 65680 (= lock) → benchmark_server 8348, alive; state binds acceptance a5f436ca… and schedule e40ebf4c…, attempt-1 RUNNING. Required: 8 warmups + 8 measurements and Codex review before estimate_mechanism_budget. No formal freeze or formal run, no code/build/frozen-input change.


## 2026-12-04 06:47 — Codex independent review and Claude quota checkpoint

This incremental record supersedes earlier RUNNING bullets in TAKEOVER_STATUS.md. The archive zip/manifests remain unchanged.

- Claude Code login verified; sole executor in D:\AI-Projects\CPU-Llama-Lab, model claude-opus-5-5, requested --effort xhigh; session a3dfe2d8-6c1b-4bf2-9f5d-8e1db3185d42. Codex coordinates and independently reviews. Other agents remain interrupted.
- Long-pilot orphan attempt1 retained INVALIDATED, cause/end unknown. Full attempt2 PASSED independent review:48 warmups+48 measurements,96 consecutive request indexes, equal paired tokens,1703.813s. Review: docs/reviews/2026-12-04/long-pilot-attempt-2-result-review.json.
- Main budget PASSED independent scalar recomputation: full2160 selected,51043.8903766 seconds (14.1788584h), below86400s threshold. Review: long-pilot-budget-review.json. No formal timings yet.
- Mechanism pilot v1 FAILED:4 successful warmups, A L128/O32 warmup timed out at300.031s,0 measured rows. Attempt INVALIDATED, data preserved, no retry. results/mechanism-pilot-v1 and evidence/launches/mechanism-pilot-v1/failure-diagnostic.json.
- Operational amendment v1.3 is only PROPOSED. Partial harness patch adds bounded main300/mechanism1200 policy, JSON locks and conservative orphan cooling; binary/client/measured loops unchanged. Prepatch40-file snapshot evidence/harness-snapshots/pre-v1.3 retained.
- Claude hit account5-hour usage limit and exited1/is_error true at about06:45. CLI reports reset10:20am Asia/Shanghai on2026-12-04. No model substitution, no automatic retry or scheduled resume.
- Codex ran53 targeted tests:PASS,0 failures/errors/skips. Two additional adversarial cooldown cases were incorrectly ACCEPTED: partial patch NOT accepted. Evidence: evidence/verification/operational-v1.3-codex-partial-review. Detailed blocking review: docs/reviews/2026-12-04/operational-v1.3-partial-review.json.
- Outstanding fixes: cooldown anchor consistency/provenance; run_policy helper hash binding in pilot acceptance/identity; verification SKILL integration and preservation of old feature map; doctor readiness semantics; explicit E2 implementation-confound disclosure. Review file defines acceptance expectations.
- No project execution processes or lock at last doctor check. No mechanism-v2 pilot, formal freeze authorization, main/E2 formal runs, final analysis/report/CV completion. No GitHub publication authorized.
- Resume: read this checkpoint, detailed partial review and docs/coordination/claude-resume-after-quota.txt. Invoke same Claude session from original directory after quota available. Fix/test/review first, then ONE independently authorized fresh mechanism-v2 pilot with all8warmups+8measurements; no oldrow stitching. Once budget accepted, complete formal prereqs/freeze,2160main and72E2 with actual600s cooling, memory checks, analysis and evidence-backed report/CV. User mastery remains separately pending.

Checkpoint write incident: first update used invalid encoding alias utf8-sig and stopped before modifying handoff/log; corrected to utf-8-sig and completed. No experiment or source affected.

## 2026-12-04 — operational v1.3 development: failure diagnosis, amendment, harness hardening, review fixes (Claude; not accepted)

**Before the quota stop (development only, no benchmark).**
- Verified the mechanism-pilot-v1 lifecycle and recorded `evidence/launches/mechanism-pilot-v1/failure-diagnostic.json`. A calls `forward_full` once per output token with per-token GEMVs. A first-order MAC model scales the measured A L32/O32 requests (100.52 s, 101.15 s) by 3.056 to about 307–309 s per A L128/O32 request, which supports an expected-cost explanation for the 300 s timeout. Whether or when that request would have completed is unknown.
- Snapshotted the pre-patch harness: 40 files equal to HEAD 989a21c, in `evidence/harness-snapshots/pre-v1.3`.
- Wrote the proposed `docs/operational-amendment-v1.3.md`: mechanism-only 1200 s timeout, main stays 300 s, 2160 main and 72 E2 rows unchanged, one fresh v2 pilot, stop on failure.
- Added `scripts/run_policy.py` and the partial patch.
- Skills used:
  - experimental-design, for pre-result discipline: decided before any E2 or formal outcome; unit, replication and blocking unchanged; censoring bound set per study, identical for both E2 arms; stopping rule fixed in advance.
  - create-verification-skill, for the feature-map format and the doctor → drive → evidence → cleanup proof.

**After Codex review `operational-v1.3-partial-review.json` (NEEDS_FIX), all five findings fixed in one batch.**
1. **Cooldown.** `run_policy.validate_report_cooldown` rejects:
   - a null anchor while a preceding end is known;
   - an anchor earlier than the latest known end;
   - a retry attempt without an anchor;
   - unknown or mismatched sources;
   - orphan anchors without verified, hash-bound provenance;
   - legacy reports that omit or predate a known end.

   The runner writes `cooldown_anchor_provenance`; `analyze_formal` parses `prev_session_end_utc` fail-closed. Both Codex counterexamples were replayed verbatim from `evidence/verification/operational-v1.3-codex-partial-review/adversarial-cooldown.json`: both were ACCEPTED before and are REJECTED now. A first-session orphan restart is covered.
2. **Helper binding.** `run_policy.helper_hashes()` (the imported `run_policy` and `session_validation` modules) is part of pilot identity and of the exact `PILOT_SCOPE_KEYS` acceptance check. The freeze identity binds `run_policy_hash` and `session_validation_hash`, and `formal_gate` cross-checks them against roles and the imported module. A helper mutated after review is rejected in tests for both pilot and formal.
3. **Skill.** The original feature links are restored in `features/README.md`, the five runner journeys added, the old NOT_IMPLEMENTED items updated truthfully, and an "Experiment runner journeys" section added to `SKILL.md`. Real v1.3 orchestrator recovery integration is marked PENDING (NOT_RUN).
4. **Doctor.** Reports `execution_slot_idle` and `authorization: NOT_CHECKED`; an idle slot is never permission.
5. **E2 confound disclosed** in `report-en.md` §6, claims E201 and the amendment. A (per-token full-prefix recomputation) versus B00 (batched prefill plus cached decode) is an end-to-end comparison, not an isolated causal KV-cache speedup. The 72 conditions and both kernels are unchanged.

**Documented journey executed once** (`evidence/verification/runner-hardening-v1.3/report.json`, sha256 81b61228…; PASS):
- doctor before and after: slot idle, no lock;
- 11 test files / 74 tests OK, including 27 runner-policy tests and 6 invariance tests;
- real CLI `--timeout 5` refused with exit 2 and no files created;
- the real accepted long-pilot attempt-2 and tile-selection reports still pass the patched `session_validation` (read-only);
- no leftovers.

Resolution map: `evidence/verification/runner-hardening-v1.3/findings-resolution.json`.

**Invariants held.**
- `warm()` and the measured loop are AST-identical; the client `eff9eed5…` is unchanged.
- exe `0debf506…` and build manifest `099f61fc…` are unchanged; no rebuild.
- No prior pilot data, permits, protocols or recovery hashes changed.

**Final hashes:** `run_policy` f04271de…, runner 6c38176e…, `session_validation` 7fcdc49d…, `formal_gate` eed051de…, `freeze_study` 82eec6d2…, `analyze_formal` 455cf2eb…, `measure_memory` 43c95929…, amendment 10ddd099….

**Pending:**
- Codex independent review of the amendment and the patch, then a Codex-issued mechanism-v2 acceptance binding these exact hashes.
- No benchmark, pilot, formal run or permit was created.

## 2026-12-04 21:45 — mechanism pilot v2 launched (running; not accepted)

**Authorization.** Codex accepted the v1.3 amendment and patch (`docs/reviews/2026-12-04/operational-v1.3-acceptance.json`, 3851e4d9…) and issued `docs/reviews/2026-12-04/mechanism-pilot-v2-acceptance.json` (df14c90a…).

**Preflight before launch.**
- A read-only replay of `run_policy.check_pilot_acceptance` against the live files passed: all scope keys, timeout 1200, 8 rows, exe in the build manifest. The prior failed v1 report is unchanged (822c530f…).
- The launcher used the corrected non-alias helpers, was written with the Write tool, parse-checked, and run once. It rechecked 14 bound files, all matching: acceptance, operational review, schedule e40ebf4c…, exe, build manifest, runner, client, `run_policy`, `session_validation`, amendment, analysis, protocol, dataset manifest, v1 report.
- No lock, no `results/mechanism-pilot-v2`, and no execution-type process outside the launcher's own shell chain.

**Launch.** Hidden Start-Process at 2026-12-04T13:44:43.6422236Z. Exact command: `.venv\Scripts\python.exe -X utf8 scripts/run_experiments.py --stage mechanism-pilot --schedule evidence/schedules/mechanism-pilot-v1/schedule.jsonl --acceptance docs/reviews/2026-12-04/mechanism-pilot-v2-acceptance.json --tile 32 --out results/mechanism-pilot-v2`. No resume.

**Separate survival check, 13:45:08.9717138Z.**
- Launcher 43616 → interpreter 58924 → benchmark_server 66728, all alive after the launching call returned.
- The JSON lock records pid 58924, with a creation time equal to the interpreter's.
- State identity binds acceptance df14c90a…, timeout 1200, amendment 10ddd099…, `run_policy` f04271de… and `session_validation` 7fcdc49d…. The attempt is RUNNING.

Evidence: `evidence/launches/mechanism-pilot-v2/`.

**Still required.** Codex monitors and independently reviews the complete 8 warmups + 8 measurements and the PASS report before `estimate_mechanism_budget`. Any failure means stop and review, with no retry. Only lightweight reads during timing.

## 2026-12-04 — mechanism v2 accepted; E2 budget; candidate freezes; launcher prepared (no formal run)

**Mechanism pilot v2 accepted by Codex** (`docs/reviews/2026-12-04/mechanism-pilot-v2-result-review.json`): 8 + 8 complete in 1578.531 s, paired tokens equal, failed v1 unchanged. Codex also prepared `formal-prerequisites.json` (fad4ce20…) from the existing natural-text and ASan evidence against byte-identical binaries.

**E2 budget.**
- Runner doctor beforehand: slot idle, no lock.
- Ran the unchanged `estimate_mechanism_budget.py` (159db732…): exit 0, stderr empty. Output `results/derived/mechanism-pilot-v2/budget.json` (22110461…). Run record in `evidence/budget-runs/mechanism-pilot-v2/`.
- Result: 72 rows. Requests 7109.5 s, initialization and warmup 2365.0 s, 20% allowance 1894.9 s, cooling 1200 s; total 12569.4 s (3.49 h). This is a max-of-two development estimate, not a statistical bound.
- Incident: the first run-record helper failed on a heredoc backslash literal after the budget had already exited 0. The record was rewritten using file write times; the budget was not rerun.

**Candidate freezes.** Created with `scripts/freeze_study.py`, both exit 0, logs in `evidence/freeze-runs/`. Inputs: selection tile 32, the reviewed main budget, the new E2 budget and `formal-prerequisites`.

| Freeze | SHA-256 | Rows | Design | Timeout | Articles × shapes | Schedule | Bound roles |
|---|---|---|---|---|---|---|---|
| `evidence/freezes/main-v1/freeze.json` | caa70444… | 2160 (720 per session) | full | 300 s | 30 × 6 | cf8aa330… | 22 |
| `evidence/freezes/mechanism-v1/freeze.json` | 3b8d348a… | 72 (24 per session) | — | 1200 s | 6 × 2 | fef5ba89… | 24 |

Read-only structural precheck: complete paired blocks, position balance spread 0, all bound-file hashes current. `formal_gate.load_freeze` was not run because it needs an authorization, and none was created. Record: `evidence/freeze-runs/candidate-freezes.json` (98663af1…).

**Launcher prepared, not used for any launch.**
- `tools/launch_frozen_study.ps1` (1fa6d0d0…): hidden, detached; fail-closed checks on exact freeze and authorization hashes, authorization scope, mode, absent output and log directories, absent lock, no competing execution, and optional cross-study cooldown of at least 600 s; logs the exact command; `-DryRun` available.
- `tools/check_launch_survival.ps1` (6831b644…).
- Both parse cleanly. One refusal probe with the not-yet-existing authorization stopped before creating anything.
- Prospective serial commands (main → ≥600 s → E2 → memory) are in `docs/formal-launch-plan.md`.

**Pending.** Codex reviews the E2 budget, the candidate freezes and the launcher, and issues the separate formal authorizations. No formal execution has happened.


# Current authoritative checkpoint — 2026-12-04 22:19 Asia/Shanghai

Codex coordination update after Claude quota interruption. This section supersedes conflicting historical bullets below.

- Operational v1.3 fixes accepted: 74 executor tests and 3 independent critical regressions passed; unchanged inference sources/binaries reused with verified hashes.
- Mechanism pilot v2 accepted: 8 warmups + 8 measurements, 1578.531 seconds, paired outputs equal. Failed v1 retained without stitching/retry.
- Main budget accepted: 2160 rows, estimated 14.1789 hours. Mechanism budget independently accepted: 72 rows, estimated 3.4915 hours.
- BOTH freezes independently validated and authorized (authorization is NOT a completed experiment): main caa7044479a00a77d2c257f46d37047267911fe52ea8eae2d7e6317ef; mechanism 3b8d348a126e6dd6950edcf86729f850e6d0a58a7e9c05230aec5b15213679da.
- Authorizations: docs/reviews/2026-12-04/main-formal-authorization.json SHA256 6b6fe73ac2e47e29d19e200d07fa3b245cc7aa215b6b10dd20d64f95c39692d6; mechanism-formal-authorization.json SHA256 e283ea214e432aa691d8f8d8d955de42a5945e0bd08f2fadafbfa2f5fe01edb0.
- Claude launch request at 14:18:30 UTC was rejected BEFORE execution: HTTP429 usage_limit_reached, five_hour. CLI reports reset 2026-12-05 02:30 Asia/Shanghai. Evidence: evidence/claude/main-formal-launch.jsonl and .stderr.txt. No automatic retry or alternate model.
- Independently confirmed after rejection: results/main-formal-v1 absent, evidence/launches/main-formal-v1 absent, evidence/PILOT_RUNNING.lock absent; no benchmark_server or project runner process. Main formal NOT_STARTED, not RUNNING or FAILED experiment.
- NEXT: once quota is available, resume Claude session a3dfe2d8-6c1b-4bf2-9f5d-8e1db3185d42 with claude-opus-5-5 --effort xhigh, cwd D:/AI-Projects/CPU-Llama-Lab, compact instruction docs/coordination/claude-launch-main-formal.txt. Use a NEW evidence log filename to preserve rejected call. Do NOT repeat accepted tests/pilots/budgets/freezes; verify current hashes and process absence through existing launcher, launch main ONCE, separate survival check, update logs. Claude remains sole executor; other agents remain interrupted.
- After main: independent result acceptance, >=600 seconds cross-study cooling, E2, memory, statistics, research report/PDF and CV evidence. No concurrent benchmark/build/analysis during timing. No automatic failed-attempt retry. No GitHub publication without user confirmation. User mastery remains separately pending.

---

## 2026-12-05 03:45 Asia/Shanghai — main formal study launched (RUNNING; not PASS)

**Inputs checked before launch.**
- Codex authorizations: main 6b6fe73ac2e47e29d19e200d07fa3b245cc7aa215b6b10dd20d64f95c39692d6 and mechanism e283ea21… (the latter not used yet). Main binds freeze caa7044479a00a77d2c257f46d37047267911fe52ea8e7815a8eae2d7e6317ef, study_kind main, 2160 rows, timeout 300, allowed_out results/main-formal-v1.
- Re-hashed by the executor: both authorizations, both freezes, tools/launch_frozen_study.ps1 (1fa6d0d0…) and tools/check_launch_survival.ps1 (6831b644…). Output directory, log directory and lock were absent.

**Launch.** Once, via `tools/launch_frozen_study.ps1 -Mode formal -Freeze evidence/freezes/main-v1/freeze.json -ExpectedFreezeSha256 caa70444… -Authorization docs/reviews/2026-12-04/main-formal-authorization.json -ExpectedAuthorizationSha256 6b6fe73a… -Out results/main-formal-v1 -LogDir evidence/launches/main-formal-v1`.
- The launcher's fail-closed preflight passed (preflight.json), and it started the hidden runner at 2026-12-04T19:44:10.9638852Z.
- Exact command: `.venv/Scripts/python.exe -X utf8 scripts/run_experiments.py --phase formal --freeze evidence/freezes/main-v1/freeze.json --acceptance docs/reviews/2026-12-04/main-formal-authorization.json --out results/main-formal-v1`.

**Separate survival check** (`tools/check_launch_survival.ps1`, 2026-12-04T19:44:36.6074388Z): RUNNING_SURVIVED_LAUNCHING_CALL.
- Launcher 18580 → interpreter 27216 → benchmark_server 61156.
- JSON lock: pid 27216, creation time equal to the interpreter's (lock_matches_interpreter true).
- State identity binds acceptance 6b6fe73a…, timeout 300, amendment 10ddd099…, run_policy f04271de… and session_validation 7fcdc49d….
- session-1-attempt-1 is RUNNING with warmups.jsonl being written; stdout and stderr were empty.

Evidence: evidence/launches/main-formal-v1/ (preflight.json, launch.json, launch_frozen_study.ps1 copy, stdout.txt, stderr.txt, survival-check.json).

**Status.** RUNNING, not a result. Authorized scope: 2160 measured rows over 3 sessions of 720, with at least 600 s between sessions enforced by the runner; budget about 14.18 h.

**Next.** E2 waits for Codex main-result acceptance and at least 600 s cross-study cooling (launcher `-CooldownAfterState results/main-formal-v1/state.json`). No retry on failure; only lightweight reads during timing.

Note: the Codex 22:19 checkpoint text shows the main freeze hash with seven characters missing. The value above was re-hashed from the file.


Codex monitoring update (2026-12-05 Asia/Shanghai): independently confirmed live launcher18580/runner27216/server61156 and retained evidence/launches/main-formal-v1/codex-launch-review.json. Created ACTIVE hourly thread heartbeat cpu-llama for lightweight monitoring and gated serial continuation; local device must remain available. This is not result acceptance. No tests/pilots/budgets repeated.


Heartbeat 2026-12-05 04:41 Asia/Shanghai: main session-1 remains RUNNING, same live runner/server and matching lock creation time; raw measurement data now present, stderr empty. Evidence: evidence/launches/main-formal-v1/heartbeat-20261205-0441.json. No heavy checks or reruns; no result acceptance yet.

Heartbeat 2026-12-05 05:46 Asia/Shanghai: session-1 RUNNING; raw records grew 162 -> 344, 48 warmups. Runner27216/server61156 live, lock creation matches, stderr empty. Evidence: evidence/launches/main-formal-v1/heartbeat-20261205-0546.json. Lightweight monitoring only; no result acceptance.

Heartbeat 2026-12-05 06:50 Asia/Shanghai: session-1 RUNNING; raw records grew 344 -> 519, 48 warmups. Runner27216/server61156 alive, lock creation matches, stderr empty. Evidence: evidence/launches/main-formal-v1/heartbeat-20261205-0650.json. No reruns/heavy checks; main results not accepted.

Heartbeat 2026-12-05 07:55 Asia/Shanghai: session-1 RUNNING; raw records grew 519 -> 696 of720, 48 warmups. Runner27216/server61156 alive, lock creation matches, stderr empty. Evidence: evidence/launches/main-formal-v1/heartbeat-20261205-0755.json. No reruns/heavy checks; main results not accepted.

Heartbeat 2026-12-05 08:57 Asia/Shanghai: session-1 has720 measurements/48warmups and runner-reported PASS (independent final acceptance pending). Session-2 is live with90 measurements/48warmups; runner27216 lock creation matches, new server51820 created08:12:19 after session1 end08:02:16, stderr empty. Evidence: evidence/launches/main-formal-v1/heartbeat-20261205-0857.json. Observability issue: top report remains COOLDOWN while attempt report/state and growing raw data show RUNNING; source saves COOLDOWN in wait loop without resetting top status at next attempt. Do not modify frozen harness mid-study. Track for post-run correction; monitor per-attempt status, PID and raw growth. No reruns or independent result acceptance.

Heartbeat 2026-12-05 10:01 Asia/Shanghai: session-2 raw rows90 ->286; session-1 remains720 (runner PASS, independent acceptance pending). Runner27216/server51820 live, lock creation matches, stderr empty. Known stale top-level COOLDOWN label unchanged; actual attempt is RUNNING. Evidence: evidence/launches/main-formal-v1/heartbeat-20261205-1001.json. No changes to frozen files or concurrent workloads.

Heartbeat 2026-12-05 10:33 Asia/Shanghai (Claude, read-only): session-2 raw rows 286 -> 383 of 720, last raw write 02:33:40Z; session-1 remains 720 rows + 48 warmups (runner PASS; independent acceptance pending). Runner 27216 and server 51820 alive; lock creation time matches the runner; no other execution-type process; stderr 0 bytes. Evidence: evidence/launches/main-formal-v1/heartbeat-20261205-1033-claude.json. The stale top-level COOLDOWN label is recorded for correction after all frozen studies; the harness is not changed now. Rough projection (not a budget): main ends around 09:30Z. No reruns, tests, builds or analysis.

Heartbeat 2026-12-05 10:58 Asia/Shanghai: session-2 raw383 ->477/720, session-1 remains720. Runner27216/server51820 live, lock creation matches, stderr empty. Known stale top COOLDOWN; attempt RUNNING with recent data growth. Evidence: evidence/launches/main-formal-v1/heartbeat-20261205-1058.json. No reruns or heavy workloads; final independent acceptance pending.

Heartbeat 2026-12-05 11:56 Asia/Shanghai: session-2 raw477 ->692/720; session-1 remains720. Runner27216/server51820 live, lock creation matches, stderr empty. Known stale top COOLDOWN; attempt RUNNING with recent data growth. Evidence: evidence/launches/main-formal-v1/heartbeat-20261205-1156.json. No reruns or heavy workloads; final independent acceptance pending.

Heartbeat 2026-12-05 13:01 Asia/Shanghai: sessions1/2 each720 rows and runner-reported PASS (not independent acceptance); session3 RUNNING with113/720 rows and48 warmups. Runner27216 alive and matching lock, sole child server29244 created12:13:38 after session2 last raw12:03:36. stderr empty. Known stale top COOLDOWN label; per-attempt RUNNING/data growth authoritative. Evidence: evidence/launches/main-formal-v1/heartbeat-20261205-1301.json. Main final acceptance/E2 still pending; no heavy checks or reruns.

## 2026-12-05 19:47 Asia/Shanghai — main session-3 interrupted by Windows sleep; attempt invalidated, recovery proposed (not resumed)

**Trigger and evidence.** Codex found a sleep in the power events (`evidence/launches/main-formal-v1/sleep-events-20261205.json`): sleep 2026-12-05T05:37:09Z, wake 11:41:59Z, reason "Application API", initiator unknown. A read-only check at 11:43:41Z showed runner 27216 and server 29244 alive and session-3 still appending.
- Measured row order 1657 (request_index 266, B01 L512/O128, started 05:37:04.633Z) spans the sleep and records 21925.96 s.
- 4 rows were completed after wake. The runner did not detect the sleep.

**Action (documented rule: an interrupted nominal-session attempt is invalidated as a whole, all records kept, no automatic retry).**
- Preserved everything first in `evidence/recovery/main-formal-v1-session3-sleep-20261205T114419Z/`: pre-stop copy of results/main-formal-v1, launch logs, JSON lock, process snapshot and hash manifest.
- Verified server 29244's identity (name, parent runner 27216, creation time, command line), plus the runner's creation time and the lock pid.
- Stopped only server 29244 at 11:44:20.26Z. The runner took its own exception path:
  - session-3-attempt-1 INVALIDATED (RuntimeError, session_end_utc 11:44:20.287536Z) in both report and state;
  - top report NEEDS_RESUME;
  - lock released by its owner token; runner exited within 90 s.

**Afterwards.**
- No project process and no lock.
- Sessions 1 and 2: runner PASS, 720 rows each, hashes intact, untouched.
- Session-3: 48 warmups, 222 ok rows and 1 failed row (in flight at the stop), kept as invalidated evidence.

**For Codex review.** Diagnostic and proposed scoped recovery: `evidence/recovery/main-formal-v1-session3-sleep-20261205T114419Z/diagnostic-report.json` (bdd93697…).
- Review, then prevent sleep, then add power-event checks to acceptance (including sessions 1 and 2).
- Then one whole-session retry of session-3 as attempt-2 under a Codex resume permit. Values: identity_hash 24b2dfef…, previous_attempt_report_hash d6668116…, orphan_record_sha256 null.

No resume, permit, frozen-code change, test or analysis.

## 2026-12-05 20:15 Asia/Shanghai — session-3 recovery preparation (no relaunch, no permit)

**Keep-awake helper added** (separate orchestration helper, not part of the frozen harness): `tools/keep_awake.py` (26b1d955…) and the hidden starter `tools/start_keep_awake.ps1` (3d22e2a5…).
- The helper process holds SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED); no display request and no power-plan change.
- It releases on a stop file, on exit of a tracked process (pid plus creation time), on a required finite expiry (at most 12 h) or on error.
- Evidence files: identity.json, events.jsonl, ready.json and release.json.
- Documented limitation: it cannot block explicit user or application sleep requests; the observed reason was "Application API".

**Helper tests: PASS, 13 cases** (`evidence/verification/keep-awake-helper-v1/report.json`, 2582ae5a…).
- Six refusals before acquire, plus a simulated acquire failure and an existing log directory.
- Expiry, tracked-process exit, hidden start released by stop file, and hard kill of a verified helper. No inference.
- Incident: the first driver captured the hidden starter's output through pipes; the detached helper inherited them, so the driver timed out and the helper released itself by its 120 s expiry. A continuation driver re-derived the completed cases from disk and reran only the hidden cases with file output.

**Power-event review** (`evidence/recovery/main-formal-v1-session3-sleep-20261205T114419Z/power-events-sessions-1-2.json`, e9abab1f…; script power_events_review.ps1).
- The System log covers both windows.
- Sessions 1 and 2 had no sleep, wake, boot, shutdown or time-change events (session 1: five Kernel-General 15/16; session 2: one EventLog 6013).
- The session-3 positive control finds the sleep.

**Review command for Codex:** `review_main_sessions.py` (676164fb…), which runs the formal gate plus validate_session for sessions 1 and 2 at min 600. Executor pre-check: freeze caa70444… loads; sessions 1 and 2 PASS (720 + 48 each; session-2 cooldown 600.016 s); session-3 attempt-1 INVALIDATED with matching raw and warmup hashes. This is not an acceptance.

**Preparation record:** `recovery-preparation.json` (cb358bbf…), with the prospective keep-awake + resume-permit launch sequence (not executed).

The frozen harness, launcher, freeze, binary and invalidated records are unchanged, and there is no lock. The next gate is Codex validation and one whole session-3 attempt-2 permit.

## 2026-12-05 — keep-awake launch wrapper prepared and tested (no launch)

**Why.** Codex accepted the sleep recovery (`docs/reviews/2026-12-05/sleep-recovery-acceptance.json`, 3f26702e…) and issued the session-3 resume permit (`docs/reviews/2026-12-05/main-session3-resume-permit.json`, 9b0368cf…). Integration blocker: the existing launcher rejects the independent Python keep-awake helper as competing execution.

**New wrapper: `tools/run_with_keep_awake.ps1` (aa3041c5…).** The frozen runner and the original launcher are unchanged.
- It holds ES_CONTINUOUS|ES_SYSTEM_REQUIRED on its own thread.
- It invokes the unchanged launch_frozen_study.ps1 as a child, so it is in the launcher's ancestor chain.
- It identifies the runner by lock pid and creation time, with the launcher as parent, and holds while that runner lives.
- It releases in finally: on runner exit, stop file, a 1..43200 s expiry, or error. It never touches the runner or the lock.
- Inputs are validated before acquire (ranges, 64-hex hashes, actual hashes including the permit). HELD and RELEASED are written only on native success.
- Modes: run, dryrun (launcher -DryRun with real parameters) and selftest; -Detach runs it hidden with file logs.
- No display request and no power-setting change. It cannot block explicit user or application sleep.

**Tests.**
- First run FAIL (`evidence/verification/keep-awake-wrapper-v1`, b96d3bc9…): the existing-log-dir refusal exited 1, because Write-Error under Stop terminated the script. Nothing was acquired. Fixed by writing refusal messages to stderr directly.
- Full rerun PASS (`evidence/verification/keep-awake-wrapper-v2`, 5ecf46d8…), 14 cases: self-test HELD/RELEASED on the same thread (aggregate state 0x0 → 0x1), expiry, a simulated acquire failure with no HELD, 8 refusals, a detached stop-file release, and a dry run with the authorized resume parameters. The dry run produced the exact `--resume --resume-permit` command and created no launch directory or lock.
- Watched frozen and result files are byte-identical; no benchmark ran.

The Python helper and its tests are kept but not used for production.

**Preparation record:** `evidence/recovery/main-formal-v1-session3-sleep-20261205T114419Z/wrapper-preparation.json` (0e3c4812…), with the single prospective launch command (not executed).

**Gate.** Codex wrapper review, then exactly one launch.

## 2026-12-05 20:17 Asia/Shanghai — main session-3 attempt-2 launched once via keep-awake wrapper (RUNNING; not PASS)

**Authorization.** `docs/reviews/2026-12-05/awake-wrapper-launch-acceptance.json` (PASS) authorizes exactly this one launch.

**Checks before launch.**
- Wrapper sha256 re-checked: aa3041c5….
- Unchanged: launcher, survival checker, permit 9b0368cf…, state ba8a1300…, attempt-1 report d6668116….
- All target directories and the stop file were absent; no lock; no execution-type process.

**Launch.**
- Executed once at 2026-12-05T12:16:01.85Z: the `prospective_single_launch_not_executed.command` from wrapper-preparation.json (`run_with_keep_awake.ps1 -Mode run -Detach`, MaxSeconds 28800, stop file `evidence/launches/main-formal-v1-session3-attempt2-keepawake.stop`, launcher log `evidence/launches/main-formal-v1-session3-attempt2`, ResumePermit with its expected sha256).
- Console output went to a file (`evidence/launches/main-formal-v1-session3-attempt2-keepawake-invoke.txt`), not a captured pipe. The detach parent observed HELD_RUNNER_IDENTIFIED.

**Live evidence.**
- Wrapper powershell 60356: HELD from 12:16:02.27Z on thread 56652; aggregate state 0x0 → 0x1, no display bit.
- `runner-identity.json`: runner 17876, created 12:16:03.20Z, method "lock pid+creation matched, parent is launcher" (not the fallback). Launcher redirector 1092.
- Separate survival check at 12:16:31Z (`tools/check_launch_survival.ps1`): RUNNING_SURVIVED_LAUNCHING_CALL; benchmark_server 14368; lock matches the runner. Launcher stderr is 0 bytes; no release.json.
- State: session-3-attempt-2 RUNNING with warmups being written. Sessions 1 and 2 PASS by the runner; attempt-1 INVALIDATED and retained.

**Next.** Heartbeat monitoring; release.json on runner exit; power-event review over attempt-2's bounds; Codex main-result acceptance; then at least 600 s cooling before E2. No retries, tests, analysis or code changes.

Heartbeat 2026-12-05 20:39 Asia/Shanghai: session3 attempt2 healthy,48warmups+40measurements; runner17876/server14368 live, matching lock, stderr0. Wrapper60356 live, raw ISO creation time matches to submicrosecond, no release. Initial monitoring comparison falsely reported wrapper mismatch due JSON datetime coercion; retained initial snapshot and correction evidence heartbeat-20261205-2039-correction.json. No experiment changes or heavy work; acceptance pending.

Heartbeat 2026-12-05 21:44 Asia/Shanghai: session3 attempt2 raw40 ->241/720,48warmups. Runner17876/server14368 and wrapper60356 alive; rawISO creation matches for runner/wrapper, lock valid, no release, stderr0. Evidence: evidence/launches/main-formal-v1-session3-attempt2/heartbeat-20261205-2143.json. Lightweight observation only; no result acceptance or reruns.

Heartbeat 2026-12-05 22:43 Asia/Shanghai: session3 attempt2 raw241 ->422/720,48warmups. Runner17876/server14368 and wrapper60356 alive; rawISO creation matches, no release, stderr0. Evidence: evidence/launches/main-formal-v1-session3-attempt2/heartbeat-20261205-2243.json. Lightweight monitoring only; no reruns or independent result acceptance.

Heartbeat 2026-12-05 23:40 Asia/Shanghai: session3 attempt2 raw422 ->584/720,48warmups. Runner17876/server14368 and wrapper60356 live; rawISO creation matches, no release, stderr0. Evidence: evidence/launches/main-formal-v1-session3-attempt2/heartbeat-20261205-2340.json. Lightweight monitoring only; final independent acceptance pending.

## 2026-12-06 00:50 Asia/Shanghai — main completion evidence; wrapper cooldown pass-through; E2 launch prepared (no launch)

**Main study.** results/main-formal-v1/report.json is PASS by the runner with 2160 rows; independent Codex acceptance is pending. The system is idle (no lock, no process).
- Session-3 attempt-2 ran 2026-12-05T12:16:05.352360Z to 16:16:20.936408Z.
- Keep-awake: RELEASED, reason runner_exited, same thread, 14422.4 s held.

**Completion evidence** (evidence/verification/main-formal-completion/).
- Power events over attempt-2's exact bounds (power-events-session3-attempt2.json, 0ba29622…; script power_events_attempt2.ps1): query succeeded and the log covers the window. 8 events, all Kernel-General 16; no Kernel-Power, Power-Troubleshooter, Kernel-Boot, EventLog start/stop or time-change events. The positive control (attempt-1 window) found 9 power events.
- Read-only validation (main-report-validation.json, 3f672733…; script validate_main_reports.py):
  - load_freeze PASS;
  - validate_session PASS at min 600 for session-1 attempt-1, session-2 attempt-1 (600.016 s) and session-3 attempt-2 (1905.065 s);
  - validate_accepted PASS with 2160 rows; derived raw equals the concatenated accepted raws.

  No statistics computed.

**Wrapper.**
- Preserved the reviewed version (aa3041c5…) in evidence/tool-snapshots/run_with_keep_awake-aa3041c5/.
- Extended only tools/run_with_keep_awake.ps1 (now 4044692e…) with optional -CooldownAfterState and -CooldownSeconds (600..86400). They are validated before acquire and passed unchanged to the original launcher, which enforces the cooldown.
- Focused tests PASS, 7 cases (evidence/verification/keep-awake-wrapper-v3-cooldown/report.json, 6b3eec4e…):
  - four refusals, including 599 s;
  - a self-test sanity check;
  - a valid E2 dry run with the real freeze, authorization, out and launcher log dir and the main state: launcher DRY_RUN_NOT_LAUNCHED, 72 rows, timeout 1200, cooling 1722.9 s elapsed, nothing created;
  - a launcher-level "cross-study cooldown not satisfied" refusal using a synthetic just-ended state.
- The original launcher, frozen files and main results are byte-identical.
- Incident: the temp parse-check helper had been cleaned from the temp folder; it was recreated identically before testing.

**E2 launch preparation:** evidence/verification/main-formal-completion/e2-launch-preparation.json (d4dbd8ba…), with the single prospective command (not executed). The memory probe still needs its own reviewed command.

**Gate.** Codex main-data acceptance and wrapper review, then an exact E2 launch approval.

## 2026-12-06 00:51 Asia/Shanghai — MAIN ACCEPTED (2160 + 144 warmups); E2 launched once via keep-awake wrapper (RUNNING; not a result)

**Main.** Codex accepted the main study independently: docs/reviews/2026-12-06/main-formal-result-acceptance.json (PASS, 2160 rows + 144 warmup rows, 15a3190b80e09cdb396fe37a934dc0f1892828628497cadd8d95a8275da38bca). This is a data acceptance only. No analysis, statistics, figures or report yet.

**E2 authorization.** docs/reviews/2026-12-06/mechanism-launch-acceptance.json: PASS; one fresh mechanism-formal-v1 study of 72 rows via the keep-awake wrapper; no retry.

**Pre-launch checks.**
- Hashes: wrapper 4044692e…, launcher 1fa6d0d0…, survival check 6831b644…, mechanism freeze 3b8d348a…, authorization e283ea214e432aa6…, main state 7a9fcc6b….
- Absent: results/mechanism-formal-v1, evidence/launches/mechanism-formal-v1, -keepawake, -keepawake-detach, the .stop file and the lock.
- No python, benchmark_server or compiler processes.

**Exact command, executed once:**

    powershell -NoProfile -ExecutionPolicy Bypass -File tools/run_with_keep_awake.ps1 -Mode run -Detach -LogDir evidence/launches/mechanism-formal-v1-keepawake -MaxSeconds 28800 -StopFile evidence/launches/mechanism-formal-v1-keepawake.stop -Freeze evidence/freezes/mechanism-v1/freeze.json -ExpectedFreezeSha256 3b8d348a126e6dd6950edcf86729f850e6d0a58a7e9c05230aec5b15213679da -Authorization docs/reviews/2026-12-04/mechanism-formal-authorization.json -ExpectedAuthorizationSha256 e283ea214e432aa691d8f8d8d955de42a5945e0bd08f2fadafbfa2f5fe01edb0 -Out results/mechanism-formal-v1 -LauncherLogDir evidence/launches/mechanism-formal-v1 -CooldownAfterState results/main-formal-v1/state.json -CooldownSeconds 600 > evidence/launches/mechanism-formal-v1-keepawake-invoke.txt 2>&1

- The only deviation from the prepared command (e2-launch-preparation.json) is MaxSeconds 21600 → 28800, per the Codex acceptance.
- Requested 2026-12-05T16:47:19.6791454Z; exit 0; the detach parent observed HELD_RUNNER_IDENTIFIED. Console output: invoke.txt, 47f6c6b7….
- Cross-study cooldown, enforced by the launcher: anchor 16:16:20.936Z, checked 16:47:20.898Z, 1859.97 s ≥ 600 s (inter-study-cooldown.json, 8cf1ca17…).
- Runner command: .venv/Scripts/python.exe -X utf8 scripts/run_experiments.py --phase formal --freeze evidence/freezes/mechanism-v1/freeze.json --acceptance docs/reviews/2026-12-04/mechanism-formal-authorization.json --out results/mechanism-formal-v1.

**Survival check, a separate call.** tools/check_launch_survival.ps1 -LaunchJson evidence/launches/mechanism-formal-v1/launch.json -WaitSeconds 20 at 16:47:49Z returned RUNNING_SURVIVED_LAUNCHING_CALL (survival-check.json dc3f4009…; console d7feb2cd…).
- Wrapper: powershell 70236, HELD since 16:47:20.10Z (thread 81640); execution state 0x0 → 0x1. held.json ac0aea8c…; detach.json 2354845e…. No release.json.
- Launcher redirector: python 28936.
- Runner: python 83412, created 16:47:20.98Z. Method "lock pid+creation matched, parent is launcher" (runner-identity.json 86c11d98…).
- Lock: token 992cb7e1…, stage formal, acquired 16:47:22.006Z; lock_matches_interpreter true.
- Sole server: benchmark_server.exe 32260, a child of the runner, created 16:47:24.00Z.
- No competing python or compiler processes; re-checked at 16:49:05Z.
- Runner state: state.json shows session-1-attempt-1 RUNNING with warmups started; report.json RUNNING; launcher stderr empty.

**Outlook.** The budget is about 3.5 h, including 2 × 600 s cooling. Wrapper expiry is 8 h. Expect release.json (runner_exited) at the end.

**Interpretation guard.** E2 compares different end-to-end implementations (A full-prefix forward per token vs B00 batched prefill plus cached decode). It is not an isolated causal KV-cache gain.

**While timing.** Heartbeat monitoring only: no analysis, tests, compilation, inference or code changes; no retry; no GitHub.

**Pending, each on Codex approval.**
- E2 completion review: full data plus power events over each E2 session's bounds.
- Memory probe, with its own reviewed command.
- Formal analysis, figures, report and PDF, claims and CV evidence.
- Post-study corrections.

User mastery is still pending.

Heartbeat 2026-12-06 01:40 Asia/Shanghai: E2 session1 completed24measurements+8warmups, runner-reported PASS (not independent acceptance). Runner83412 and keepawake70236 live with matching creation times; server exited normally for intersession cooling, stderr0, wrapper not released. Evidence: evidence/launches/mechanism-formal-v1/heartbeat-20261206-0140.json. No concurrent workload, rerun or analysis.

User continuation check 2026-12-06 01:50 Asia/Shanghai: retained current E2 runner83412 and awake wrapper70236. Session1 completed24+8; planned600s cooling elapsed at17:50:07Z. No duplicate Claude launch, no other benchmark or analysis. Continue existing study then independent E2 acceptance, memory and statistics/report.

## 2026-12-06 01:59 Asia/Shanghai — remaining-execution queue written during E2 timing (docs only)

**E2: RUNNING, not a result.** Read-only heartbeat at 17:58:51Z:
- session-1-attempt-1 PASS: 24 rows + 8 warmups, 16:47:22–17:40:07Z.
- session-2-attempt-1 RUNNING: warmups 5 of 8.
- Runner 83412 and sole server 80532 alive; lock present.
- Wrapper 70236 HELD; last heartbeat 17:47:29Z; no release.json.

**User authorization.** End-to-end completion: memory probe, statistics, figures, report, reproducibility, CV and independent acceptance. Codex approvals are internal; the user is needed only for real blockers or GitHub (not authorized).

**Created docs/coordination/REMAINING_EXECUTION.md** (7788643609a89ba51f19776ef046cfb6a851531e499041ddc1211b1b703f1f1b). It is a 12-step resumable checklist built from read-only inspection:
- Frozen script hashes all match the freezes: analyze 21e4c537, analyze_formal 455cf2eb, analyze_mechanism 571c5651, session_validation 7fcdc49d, measure_memory 43c95929.
- The memory probe needs a reviewed wrapper change because tools/run_with_keep_awake.ps1 hardcodes launcher -Mode formal. The launcher already supports -Mode memory. The prospective command is recorded, not executed.
- KV formula for the probe: 2·30·(L+31)·192·4, giving 2,903,040 B at L32 and 7,326,720 B at L128.
- E3 uses only existing evidence/numerical-margin-kernel-v2 (batch_trace ccb2c24b equals the current binary and is listed in the frozen manifest). Open lineage item: the reports cite build manifest 02578d69, not the frozen 099f61fc.

**Historical banners** (no other content changes) added to research-completion-checklist, formal-runbook, formal-launch-plan, report-en, report-evidence-map and cv-project-descriptions. No freeze-bound doc was touched.

No code changes, tests, builds, inference, statistics or plots. Nothing launched.

Heartbeat 2026-12-06 02:38 Asia/Shanghai: E2 session2 RUNNING,16/24measurements+8warmups; session1 retained24+8. Runner83412/server80532 and wrapper70236 live with matching creation times, no release, stderr0. Last raw write18:34:31Z within1200s per-request timeout. Evidence: evidence/launches/mechanism-formal-v1/heartbeat-20261206-0238.json. Lightweight monitoring only; no analysis, test, or duplicate launch.

Heartbeat 2026-12-06 03:46 Asia/Shanghai: E2 sessions1/2 each24measurements+8warmups runnerPASS; session3 RUNNING20/24+8warmups. Runner83412/server10632 and wrapper70236 live, matching creation times, no release, stderr0. Last raw19:42:45Z within1200s request timeout. Evidence: evidence/launches/mechanism-formal-v1/heartbeat-20261206-0346.json. No concurrent workload; final E2 independent acceptance, memory and analysis pending.


# Current authoritative checkpoint — 2026-12-06 04:21 Asia/Shanghai

This section supersedes conflicting historical status below; preserve historical evidence.

- MAIN ACCEPTED: 2160 measured +144 warmups, unchanged.
- E2 ACCEPTED by Codex:72 measured +24 warmups, all3sessions, frozen gate/session validators/order/pairs/processes/cooling and power-event checks PASS. See docs/reviews/2026-12-06/mechanism-formal-result-acceptance.json, mechanism-data-review.json and mechanism-power-review.json. Wrapper RELEASED/runner_exited; no project execution process or lock. This is data acceptance, not statistical conclusions.
- Claude invocation e2-acceptance-memory-prep-20261206 was rejected by five-hour usage limit; CLI reports reset2026-12-06 05:40 Asia/Shanghai. Logs evidence/claude/e2-acceptance-memory-prep-20261206.jsonl and stderr preserved. No memory launch or wrapper change occurred; wrapper remains4044692e. Do not repeat E2 validation/export: Codex completed these independently after rejection.
- NEXT after quota recovery: use same Claude session a3dfe2d8-6c1b-4bf2-9f5d-8e1db3185d42, model claude-opus-5-5 --effort xhigh, cwd D:/AI-Projects/CPU-Llama-Lab. Read REMAINING_EXECUTION.md. Skip completed steps1/2. Prepare minimal non-frozen wrapper LauncherMode formal|memory extension and focused tests; snapshot old wrapper. Codex reviews and issues one memory launch acceptance; then execute four-row frozen memory probe, independently validate, run frozen analyses/statistics/independent recomputation, E3lineage, figures/report/PDF/reproduction/CV. No duplicate work, no auto retries, all timings serial.
- Existing hourly automation cpu-llama remains ACTIVE; wait until reported quota reset before next Claude call. No user action needed for quota. Do not substitute models. No GitHub publication; personal mastery separate pending.

---

Heartbeat 2026-12-06 04:44 Asia/Shanghai: checkpoint unchanged. Read-only process check found no experiment/Claude project worker (only this monitoring PowerShell); evidence/PILOT_RUNNING.lock and results/mechanism-memory-v1 absent. Main and E2 remain independently accepted. Preserved Claude usage_limit_reached evidence reports reset05:40; no premature API retry, experiment launch, or accepted-task rerun. Next hourly continuation should check quota recovery and proceed with step3 wrapper memory support and independent launch review. No user action needed.
# Authoritative continuation — 2026-12-06 04:49 Asia/Shanghai

User delegation from side chat 01a24627-137d-7eb2-9b63-d830e9a86cd6 explicitly authorizes Codex to execute remaining work, superseding Claude-only execution and quota-wait requirements. No further user permission is needed for this executor change.
- Main 2160+144 and E2 72+24 remain independently accepted; do not rerun.
- Live check: no experiment or Claude project worker; no memory output. Memory prep is now IN PROGRESS with development as sole implementation writer; review is read-only independent reviewer; research is read-only evidence support. Parent coordinates, owns logs and authorization gates.
- Next: review minimal non-frozen memory wrapper extension/tests, issue memory launch acceptance, execute once serially, independently validate; frozen analyses and independent recomputation follow, then figures/report/reproduction/CV/final review.
- Existing hourly cpu-llama automation updated to Codex execution; quota is no longer a blocker. Preserve frozen artifacts, failures, AI contribution boundaries. Personal mastery pending; GitHub publication requires user confirmation.

---

## 2026-12-06 Codex executor — memory wrapper preparation (no launch)
User switched execution back to Codex. Read current checkpoint, remaining execution step3 and project verification skill. Snapshotted original wrapper4044692e to evidence/tool-snapshots/run_with_keep_awake-4044692e. Modified only non-frozen tools/run_with_keep_awake.ps1: LauncherMode formal|memory (default formal), unchanged launcher pass-through, memory resume/sha-only refusal before acquisition; unsupported orphan options remain binding errors. Final wrapper bb750e766b601f6dcb96812883b68a87c512d8915ba4d687c0d097f3ee02eab4.
Focused command `.venv/Scripts/python.exe -X utf8 evidence/verification/keep-awake-wrapper-v4-memory/test_wrapper_memory.py` exited0, eight cases PASS: four refusals, same-thread selftest, memory/formal-default/detached-memory dryruns. Report45ae18ad965c6dda7f62441e12c20b50dabb36d4e49581d12d1336acd235b30c. All freeze-bound and accepted result files hashed unchanged; no real launch, no output/lock created. Doctor after reports idle. Wrapper diff retained; git diff --no-index exit1 means expected differences, not test failure. Generic launcher expected_rows72 is the mechanism freeze field; actual memory probe is four rows. Independent review and exact single memory launch acceptance remain pending; no Claude invocation.
# Authoritative running checkpoint — 2026-12-06 04:50 Asia/Shanghai

- Codex execution authorized; no Claude quota dependency. Main2160+144 and E2 72+24 remain ACCEPTED.
- Memory probe RUNNING, one authorized launch, not yet accepted. Dedicated permit docs/reviews/2026-12-06/memory-launch-acceptance.json (f62437ec...), wrapper review memory-wrapper-acceptance.json, wrapper bb750e76...; independent focused checks8/8 PASS.
- Launch UTC20:49:51: runner81056 created2026-12-05T20:49:51.385496Z, launcher43660; first server62608; wrapper28664 HELD on thread77520. Lock b397cd50... matches runner PID/creation/parent. Output results/mechanism-memory-v1; launch evidence evidence/launches/mechanism-memory-v1 and -keepawake.
- Expected4 fresh-process configurations, no timing claim. One execution slot only; no tests/analysis/plots during probe. No retry. On natural completion review raw hashes, four PIDs, A/B tokens, KV formula, power events and wrapper release before frozen analyses.
- Development executes; review independently validates; research supports references then final docs. Parent coordinates. Final statistical/report deliverables remain pending; user mastery separate; GitHub not authorized.

---

2026-12-06 continuation incident: development and research Codex agents returned platform usage-limit errors after the memory probe launch; original local probe is unaffected and must not be restarted. Root takes over remaining execution/documentation. Review agent still active at observation; separate review remains required. Preserve completed wrapper tests/permit/launch. This is an agent availability event, not an experiment failure.

2026-12-06 05:06 Asia/Shanghai — computational completion awaiting final manifest sign-off.
- User-authorized Codex takeover removed Claude-only/quota blocking; hourly automation updated. Development/research agents later hit platform quota; root continued execution, separate review agent remained available.
- Memory one-shot4rows completed UTC20:57:13, wrapper RELEASED same thread/runner_exited. Independent memory acceptance PASS7fb9a946..., fourfreshPIDs, KV formula/token equivalence/formal-token matching, complete power-window negative with historical positive control.
- Frozen analyses executed once after memory acceptance: main2160 andE2 72 PASS. Independent recomputation214values within1e-12 (max main6.3428e-13); secondseed sensitivity retained, no retuning. Primary B11/B00=.9942916653 CI[.9875875436,1.0008510795], no5%gain evidence. Longprompt exploratory gains retained, E2confound explicit.
- E3 summary2560correlated entries no top1flip; original embedded historical manifest reconstructed exact02578d69. Initial full-source-map equality assertion failed because Pythonharness changed; attempt1script/error retained, corrected compiled-only29files+identicaltrace check passed. No inference rerun.
-74unittest regression checks PASS. Fresh deterministic main/E2 analyses exactly reproduce entire JSON. No benchmark rerun.
-8final figures generated with source data/provenance; independent numeric review PASS. Earlier memorylegend overlap retained inmechanism directory; fixedlayout mechanism-v2 used inreport, numericsunchanged.
-Report5pages+summary1page, allpages rootvisualreviewPASS, independent reviewer sampledkeypages; text/AI/CVwording fixed. CV3English+3Chinese versions, reproductionguide, claims/evidencemap/AIusage and deliveryindex prepared. final-content-acceptance PASS; finalmanifest100files SHA b189c47aaefdfb3535a6e964f37df775b1dbee54e0b8fedeefb23a60b4ab88d5 awaiting independent final signature.
- No localcommit/push; historicaldirtytree preserved, exactartifacts hashbound. Usermastery, cleanmachine, Linuxleaks/futurefeatures remain separate unverified limitations.
# FINAL ACCEPTED CHECKPOINT — 2026-12-06 05:08 Asia/Shanghai

Computational engineering-research deliverables COMPLETE and independently accepted. Do not restart any completed experiment or Claude session.

- Final independent acceptance: docs/reviews/2026-12-06/final-delivery-acceptance.json, SHA25637ebb4805fedad6bf93a60708bafef22bc8d8222aac615888ae2b6c69585bebe.
- Artifact manifest: evidence/final/manifest.json, SHA256b189c47aaefdfb3535a6e964f37df775b1dbee54e0b8fedeefb23a60b4ab88d5;100/100hashes independently verified. Frozen gates and contentbindings all PASS.
- Accepted main2160+144; E2 72+24; memory4freshprocesses. Frozen analyses and214number independent recomputation PASS; same-machine fullJSON reproduction exact;74regression tests PASS. E3lineage resolved via exact embeddedhistoricalmanifest reconstruction and identical trace/compiledsources. Allfailed attempts preserved.
- Primary result B11/B00 atL128/O128=.9942916653,95%CI[.9875875436,1.0008510795]: no5%gain evidence; exploratory longprompt gains1.21–1.29x. E2ratios26.68/39.25 compare different end-to-end strategies, NOT isolated causal cache gains.
- Deliveries: docs/DELIVERY_INDEX.md; docs/pdf/report-en.pdf (5pages), summary-en.pdf (1page); source reports,8finalfigures/sourcevalues, reproduce.md, claims.csv, report-evidence-map.md, bilingualCV3versions, AI_USAGE.md. FullPDFvisual+independentnumerical/content reviews PASS. Final memoryfigure directory mechanism-v2; earlierlayout retained.
- Execution ended, no lock/process remains. User-authorized Codex completed remaining work afterClaude and twoagents quota limits; reviewer remained separate. No benchmark rerun, noGitcommit/push. Existing hourly cpu-llama monitoring is being deleted because this delivery task is complete.
- Separate limits remain NOT_VERIFIED/NOT_AUTHORIZED: userpersonalunderstanding/unaidedimplementation/oraldefense; clean-machine rebuild; Linuxleaktesting; top-p/repetitionpenalty and futureSIMD/CUDA/quantization; poststudy runner sleep/statushardening; GitHubpublication. These are explicit scope boundaries, not completedclaims.

Next user-facing work is optional personal learning/reproduction or a separately authorized new study; do not automatically launch it. GitHub public upload needs userconfirmation.

---

Final monitoring closure: automation_update(mode=delete,id=cpu-llama) returned deleteStatus=deleted after independent delivery PASS. No scheduled continuation remains for this completed task. Final deliverables are indexed in docs/DELIVERY_INDEX.md; no GitHub upload performed.

---

2026-12-06 05:56 Asia/Shanghai — report v2 mathematical/statistical expansion COMPLETE, independent PASS.

- User explicitly authorized document deepening with formulas, symbols, derivations, project examples and authoritative references, preserving all results and with no new experiments. Root read existing checkpoint/report/analyses/reviews and applied nature-statistics and document-equation guidance. Installed TinyTeX allowed native LaTeX math rather than raw-LaTeX text in the old simple renderer.
- Created versioned docs/report-v2 report.pdf/tex (13pages,25numbered equations,12references), summary.pdf/tex (1page), source verification register, delivery/reproduction index and detailed Chinese accomplishments/negative-result/application explanation. Original5page report and100file signed delivery left intact.
- Added speed-versus-latency distinction and exact reversed CI conversion; Amdahl/phase/ideal traffic models with explicit assumptions; KV shape/bytes/L+O−1; article/session/workload/path estimand; frozen article-bootstrap and linear quantile calculation; interaction proof/counterexample; LOSO and secondaryseed limits; elementwise error versus strict argmax-margin proof. All examples marked observed, hypothetical or posthoc. No academic-first/invented-architecture claim.
- Single read-only explanatory arithmetic script computed18phase ratios, real3session pairs/30article means, one fixed first-bootstrap draw, interval conversion, KV and counterexamples; it performed no full resampling/newCI/inference. Separate reviewer independently recomputed and checked evidence. All6workloads included; no selection of favorable phase cells. Source register records actual read depth and support boundaries; no cited literature used as external validation of this effect size.
- Build failures retained (working directory/argument issue, unavailable optionalmicrotype) and corrected. Initial overflow draft retained; final breakable paths and nonbreaking scientific exponents passed visual review. Root inspected13reportpages+summary; independent reviewer sampled5reportpages+summary. Native formulas/25numbers/12refs and page-bounds checks PASS.
- Reviewer identified missing direct-input provenance and an arithmetic reproduction command that would refuse an existing exclusive-create output. Added all input hashes, removed the misleading repeatable-in-place command, documented evidence preservation and kept original script/output untouched. Content review PASS after fixes.
- Newmanifest evidence/report-v2/manifest.json SHA515769f36abe98f3d28bb0676d5028bded3ec7728d5927b9d7ac48190f59e840 contains53files, chained to oldmanifest. Independent final-acceptance.json SHAef00347a266d212996c77e9ac2c28ee5d5398175b93e3ab386f9322bf187a98e PASS:53new+100oldhashes verified, content/arithmetic/provenance/layout evidence checked. Volatile logs and handoff pointers updated after signature.
- Main S=.9942916653 CI[.9875875436,1.0008510795] unchanged, corresponding point latency increase.5741%; no5%speedgain/equivalence claim. Long-prompt gains exploratory; E2batch/cache confound retained; f=.01 hypothetical. No experiments, model inference, oldtests, frozenanalysis or automation restarted. No upload/commit/push.
- AI contribution remains explicit: root authored expansion, separate agent reviewed; this is not external peer review. User personal mastery/unaided implementation, clean-machine rebuild, Linuxleak testing and future features remain separately unverified. GitHub publication still unauthorized. Current reading entry docs/report-v2/README.md; no remaining task in this documentation revision.

2026-12-06 — graduate-application writing-teacher pack delivered.
- User prioritized complete teacher material over staged personal tutorials: sections1–3brief architecture/question/formulas,4–6detailed methods/experiments/results/application writing; latestreport included. No further personal-learning gate required for producing material, but ownership/experience stays explicitly pending.
- Read currentreportv2, statistical design, acceptances and contributionrecords; verified100original+53reportfiles unchanged. Applied documents skill with bundledPython/python-docx, nativeWordPDF export (Windows has no bundledLibreOffice; soffice unavailable), bundledPoppler rendering.
- Authored12078character Chinese source with concrete failure/debug/recovery episodes, all6B11result rows, limits, fact-basedparagraphs, threeCVversions, teacherforwardingtext and personalconfirmationtable. FinalWord/PDF11pages after paragraphspacing refinement;12pagedraft retained internally. Separate reviewer read fullcontent and independently matchednumeric rows; finaladdition74harness/12ASan separatelychecked and sourcebound. Content-review-final PASS; no experiment/oldtest/newCI run.
- Root inspected all11finalpages; native tables,repeatedheaders,relativePDFlink,pagefields,criticalnumericstrings,Unicode text and packagecopyhashes verified. Word usesTimesNewRoman withSimSunChinese glyphs. No clipping/overlap/missingglyphs observed. Reviewer did content; root did layout/packageQA; not externalpeerreview.
- docs/application-materials-v1 contains teacherWord/PDF/MD, latestreport13pages+summary1page originalcopies, sourcebounds and contribution/acceptance excerpts. ZIP contains13files,944346bytes, SHA87459c90ae3fe28c2e3f2c2a791fd521e9449e2591ee448477c41d1e057810cf; ZIPCRC and everycontenthash PASS. Internal evidence: evidence/application-materials-v1/document-qa.json, package-verification.json, review/content-review-final.json.
- No source/result/formalreport or previoussignature modified. No modelweights/rawcorpus/secrets packaged, no externalmessage sent and noGitHubpublication. Personalroles/dates/reflection remain teacherconfirmationitems, not inventedfacts. CURRENT_CHECKPOINT andhandoffentry updated; computational queue staysclosed.

2026-12-06 — user-authorized first-person revision delivered as infra1的简介.
- Retained detailed research content and all results; rewritten voice/title/section6, added degree-direction mapping and one ready-to-send WeChat paragraph. Explicit AI assistance and personal-contribution boundaries remain. No invented unaided coding or personal emotional story.
- New docs/infra1-introduction-v1 contains12page PDF, DOCX/MD, WeChat text and byte-identical latest report/summary/support copies. Independent contentreview PASS; root inspected all12pages and checked names,numbers,Chinese text,native tables/pagefields,old manifests and ZIP integrity. Evidence in evidence/infra1-introduction-v1; no experiments or original analysis rerun.
- Official UCL DSML page read; Imperial StatisticsDSML and Edinburgh HPCDS official search results checked, full-page access unavailable and reading depth disclosed. Examples indicate subject fit only, no eligibility/offer claim.
- infra1_资料包.zip SHA58076da4e0ba12c13ff894d023c02e1201fea0ea8132626ab6539a8059423ec3;13files. Previous100+53signedartifacts and original application materials unchanged. No external message sent, no public upload. Updated live checkpoint.
