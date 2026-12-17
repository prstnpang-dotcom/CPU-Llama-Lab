# Independent review session — 2026-12-04

Scope: numerical-mode protocol revision and batched prefill, independent verification before P3 pilot. Formal measurements remain prohibited until protocol/data/correctness freeze. Personal learning remains separately PENDING and does not block authorized engineering work.

Initial findings (sent to development):
- Reusing verify_model --out after a previous PASS can leave old report.json PASS when a subsequent command raises; require attempt isolation or fail status lifecycle.
- compare_reference still uses exploratory max_abs/relative-L2 thresholds; acceptance must explicitly test planned elementwise logits inequality, not confuse exploratory smoke with gate.
- New mode must be identified in build/output reports; original strict FP32 failure retained, not retrospectively repaired.

Acceptance targets: nonzero-offset/chunk batch prefill vs independent full/decode; future-token causality; invalid chunks leave state defined; reset/context boundaries; reference tolerance; real Windows ASan; live chat using new batch path. Formal performance and personal competence claims excluded.
