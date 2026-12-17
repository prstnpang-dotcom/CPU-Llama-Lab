# Final claim-to-evidence map

| Report claim | Primary artifact | Separate check / limit |
|---|---|---|
| Main2160+144 accepted | results/main-formal-v1/accepted_sessions.json | docs/reviews/2026-12-06/main-formal-result-acceptance.json |
| E2 72+24 accepted | results/mechanism-formal-v1/accepted_sessions.json | docs/reviews/2026-12-06/mechanism-formal-result-acceptance.json |
| Main ratios/CIs/session/interaction | results/derived/main-formal/report.json | evidence/verification/formal-analysis-recompute/comparison.json |
| E2 strategy ratios/CIs | results/derived/mechanism-formal/report.json | same independent recomputation; E2confound disclosed |
| Memory4cells | results/mechanism-memory-v1/raw.jsonl | docs/reviews/2026-12-06/memory-result-acceptance.json |
| E3 2560positions and lineage | evidence/verification/e3-margin-summary/report.json | originalcomparison/margin hashes and reconstructedhistoricalmanifest; correlatedcoverage |
|32logitchecks/ASan12 | docs/reviews/2026-12-04/formal-prerequisites.json | originalbuild/ASan/naturalcomparison evidence bound within |
|74harness tests | evidence/verification/final-tests/stderr.txt | stdout and exit captured in WORK_LOG/final verification |
| Negative pilot/tile selection | results/derived/pilot-smoke-v1/report.json; results/derived/tile-selection-v1/report.json | retained development studies, not formal primary result |
| Sleep-invalidated attempt | results/main-formal-v1/session-3-attempt-1 | docs/reviews/2026-12-05/sleep-recovery-acceptance.json |
| Figures | docs/figures/*/provenance.json and plotted-values.* | source hashes and numeric values; renderedbytes environmentdependent |
| Claim wording / ownership | docs/claims.csv; docs/AI_USAGE.md | user mastery remains NOT_ESTABLISHED |

Paths are relative to the repository root. Full hashes are in the artifact JSON files and final manifest. No future/planned experiment is used as evidence.
