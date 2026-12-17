# Keep-awake launcher mode (non-frozen orchestration)

`tools/run_with_keep_awake.ps1` accepts `-LauncherMode formal|memory`, default `formal`. It passes this to the unchanged launcher. Memory forbids either resume-permit argument; orphan options remain unsupported and fail parameter binding before acquisition.

First run the existing runner doctor and ensure the execution slot is idle. An idle slot never authorizes a real probe. Read `evidence/verification/keep-awake-wrapper-v4-memory/test_wrapper_memory.py` for the focused recipe: synthetic refusal cases, a one-second acquire/release self-test, formal default dryrun, memory dryrun, and detached memory dryrun. To rerun, copy the driver into a new sibling evidence directory and change its dryrun output prefix to the new directory; do not overwrite the original evidence. No test may use `-Mode run`.

Expected: eight PASS cases; exact launcher command selects `scripts/measure_memory.py` only in memory mode; no probe output, launcher directory or experiment lock created; release occurs on the acquiring thread. Every freeze-bound file and accepted study file is hashed before and after and must be unchanged. Retain command, stdout, stderr, release and identity evidence. The generic memory dryrun plan inherits `expected_rows=72` from the mechanism timing freeze; the frozen memory probe itself executes four rows.

Original wrapper snapshot: `evidence/tool-snapshots/run_with_keep_awake-4044692e/`. Latest focused proof: `evidence/verification/keep-awake-wrapper-v4-memory/report.json`. Real memory execution remains NOT_RUN until independent review and a separate exact launch acceptance. Keep-awake cannot block explicit user/application sleep.
