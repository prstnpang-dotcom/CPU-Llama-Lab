# CPU-Llama-Lab — expanded report v2

6 December 2026. This is a versioned documentation expansion of the accepted engineering-research deliverable. It changes no original experiment, frozen protocol, formal statistic or old artifact. Its acceptance is recorded separately in `../../evidence/report-v2/review/final-acceptance.json`; consult the recorded status rather than interpreting this index as a signature.

## Deliverables

| File | Purpose |
|---|---|
| [report.pdf](report.pdf) | Full mathematical/statistical report: 13 pages, 25 numbered equations, notation, derivations, worked observations, counterexamples and 12 references. |
| [report.tex](report.tex) | Editable LaTeX source; authoritative typesetting input. |
| [summary.pdf](summary.pdf) / [summary.tex](summary.tex) | One-page explanation of scope, main evidence and unchanged negative primary finding. |
| [项目解读与申请表述.md](项目解读与申请表述.md) | Chinese explanation of actual accomplishments, contribution boundaries, negative findings and interview/CV wording. |
| [sources.md](sources.md) | Authority, consulted URLs, read depth and permitted inference for each source. |
| [../../evidence/report-v2/examples.json](../../evidence/report-v2/examples.json) | Post-hoc arithmetic from existing accepted rows: all six phase ratios, actual paired example, one illustrative bootstrap draw, interval conversion and KV counts. No new CI. |
| [../../evidence/report-v2/input-provenance.json](../../evidence/report-v2/input-provenance.json) | SHA-256 bindings for all original inputs and new explanatory scripts. |
| [../../evidence/report-v2/manifest.json](../../evidence/report-v2/manifest.json) | New version's content manifest, independently reviewed; chained to the original accepted manifest. |
| [../../evidence/report-v2/review/](../../evidence/report-v2/review/) | Separate arithmetic, mathematical, content and artifact review. |
| [../DELIVERY_INDEX.md](../DELIVERY_INDEX.md) | Unmodified original experiment/code/figure/reproduction/CV delivery index. |

## What changed

The original five-page report and one-page summary remain intact. This revision explains speed ratios versus latency reductions, the assumptions behind Amdahl-style bounds and phase dilution, KV shape/units and the last generated token, article-first paired log aggregation, the exact frozen cluster-bootstrap calculation, factorial interactions, session sensitivity and a strict argmax-margin proof. It separates observations, theory, invented illustrations and post-hoc descriptions.

The primary speed ratio remains **0.9942916653**, 95% interval **[0.9875875436, 1.0008510795]**. The positive 5% speed-ratio target is unsupported; crossing one does not establish equivalence. The 1% optimizable fraction is a hypothetical illustration. E2's 26.68x/39.25x results remain confounded end-to-end strategy comparisons, not isolated causal cache effects. Secondary-seed sign sensitivity is retained.

## Windows commands: documents only

From PowerShell, using the existing environment (no dependency update required):

```powershell
Set-Location 'D:\AI-Projects\CPU-Llama-Lab'
# Reuse the accepted explanatory examples; rebuild documents only.
& '.\.venv\Scripts\python.exe' 'tools\report-v2\build_report.py'
Push-Location 'docs\report-v2'
& 'C:\ProgramData\TinyTeX\bin\windows\pdflatex.exe' -interaction=nonstopmode -halt-on-error report.tex
& 'C:\ProgramData\TinyTeX\bin\windows\pdflatex.exe' -interaction=nonstopmode -halt-on-error report.tex
& 'C:\ProgramData\TinyTeX\bin\windows\pdflatex.exe' -interaction=nonstopmode -halt-on-error summary.tex
Pop-Location
```

The existing `report.pdf` is the reviewed artifact. A later LaTeX run can change PDF metadata/bytes without changing the mathematics; regenerated artifacts require a new manifest and review, not silent reuse of this signature. TinyTeX uses installed standard packages and native vector mathematics. The initial failed compile attempts and the first layout draft are retained in `evidence/report-v2`; optional `microtype` was removed because it was unavailable. No engine or benchmark was built or run for this revision.

`compute_examples.py` is the retained, already-executed arithmetic script. Its exclusive-create output deliberately refuses to overwrite the existing accepted `examples.json`; it is not a repeatable in-place command in this delivery folder. Inspect its formulas together with the separately written `review/check_examples.py` and `examples-review.json`. A future arithmetic reproduction should use a separate copy/output location and a fresh review; do not delete or overwrite signed evidence to make it run. The commands above reuse the checked examples rather than claiming to recompute them.

Existing engine reproduction instructions remain [../reproduce.md](../reproduce.md). Reproduction commands in that document are guidance, not evidence of a clean-machine check performed in this revision. No old experiment continuation or automation should be restarted from this document.

## Contribution and limits

Codex prepared this expansion and its explanatory arithmetic; a separate review agent independently checked computations and document content. Prior Claude/Codex contributions remain disclosed in the original AI-usage record. Agent review is not external peer review. The user set the objective and scope, but unaided implementation, personal explanation and oral-defense mastery are not established by generated artifacts. The same single-device/model, selected-corpus, session, numerical-mode, memory-sampling and measurement-control limitations apply. Public GitHub upload still requires explicit user confirmation.
