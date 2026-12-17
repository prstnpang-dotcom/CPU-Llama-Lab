# Feature map

The verification recipes for CPU-Llama-Lab. Read `../SKILL.md` first for launch, doctor, evidence and cleanup, then use the matching file as the recipe. The engine and numerical entries are the original map (commit 989a21c), kept unchanged. The runner entries cover harness v1.3 (candidate, pending Codex review).

## Engine, model and numerical journeys (original map)

- `numerical-verification.md`: tensor baseline.
- `real-model.md`: implemented, partial P2 scope.
- `chat.md`: greedy bridge implemented.
- `runtime-variants.md`: four-path numerical acceptance; benchmark runner gated before timing.

## Experiment-runner journeys (harness v1.3 candidate)

Non-frozen orchestration: `keep-awake-launcher-mode.md` covers formal/memory mode forwarding, refusal and dryrun evidence; actual memory launch needs separate review.

| Feature | File | How it is driven now |
|---|---|---|
| Bounded request timeout bound to acceptance or freeze, plus exact pilot scope including helper hashes | `runner-timeout-policy.md` | Synthetic tests plus real CLI argument refusal |
| Stale RUNNING attempts and reviewed orphan recovery | `runner-orphan-recovery.md` | Synthetic tests; **real-runner drive PENDING** |
| Ownership-safe JSON run lock | `runner-lock.md` | Fake child processes |
| Session cooldown anchor, provenance and validation | `session-cooldown-validation.md` | Synthetic session fixtures, including Codex counterexamples |
| Measured-request path invariance against the pre-v1.3 harness | `measurement-path-invariance.md` | AST and hash checks |

## Status of items the original map listed as NOT_IMPLEMENTED

- **benchmark-and-resume.** The resident runner, resume permits and recovery are now implemented. Real benchmark journeys ran only under the pre-v1.3 harness: long pilot, with orphan recovery done manually in P0; tile selection; and mechanism pilot v1, which failed at the 300 s timeout. The v1.3 orchestrator recovery has not been integration-tested end to end with a real resident benchmark: **PENDING** until a Codex-authorized run exists. Report that journey as NOT_RUN, never as passed.
- **reproduce-report.** Still NOT_IMPLEMENTED: no raw → derived → figure → report reproduction journey exists for formal data yet, because formal data do not exist.

## Baseline preconditions for runner journeys

- Repository root `D:\AI-Projects\CPU-Llama-Lab`; interpreter `.venv\Scripts\python.exe` (Python 3.12).
- Run the doctor (`../scripts/runner-doctor.ps1`) first. `execution_slot_idle: true` means only that no competing execution-type process and no lock exist. `authorization` is always `NOT_CHECKED`, and the doctor output never grants permission to run.
- The pre-v1.3 snapshot `evidence/harness-snapshots/pre-v1.3/manifest.json` exists; the invariance journey needs it.

## Driving conventions

- Synthetic journeys use temporary directories and fake child processes. They never load the model or start `benchmark_server.exe`.
- A real runner invocation first runs `benchmark_server.exe --version` and re-hashes the weights. It then needs a Codex-issued acceptance binding the exact scope in `scripts/run_policy.py` `PILOT_SCOPE_KEYS`, or a Codex-authorized freeze. Without one, that drive is BLOCKED; report it NOT_RUN.
- Timed real runs: one hidden, detached process, stdout and stderr files, recorded launcher, interpreter and server PIDs, and a separate survival check.
- Write PowerShell helpers with a file-writing tool and run them with `-File`. Avoid helper names that collide with built-in aliases (for example `H` = Get-History) and multi-line here-strings fed through stdin.

## Proof and skip reporting

- Record revision (git HEAD plus dirty files), commands, exit codes and test counts under `evidence/verification/<run-name>/`.
- A journey needing an unauthorized real benchmark is BLOCKED with its reason; it is never weakened to pass.
- Cleanup removes only temporary directories that the tests created. Evidence is never deleted.
