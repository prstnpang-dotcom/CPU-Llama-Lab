# Reproduction and interpretation

6 December 2026. Start in D:/AI-Projects/CPU-Llama-Lab. Completed evidence must not be overwritten. Reproducing accepted analyses differs from collecting new timings, rebuilding an engine or demonstrating personal mastery. Clean-machine reproduction remains NOT_RUN.

## Tested identity

| Component | Version / SHA-256 |
|---|---|
| Source commit | 989a21c0a6730ba92efbf709486f2cf3e2219fbd |
| Frozen build dirty diff | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 (empty diff) |
| Benchmark executable | 0debf506d5a509b38092472b8dda39b04b3797f3c8effeef9ec36379d2c784e7 |
| Build manifest | 099f61fc5dce92e4e6459a834bb7d982a6e15244677894dccc1759654407ee6c |
| Model revision | 5a33ba103645800d7b3790c4448546c1b73efc71 |
| Dataset revision | b08601e04326c79dfdd32d625aee71d232d685c3 |
| Article manifest | 3c0248f2db455fdd88646cff29f2f87873644e3cdb9b5da444b022b3b49593dc |
| Tokenizer | 2ab0451e9c6eaacae432504fdb34c8366b96b2cab3d800d45e352c325bc0e56b |

Windows11, Ryzen9 7945HX, MSVC19.44.35230, CMake3.31.6-msvc6. Project Python3.12.0/NumPy2.4.2; reference package inventory requirements-reference-win.lock.txt is an exact-version inventory, not a cryptographic wheel lock. System plotting Python is D:/tools/python/python.exe with matplotlib3.11.2. PDF rendering used ReportLab4.4.9. Later harness/operational/docs changes are uncommitted; source commit alone does not reconstruct all frozen harness files. Check each freeze's bound_files and final manifest. The frozen build's empty diff does not describe today's whole working tree.

## Reproduce accepted analyses without inference

Use fresh output directories: scripts intentionally refuse overwriting. Accepted-session maps exclude the whole sleep-interrupted attempt.

```powershell
Set-Location D:/AI-Projects/CPU-Llama-Lab
.venv/Scripts/python.exe scripts/analyze_formal.py --freeze evidence/freezes/main-v1/freeze.json --authorization docs/reviews/2026-12-04/main-formal-authorization.json --accepted-sessions results/main-formal-v1/accepted_sessions.json --out results/derived/reproduction-main
.venv/Scripts/python.exe scripts/analyze_formal.py --freeze evidence/freezes/mechanism-v1/freeze.json --authorization docs/reviews/2026-12-04/mechanism-formal-authorization.json --accepted-sessions results/mechanism-formal-v1/accepted_sessions.json --out results/derived/reproduction-mechanism
```

Expected PASS2160 and PASS72; JSON numeric contents match results/derived/main-formal/report.json and mechanism-formal/report.json. Current final same-machine reproduction uses separate evidence/verification/final-reproduction outputs. These examples do not instruct repeating accepted timing experiments.

Independent checker: evidence/verification/formal-analysis-recompute/recompute.py. It imports no project summarizer, independently computes article log ratios, bootstrap intervals, sessions/leave-one-session estimates and interactions, and checks within1e-12 relative error. The secondary seed is sensitivity, not a replacement chosen for a favorable result.

## Figures and PDFs

```powershell
python presentation/plot_study.py --report results/derived/main-formal/report.json --out docs/figures/reproduction-main
python presentation/plot_supporting_evidence.py mechanism --mechanism-report results/derived/mechanism-formal/report.json --memory-dir results/mechanism-memory-v1 --out docs/figures/reproduction-mechanism
python presentation/plot_supporting_evidence.py margins --out docs/figures/reproduction-margins
python presentation/plot_supporting_evidence.py development --out docs/figures/reproduction-development
# Run with a separate reporting Python containing ReportLab4.4.9:
python scripts/render_report.py --source docs/report-en.md --out docs/pdf/reproduction-report.pdf
python scripts/render_report.py --source docs/summary-en.md --out docs/pdf/reproduction-summary.pdf
```

Compare plotted-values CSV/JSON and source hashes. Numeric analyses are deterministic in the recorded environment; timing and rendered PNG/PDF bytes are environment dependent. Review every PDF page for missing figures, overflow and text readability. The installed local report runtime path is recorded in evidence/final/commands.json; it is not portable. Finalize_documents.py is a one-time assembly record that refuses an existing snapshot directory, not an idempotent document build command; render_report.py is the PDF reproduction entry point.

## Engineering reproduction in a fresh workspace only

Do not rebuild into the original evidence build/kernel-v2. Use a separate project copy/checkout preserving source and frozen harness artifacts; recreate .venv rather than copying it. See reference-environment.md and the private handoff for acquisition and snapshot limitations. Complete fresh-machine reproduction remains NOT_RUN.

```powershell
# Only in the separate reproduction workspace:
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
.venv/Scripts/python.exe -m pip install -r requirements-reference-win.lock.txt
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('HuggingFaceTB/SmolLM2-135M-Instruct',revision='5a33ba103645800d7b3790c4448546c1b73efc71',local_dir='models/smollm2-135m',allow_patterns=['*.json','*.safetensors','README.md','merges.txt','vocab.json'])"
.venv/Scripts/python.exe scripts/export_weights.py --model-dir models/smollm2-135m --out models/smollm2-fp32
.venv/Scripts/python.exe scripts/export_weights.py --out models/smollm2-fp32 --verify-only
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1 -Preset kernel-v2
python scripts/verify_model.py --preset kernel-v2 --out evidence/verification/local-reproduction
.venv/Scripts/python.exe -m unittest discover -s tests -p 'test_*.py'
.venv/Scripts/python.exe scripts/chat.py --max-new-tokens 64
```

Expected: build success before execution, finite logits passing the unchanged criterion, exact binary/mode recorded, current74harness tests passing, readable chat and /reset,/quit behavior. A rebuilt binary needs fresh validation/authorization; old permits do not certify it. Project verification skill/features contain detailed journeys. WindowsASan is not a Linux leak check. Chat uses a Python tokenizer bridge, greedy or temperature/top-k, and replays the full chat template across turns. Top-p and repetition penalty remain unimplemented.

## New timings require a new reviewed experiment

The present formal and memory studies are complete; do not relaunch. For a new study: establish correctness, review protocol/budget, use scripts/freeze_study.py --help to create a new immutable freeze, obtain an independent hash-bound authorization, verify the execution slot and use new output/log paths. Exact historical launch commands in evidence/launches/*/launch.json and docs/reviews/2026-12-06/memory-launch-acceptance.json are provenance, not commands to repeat in place. A wrapper dryrun must show the correct formal/memory mode. Memory has no resume. Never fabricate authorization or edit frozen inputs to make a gate pass.

Keep timing serial, with no simultaneous build/test/analysis/plots. Check real PID/creation/lock, survival, cooling, power events and wrapper release. Failure requires retained evidence and internal review before bounded recovery; no automatic retry or stitching invalidated rows. Keep-awake cannot prevent explicit sleep. Main session3 attempt1 stays wholly invalidated.

## Personal learning and publication

Complete learning-checkpoint-20261204.md by explaining KV state, tolerance, factorial interaction, article bootstrap, negative primary finding and E2 confound in your own words. It has not been passed for the user. Full weights, corpus text/tokens and secrets stay excluded from public source. GitHub publication requires separate user confirmation. No local commit or push is necessary for interpreting this evidence; final manifests retain file hashes and dirty-tree status.