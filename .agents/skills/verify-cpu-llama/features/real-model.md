# Real model
## Sub-features
Full vs cached forward, causal prefix, chunked sequential prefill, reset, configured capacity16 and invalid token.
## How to get to it (user POV)
Acquire/export verified model, then run verify_model.py.
## Driving it with Python
`python -X utf8 scripts/verify_model.py --out evidence/verification/real`
Expected report PASS with commands and binary SHA. Add --asan for Windows address checks.
## Gotchas
Does not prove capacity1024, layerwise HF differences or leak freedom. Manifest hashing is Python validation, not C++ loader.
