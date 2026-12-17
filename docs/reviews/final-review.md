# Final independent review — 2026-12-03

## Verdict
**PARTIAL engineering milestone. P2 numerical acceptance remains blocked; do not enter P3 or claim the complete research project is finished.** Default FP32 accumulation still fails its planned logit tolerance. The separately named double-linear diagnostic candidate passing does not repair or certify that default path.

## Independently demonstrated
- Windows C++ baseline builds; tensor indexing/shape/overflow and matmul verified. Initial finite-input arithmetic overflow returning success was reproduced and repaired.
- Real SmolLM2-135M five-token FP32 smoke agrees with HF within planned tolerance and all 5 argmax IDs match.
- Real 16-token independent layer-major full forward equals cached decode; future-token invariance, chunk 5+11, reset, negative token and capacity=16 boundaries pass in both Release and Windows ASan.
- Release test_model SHA256: ac6fb5e7ef4f8c6cd7b68dc8d71b59398ede3ae34fd528081879bcb7c5cdf04d (final-real/report.json).
- ASan test_model SHA256: e81e33b38f5b4d4e97f591b7cbd0a99c2270893ea83f18889532bc4997634aa1 (final-asan/report.json). These hashes identify the actual reviewed binaries, not all later source changes.
- Four NumPy FP64 operator fixtures and four chat utility boundaries pass. Live sampled chat with two turns/reset/third turn exits cleanly (chat-sampled.json). Public chat arguments subsequently changed to explicit --sampling; prior smoke command must add --sampling sample to reproduce sampled behavior.
- Manifest duplicate/overlap/schema/config/revision malformed cases reject with relevant errors. Verification wrapper now preflights the manifest: independent wrong-schema run returns 1 and commands.json contains only preflight, proving build/inference were not reached (gate-rejection/commands.json).

## Numerical finding and diagnostic candidate
Default FP32 prefix32 has 47/1572864 logit entries outside abs_error <= 1e-4+1e-3*abs(reference), concentrated near zero at position31. All 32 top1 IDs agree. Detailed failing values retained in logits-tolerance-failure.json and evidence/numerical-failure-fp32. Earlier broad PASS statements are superseded.

Independently reran compare_layers.py with build/diagnostic-double/Release/trace.exe on separate prefix32-diagnostic-double and prefix128-diagnostic-double directories. Both PASS under unchanged planned logit tolerances:
- 32 positions: max_abs 8.392333984375e-05; relative L2 1.3444697864453209e-06; top1 32/32.
- 128 positions: max_abs 9.250640869140625e-05; relative L2 1.4110929523029904e-06; top1 128/128.
- Diagnostic trace SHA256 a32e313bba867fd90849fdacd781912e71db656b8d0667844c119990f166540b.
- All 31 hidden boundaries finite and meet separately declared exploratory tolerance 1e-3+1e-4*abs(reference). This is not a formal universal bound. These are a small set of fixed prefixes, not broad model correctness proof.
The candidate uses double accumulation for linear operations, so cannot be labeled unchanged FP32 accumulation or used to erase the baseline failure. Adoption requires explicit numerical-mode/protocol revision and affected acceptance reruns.

## Remaining and next decision
Blocking full P2/research acceptance: resolve default numeric failure or formally select and freeze a justified new arithmetic mode; rerun affected tests; complete required CLI/session boundary coverage; user learning/reproduction evidence. No speedup or academic novelty supported yet.
Later scope: top-p/repetition penalty optional; workspace/tiled matmul and controlled experiments belong to P3 onward. Linux leak checks NOT_RUN; Windows ASan is not leak proof. Publication and application submission not performed.

Source-generated tests do not establish the user's unaided competence. The defensible current artifact is an AI-assisted C++ inference prototype with independent verification, a retained numerical failure, and a separately tested diagnostic candidate.
