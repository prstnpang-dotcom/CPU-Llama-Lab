# Measured-request path invariance

The v1.3 harness changes operational policy only. The timed request path, the resident client and every inference build input must stay identical to what produced the accepted development data.

## Sub-features

- `invariance-snapshot`: `evidence/harness-snapshots/pre-v1.3/` holds byte copies of the pre-patch `scripts/*.py` and `tests/*.py`, with `manifest.json`. All 40 equal git HEAD 989a21c.
- `invariance-ast`: the runner's `warm()` function, its measured-request loop (`for r in session_rows`), the session warmup loop and the `equivalent`/`append`/`token_hash`/`rows` helpers are AST-identical to the snapshot.
- `invariance-client`: `scripts/persistent_benchmark.py` is byte-identical (`eff9eed5…`).
- `invariance-build`: every non-Python entry in `build/kernel-v2/build-manifest.json` `source_sha256` (C++ sources, headers, CMake, build scripts) still matches the working tree. The build manifest itself (`099f61fc…`) and `benchmark_server.exe` (`0debf506…`) are unchanged.
- `harness-vs-binary`: the Python harness entries recorded in that build manifest differ after the patch. That is a harness revision, not a binary rebuild; the run identity keeps the build's recorded source hash.

## How to get to it (user POV)

- Review a harness patch before any new pilot or formal run.

## Driving it with unittest

- **Invariance.** `.venv\Scripts\python.exe -X utf8 tests/test_measurement_path_invariance.py`. Expect `OK`. If the build directory or snapshot is missing on another machine, the relevant class is skipped and must be reported as skipped.

## Gotchas

- Whitespace-only or comment-only edits inside the guarded blocks keep the AST equal. Any semantic change fails the test, which is intended.
- A new pilot or freeze must bind the new harness hashes; never reuse permits that bind the pre-v1.3 runner hash.
