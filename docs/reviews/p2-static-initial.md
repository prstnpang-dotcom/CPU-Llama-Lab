# P2 static review, first pass

2026-12-03. Implementation in progress; no P2 acceptance implied.

R3: test_ops close(a,b) accepts NaN because abs(NaN)>tolerance is false. Require finite checks and a negative test showing NaN fails. Developer notified.
R4: RMSNorm float squared sum can overflow for finite large x and silently yield zero normalization. Require defined behavior, preferably rejection of nonfinite intermediate/results for this strict baseline, with retained failing regression.
R5: RoPE nonzero position tests only check first pair. Add multiple heads and non-first frequency at position 7, independent formula/reference.
R6: weight exporter assigns a constant source_revision to arbitrary --model-dir. Research and development notified to verify actual source hash/revision provenance before labeling exports.

Pending: C++ loader, cache, real-model reference, causal invariance, sessions and stream behavior.
