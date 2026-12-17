---
name: verify-cpu-llama
description: Build and verify CPU-Llama-Lab Windows CLI and numerical baseline after implementation changes.
---
# Launch
From repository root run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1`.
Ready means CTest passes and `build/release/Release/cpu_llama.exe --version` exits zero.
# Doctor
Run `python -X utf8 scripts/doctor.py --out evidence/environment.json` and inspect detected Visual Studio.
# Drive
Run `python -X utf8 scripts/verify.py --suite tiny --out evidence/verification/skill-proof`.
This sends real CLI stdin, compares outputs with independent Python arithmetic, and expects invalid requests to fail.
# Evidence
Retain report.json with input, expected, actual stdout/stderr, return codes and binary/source hashes.
No pretrained model is exercised. No server, credentials or external network is needed.
# Cleanup
All subprocesses are synchronous and terminate; no persistent process or scratch data is created. Keep build files and all evidence. Confirm `Test-Path evidence/verification/skill-proof/report.json` returns True after driving.
# Helpers
scripts/build.ps1 configures/builds/tests. scripts/doctor.py records environment. scripts/verify.py drives CLI; `--help` documents arguments. Never run concurrent builds in the same build directory.

# Real model journeys
Run `.venv/Scripts/python.exe -X utf8 scripts/export_weights.py --out models/smollm2-fp32 --verify-only` first.
Run `python -X utf8 scripts/verify_model.py --out evidence/verification/real` (or add `--asan`). It builds fail-fast, drives real C++ test_model and binds binary hashes. A failed build forbids execution of stale binaries.
Chat: `.venv/Scripts/python.exe -X utf8 scripts/chat.py --max-new-tokens 8`; enter `The capital of France is`, `/reset`, `/quit`. Expected readable generated text, reset acknowledgement and clean exit, not a guaranteed fixed answer across revisions.

# Protocol v1.1 candidate
Use `python -X utf8 scripts/verify_model.py --preset research --out evidence/verification/research` for FP32-storage/FP64-linear candidate; `--preset research-asan` for its Windows ASan build. The original release mode remains strict-FP32 and its HF numerical failure is retained. Wrapper creates unique attempt directories and sets RUNNING/FAIL explicitly; read latest report plus its referenced attempt. Report checks actual test executable mode identity.
Batch trace: `build/research/Release/batch_trace.exe models/smollm2-fp32 OUTPUT CHUNK TOKEN...`; output is all-position FP32 logits solely for diagnostics, not a timed benchmark. Test CHUNK equal prompt length and CHUNK=7 to cover nonzero offsets.

# Experiment runner journeys (harness v1.3 candidate)
Feature index and recipes: `features/README.md` (the original engine/model/chat/variant entries are retained there). The runner is a CLI (`scripts/run_experiments.py`) plus the policy module `scripts/run_policy.py`; it starts no server of its own.
- **Launch.** Nothing to build. Use `.venv/Scripts/python.exe` from the repository root. Never rebuild `build/kernel-v2`; the bound exe/build manifest is `0debf506…`/`099f61fc…`.
- **Doctor.** Run `powershell -NoProfile -ExecutionPolicy Bypass -File .agents/skills/verify-cpu-llama/scripts/runner-doctor.ps1`. It prints JSON:
  - processes outside your own shell chain;
  - the lock state;
  - key hashes;
  - `execution_slot_idle`;
  - `authorization: NOT_CHECKED`.

  An idle slot is not permission. A real run needs a Codex-issued acceptance or freeze binding the exact current hashes.
- **Drive, synthetic (always allowed).**
  - `.venv/Scripts/python.exe -X utf8 tests/test_runner_policy.py`
  - `.venv/Scripts/python.exe -X utf8 tests/test_measurement_path_invariance.py`
  - `.venv/Scripts/python.exe -X utf8 tests/test_session_validation.py`
  - `.venv/Scripts/python.exe -X utf8 tests/test_formal_gate.py`
  - `.venv/Scripts/python.exe -X utf8 tests/test_formal_analysis.py`
- **Drive, real CLI (no side effects).** `.venv/Scripts/python.exe -X utf8 scripts/run_experiments.py --out x --acceptance y --timeout 5` must exit 2 with `unrecognized arguments`.
- **Drive, real benchmark journeys.** Pilots, formal runs and orphan recovery are BLOCKED until Codex authorizes exact hashes. Report them as NOT_RUN.
- **Evidence.** Write the following under `evidence/verification/<run-name>/`:
  - git HEAD and dirty file list;
  - every command with its exit code, stdout and stderr;
  - test counts;
  - doctor JSON before and after.

  Write PowerShell helpers with a file tool and run them with `-File`. Never name helpers with alias names such as `H`.
- **Cleanup.** The tests delete only their own temporary directories and fake-child locks. Never delete evidence, results or a real lock; never kill processes by name.
