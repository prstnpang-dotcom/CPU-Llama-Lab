# P2 latest independent acceptance — 2026-12-03

Overall PARTIAL; formal optimization claims remain blocked by numerical gate failure.

## Accepted engineering checks
- Fail-fast release full/cache test independently PASS: final-real/report.json and commands.json. Layer-major full-sequence forward never reads incremental cache; agrees exactly with 16-token decode. Future-token perturbation, chunk 5+11, reset, invalid token and capacity=16 rejection covered.
- Same real-model test independently PASS under Windows ASan: final-asan/report.json and commands.json. Not a Linux leak test.
- Temperature .7/top-k10/seed42 live chat: two turns plus reset and third turn, clean exit, retained chat-sampled.json. This is smoke coverage, not all chat boundary behavior.
- Four chat utility boundary tests passed; four fixed operator fixtures independently matched NumPy FP64 (ops-independent.json).

## Blocking numerical finding
Independent `compare_layers.py --reference evidence/reference/prefix32` failed planned logit criterion abs_error <= 1e-4 + 1e-3*abs(reference). 47 of 1,572,864 elements failed, all observed failures at position31 near zero. Argmax agrees 32/32 and all 31 layer boundaries meet their separately declared exploratory tolerance, but neither makes failed logits pass. Detail: logits-tolerance-failure.json. Do not silently widen tolerance or describe whole model as fully aligned. Root and research notified; diagnostic investigation ongoing.

## Remaining P2 acceptance gaps
Blocking for full P2 completion: resolve or explicitly revise numerical protocol with evidence; independently exercise all required user journeys/boundaries; user learning demonstration. No formal experiment until numerical treatment is justified and frozen.
Sampling API deviations (temperature0=greedy, excessive top-k error rather than clamp) require documented revision; developer notified and reports recording it.
Nonblocking later breadth: top-p/repetition penalty are explicitly optional in first plan; Linux leakage is separately NOT_RUN, not a Windows ASan failure; performance optimizations and reports belong to later phases.
