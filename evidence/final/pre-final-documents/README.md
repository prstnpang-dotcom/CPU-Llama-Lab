# CPU-Llama-Lab
C++17 CPU inference engineering research, with a working specialized SmolLM2-135M FP32 forward path and greedy chat bridge.
Real-model correctness checks are developmental; no performance improvement or completed research claim yet.

## Windows commands
Run from repository root:
```powershell
python -X utf8 scripts/doctor.py --out evidence/environment.json
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1
python -X utf8 scripts/verify.py --suite tiny --out evidence/verification/tiny
"2 3 2 1 2 3 4 5 6 7 8 9 10 11 12" | build/release/Release/cpu_llama.exe matmul
```
Expected CLI output: `[58,64,139,154]`. Errors return exit code 2.
`build.ps1 -Preset asan` creates a separate Windows ASan build. ASan is not a leak check.

Tensor owns row-major storage, validates dimensions and overflow, exposes checked indexing.
Matmul accumulates FP32 in fixed k order; no BLAS or Python forward implementation.
See docs/implementation-guide.md for learning checkpoints. Personal mastery remains unverified.

## Real model and chat
Use the project CPU reference environment, `.venv/Scripts/python.exe` (locked in requirements-reference-win.lock.txt).
```powershell
.venv/Scripts/python.exe -X utf8 scripts/export_weights.py --out models/smollm2-fp32 --verify-only
python -X utf8 scripts/verify_model.py --out evidence/verification/real
python -X utf8 scripts/verify_model.py --asan --out evidence/verification/real-asan
.venv/Scripts/python.exe -X utf8 scripts/chat.py --max-new-tokens 64
```
`/reset` clears history, `/quit` exits. Chat uses C++ greedy generation and Python tokenization. Each turn replays the full exact chat template; token-step KV is reused within a turn. Prefill uses a layer-major batch projection; whole and chunked paths are validated separately.
`infer MODEL_DIRECTORY OUTPUT_LOGITS TOKEN_ID...` writes float32 little-endian logits for every input position. Direct C++ entry points validate shape/range but do not validate SHA256 manifests: run the Python export verification gate first. Chat performs that gate automatically.
`verify_model.py` aborts after any failed build and binds the binary hash before/after running. Never invoke an old executable after a failed build.

Full sequence `forward_full` is layer-major and does not access persistent KV; it provides an independent causal attention schedule for comparison with incremental decode. The core differential test uses 16 positions and capacity16. The separate test_session executable checks capacity1024; consult its retained evidence for current execution status. Chat supports `--sampling sample --temperature 0.7 --top-k 10 --seed 42`; default `--sampling greedy` selects greedy. Explicit temperature must be positive; k above vocabulary is clipped. Top-p and repetition penalties remain unimplemented.

## Original strict-FP32 numerical gate: blocked
Strict FP32 passes the short smoke but fails the predeclared mixed logit tolerance on 32/128-position fixtures (47 values at position31); matching greedy tokens does not waive this failure. See evidence/numerical-failure-fp32 and docs/WORK_LOG.md. Do not use this original mode for output-preserving optimization claims. Protocol v1.1 selects a distinct candidate subject to its own acceptance.
`CPULAB_DOUBLE_ACCUM=ON` began as an isolated diagnostic and is now the explicitly named v1.1 research candidate, not the strict-FP32 implementation and not a proven performance optimization. Its results are under evidence/diagnostic-double.

## Protocol v1.1 research candidate (2026-12-04)
The named mode `fp32-storage-fp64-linear-v1` uses FP32 storage/activation with FP64 linear reductions. Original strict-FP32 failures remain reproducible in `release`; they are not reclassified as passes. See docs/protocol-v1.1.md.
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1 -Preset research
python -X utf8 scripts/verify_model.py --preset research --out evidence/verification/research
python -X utf8 scripts/verify_model.py --preset research-asan --out evidence/verification/research-asan
.venv/Scripts/python.exe -X utf8 scripts/chat.py --exe build/research/Release/token_server.exe --sampling greedy
```
Prefill now executes a layer-major matrix projection over the incoming chunk, with correct absolute positions and prefix-limited causal visibility. Normal chat computes only last-position vocabulary logits; batch_trace explicitly requests all logits for numerical diagnosis. Zero output length (`--max-new-tokens 0`) is accepted without forward calls. Validation of this candidate does not establish performance improvement.

## Controlled runtime variants (P3 development)
`B00` uses local step/request buffers and untiled projections. `B10` retains nine projection/activation buffers across calls. `B01` tiles token/output axes; `B11` combines both. Every output cell retains ascending reduction order in the named arithmetic mode. B00 already reuses buffers across layers; W is a cross-call lifetime change, not a removal of all allocations.
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1 -Preset variants
build/variants/Release/test_variants.exe models/smollm2-fp32
build/variants/Release/allocation_probe.exe models/smollm2-fp32 B10
```
Expected test_variants output is twelve PASS lines, covering four variants and tiles16/32/64. allocation_probe is instrumented and must not be used for timing. Core binary/source identity is `build/variants/build-manifest.json`; accept only PASS and matching executable hashes.
`benchmark MODEL VARIANT TILE O TOKEN...` uses two warmups in the same loaded model followed by one fixed-length measured request. Request timing includes reset/preparation and greedy selection, excludes model loading and logging; decode calls are O-1. It reports both warmup durations separately. Running it is gated by numerical review and the experiment runner. There is no demonstrated speedup yet; formal experiments remain unexecuted.

## Retained negative development pilot
The eight-row development smoke at commit15cb888 (two train articles, L32/O32, tile32) measured paired B11/B00 speed ratio0.56589: B11 took about1.77 times as long. This is a small development observation, not formal population evidence. Most of the difference was in decode; W was approximately neutral. Static inspection suggests the tiled M=1 path adds tile scratch initialization and indirect loop/index overhead where the scalar baseline keeps a single accumulator. Cache-miss effects were not measured. The result remains preserved even if a later version improves.
