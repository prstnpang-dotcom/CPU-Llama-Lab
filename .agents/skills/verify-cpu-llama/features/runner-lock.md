# Ownership-safe JSON run lock

The global lock `evidence/PILOT_RUNNING.lock` serializes every timed runner and the memory probe. v1.3 writes JSON with an owner token and releases the lock only if it still carries that token.

## Sub-features

- `lock-create` is an exclusive create (`O_CREAT|O_EXCL`). The body holds `schema: cpulab-run-lock-v1`, `token`, `pid`, `process_creation_utc` (Windows GetProcessTimes), `acquired_utc`, `stage`, `out`, and the identity or freeze hash.
- `lock-refuse` means any existing lock is refused with a description of its holder: a JSON lock with its PID and creation time, or a legacy plain-PID lock that "only a reviewed manual removal may clear".
- `lock-owner-release` means release succeeds only with the matching token. A crashed owner's lock stays in place, and no other process can take it over or remove it.

## How to get to it (user POV)

- Start a runner while another holds the lock: it stops before writing reports.
- Read the lock with `.agents/skills/verify-cpu-llama/scripts/runner-doctor.ps1`, which prints the lock kind and content.

## Driving it with unittest and fake processes

- **Lock behaviour.** `.venv\Scripts\python.exe -X utf8 tests/test_runner_policy.py`. Expect `OK` for class `RunLock`:
  - exclusive JSON creation and owner-only release;
  - legacy lock refusal;
  - a fake child that acquires and crashes with `os._exit(3)`, leaving a lock that the parent can neither take nor remove;
  - a clean child that releases its own lock;
  - structural checks that the runner and memory probe use `acquire_lock` and `release_lock`.

## Gotchas

- Never delete a lock automatically. First verify that its PID (and creation time) is gone, archive the lock bytes and record the removal, as in `evidence/recovery/long-pilot-v1-attempt-2-launcher-run-2/lock-removal-record.json`.
- With a Python 3.12 venv, `.venv\Scripts\python.exe` is a redirector. The lock PID is the child interpreter, not the PID returned by Start-Process.
