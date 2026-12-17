# Formal launch plan — prospective commands, NOT executed

> **HISTORICAL (2026-12-04 candidates).** These have since been executed or superseded by reviewed launches; see `docs/WORK_LOG.md` and `docs/coordination/CURRENT_CHECKPOINT.md`. The remaining queue is in `docs/coordination/REMAINING_EXECUTION.md`.

Status (2026-12-04): this file contains candidate commands only. Nothing here has run, and nothing here authorizes a run. Every launch needs:
- a Codex exact-hash review of the candidate freeze;
- a separate Codex-issued authorization file (`status: PASS`, `formal_allowed: true`, `freeze_sha256` set to that freeze's hash).

The executor never issues these.

## Candidates (record: `evidence/freeze-runs/candidate-freezes.json`, sha256 98663af1…)

| Study | Freeze | SHA-256 | Rows | Sessions | Timeout | Budget |
|---|---|---|---|---|---|---|
| Main W×K (full) | `evidence/freezes/main-v1/freeze.json` | `caa7044479a00a77d2c257f46d37047267911fe52ea8e7815a8eae2d7e6317ef` | 2160 (720 per session; 30 articles × 6 shapes × 4 paths) | 3 | 300 s | 14.18 h incl. 1200 s cooling (`results/derived/long-pilot-v1/budget.json`, reviewed) |
| E2 mechanism | `evidence/freezes/mechanism-v1/freeze.json` | `3b8d348a126e6dd6950edcf86729f850e6d0a58a7e9c05230aec5b15213679da` | 72 (24 per session; 6 articles × L32/128 × A/B00) | 3 | 1200 s | 3.49 h incl. 1200 s cooling (`results/derived/mechanism-pilot-v2/budget.json`, sha256 22110461…, review pending) |

Launcher scripts:
- `tools/launch_frozen_study.ps1` (sha256 1fa6d0d0…): hidden, detached, fail-closed preflight, exact-command logging.
- `tools/check_launch_survival.ps1` (sha256 6831b644…): separate survival check, comparing the lock's PID and creation time with the runner interpreter.

Placeholders below:
- `<MAIN_AUTH_SHA>` and `<E2_AUTH_SHA>` are the SHA-256 values of the Codex authorizations.
- The authorization file names follow `docs/formal-runbook.md`.

## Serial order (one benchmark process at a time; no concurrent build, inference or heavy analysis)

1. **Main formal study** (about 14 h; the runner enforces 600 s between its three sessions):
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/launch_frozen_study.ps1 -Mode formal -Freeze evidence/freezes/main-v1/freeze.json -ExpectedFreezeSha256 caa7044479a00a77d2c257f46d37047267911fe52ea8e7815a8eae2d7e6317ef -Authorization docs/reviews/2026-12-04/main-formal-authorization.json -ExpectedAuthorizationSha256 <MAIN_AUTH_SHA> -Out results/main-formal-v1 -LogDir evidence/launches/main-formal-v1
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/check_launch_survival.ps1 -LaunchJson evidence/launches/main-formal-v1/launch.json
   ```
2. **Wait for the main study to end and for Codex's independent acceptance.** On interruption, stop. A restart needs an orphan record or invalidation review plus a Codex resume permit, launched with `-ResumePermit` (and `-OrphanRecord` when needed). There is never an automatic retry.
3. **Cross-study cooldown of at least 600 s, then E2.** The launcher refuses until 600 s have passed since the main state's latest process end or orphan observation. It records `inter-study-cooldown.json` in the E2 log directory.
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/launch_frozen_study.ps1 -Mode formal -Freeze evidence/freezes/mechanism-v1/freeze.json -ExpectedFreezeSha256 3b8d348a126e6dd6950edcf86729f850e6d0a58a7e9c05230aec5b15213679da -Authorization docs/reviews/2026-12-04/mechanism-formal-authorization.json -ExpectedAuthorizationSha256 <E2_AUTH_SHA> -Out results/mechanism-formal-v1 -LogDir evidence/launches/mechanism-formal-v1 -CooldownAfterState results/main-formal-v1/state.json -CooldownSeconds 600
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/check_launch_survival.ps1 -LaunchJson evidence/launches/mechanism-formal-v1/launch.json
   ```
4. **After E2 ends and is accepted: fresh-process memory observations.** These are not timed and use the same E2 authorization.
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/launch_frozen_study.ps1 -Mode memory -Freeze evidence/freezes/mechanism-v1/freeze.json -ExpectedFreezeSha256 3b8d348a126e6dd6950edcf86729f850e6d0a58a7e9c05230aec5b15213679da -Authorization docs/reviews/2026-12-04/mechanism-formal-authorization.json -ExpectedAuthorizationSha256 <E2_AUTH_SHA> -Out results/mechanism-memory-v1 -LogDir evidence/launches/mechanism-memory-v1
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/check_launch_survival.ps1 -LaunchJson evidence/launches/mechanism-memory-v1/launch.json
   ```
5. **Analysis.** Run only after all accepted data exist, following `docs/formal-runbook.md` §3.

`-DryRun` prints the preflight plan and exact command without launching or creating anything. It also needs the real authorization, because it verifies the authorization's hash.
