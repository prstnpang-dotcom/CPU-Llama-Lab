# Reproduction routes

Do not run compilation, inference or figure generation concurrently with an active timing session. Check the recorded freeze and independent review before reproducing a formal study. Rebuilding creates a new executable identity; it does not automatically inherit an old executable's execution permission.

## 1. Windows environment and model

Install a C++17-capable Visual Studio Build Tools environment with CMake and Python 3.12. The existing project helper discovers the installed toolchain. Refer to `reference-environment.md` for the exact Python environment commands and limitations of the version lock.

From the repository root after creating `.venv` and installing the lock:

```powershell
.venv/Scripts/python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('HuggingFaceTB/SmolLM2-135M-Instruct',revision='5a33ba103645800d7b3790c4448546c1b73efc71',local_dir='models/smollm2-135m',allow_patterns=['*.json','*.safetensors','README.md','merges.txt','vocab.json'])"
.venv/Scripts/python.exe scripts/export_weights.py --model-dir models/smollm2-135m --out models/smollm2-fp32
.venv/Scripts/python.exe scripts/export_weights.py --out models/smollm2-fp32 --verify-only
```

Do not publish the complete checkpoint with the source repository. Source/converted weights and full WikiText text/token files are excluded from Git. Download and export are separate from numerical acceptance; an accessible model is not proof of a correct C++ forward pass.

## 2. Build and engineering checks

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1 -Preset kernel-v2
python scripts/verify_model.py --preset kernel-v2 --out evidence/verification/local-reproduction
```

Use a new evidence directory for each attempt. A build must succeed before any corresponding executable is driven. The named research mode is FP32 storage and FP64 linear accumulation; the separate original strict-FP32 path has a retained numerical failure. Neither Windows ASan nor a successful build proves leak freedom or universal correctness.

## 3. Evidence-first result reproduction

For an existing accepted run, first validate its raw hash, expected schedule, exact numerical/code/model/data identities and accepted session attempts using the matching analysis entry point. Do not edit raw timing values. Derived reports and figures should be written to a new directory and compared numerically with the retained outputs.

The original eight-row pilot has its own concrete analysis command in `pilot-smoke-findings.md`. Later formal experiments require their frozen manifest and accepted-session map, not the pilot command. Final report and delivery-index documents identify those artifacts when available; do not infer a completed formal experiment from a draft schedule's existence.

## 4. Human understanding

Read `learning-checkpoint-20261204.md`, then explain the cache, numerical-mode and repeated-measure choices in your own words. Personal explanation is not recorded as passed until the user actually completes it. The computational artifacts can be reproducible while that learning check is still pending.
