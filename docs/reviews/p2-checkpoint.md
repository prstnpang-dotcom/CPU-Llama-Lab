# P2 independent checkpoint — 2026-12-03

Overall PARTIAL. Implemented real-model smoke accepted only for the tested five-token prefix.

- Independently ran `build/release/Release/infer.exe models/smollm2-fp32 docs/reviews/real-logits.bin 504 3575 282 4649 314`.
- Independent NumPy comparison against retained HF CPU eager FP32 reference: finite=true, allclose=true (atol=1e-4,rtol=1e-3), max_abs=8.392333984375e-05, argmax equal at all 5 positions. Evidence real-comparison.json. This is one prefix, not broad numerical equivalence.
- Fresh release build and CTest 3/3 passed after NaN assertion rejection, RMS overflow rejection and multihead position-7 RoPE checks were added.
- Live token_server reset and invalid-token recovery driven through stdin: expected IDs 198,282,reset,198,error,198. Evidence server-reset.json; passed.
- Manifest malformed cases duplicate name/overlap/invalid schema/config/revision each refused with relevant validation error in reference environment. Evidence manifest-cases/results-reference-env.json. Initial default-Python attempt failed on missing safetensors and is preserved separately; not counted as success.
- Full shape validation added to C++ loader; Python preflight performs manifest/hash validation. Raw C++ loader does not itself authenticate JSON/hash; these are separate boundaries.

Remaining: independent full-recompute reference path, chunk prefill/cache equality, 1024-capacity boundary, broad prompts/lengths, per-layer comparison, real-model ASan run, chat EOS/Unicode/stops/multiturn and sampling. Chat final flush may emit replacement character when generation stops halfway through a UTF-8 sequence; developer notified. No P2 completion or optimization claim accepted. User learning remains pending.

Review fixtures use hard links to the unchanged original weight file to avoid duplicate 538 MB copies; no review writes to these weight links. Internal review directory is not a public release artifact.
