# Document build and root visual review

6 December 2026. Scope: documentation only. Original inference, timing studies, frozen statistics, correctness tests and automation were not run for this revision.

## Environment and executed commands

- Project Python: existing `.venv/Scripts/python.exe`, Python 3.12.0, NumPy 2.4.2 for explanatory arithmetic and report assembly.
- Document-check Python: `D:/tools/python/python.exe`, Python 3.12.0, PyMuPDF 1.28.0.
- Native typesetting: `C:/ProgramData/TinyTeX/bin/windows/pdflatex.exe`, pdfTeX 3.141592653-2.6-1.40.28 (TeX Live 2025), kpathsea 6.4.1.
- `compute_examples.py` was run once, read accepted records and wrote `examples.json` with exclusive creation. It is not rerunnable in place over that signed output. The separate reviewer recomputed its arithmetic using a different script.
- `build_report.py` assembled the versioned `report.tex` from accepted numeric inputs and the explanatory examples.
- In `docs/report-v2`, `pdflatex -interaction=nonstopmode -halt-on-error report.tex` ran twice for the final source. Final successful stdout: `latex-pass5.stdout.txt`, `latex-pass6.stdout.txt`.
- `pdflatex -interaction=nonstopmode -halt-on-error summary.tex` produced the one-page summary; stdout: `latex-summary.stdout.txt`.
- PyMuPDF rendered all report pages and the summary at scale 1.2 to `pages/`.
- `check_documents.py` verified input bindings, all 100 old manifest files, page counts, 25 equation numbers, 12 references, key numbers, absence of text outside the page and absence of LaTeX overflow/missing-character/undefined-reference errors. Results: `document-checks.json`, `input-provenance.json`, both PASS.

## Retained failures and corrections

The first build attempts used an incorrect working directory/argument interpretation, then encountered unavailable optional `microtype`. These are document-build failures, not experiment failures; their stdout remains retained. The optional package was removed, without changing equations or measurements. The first successful PDF had overlong file paths: `draft1.pdf` and `draft1.log` preserve that draft. Paths were changed to breakable `\path{}` markup, and spacing was corrected. Later visual inspection found an inline scientific exponent split across pages; a nonbreaking math box fixed the exponent. Final logs contain no overfull box, undefined reference or missing character.

The reviewer found that a suggested arithmetic reproduction command would fail over existing exclusive-create evidence. The README command was removed and correctly described as an already-executed archival script; document build commands reuse the accepted examples. No accepted output was deleted to bypass the safeguard.

## Root visual inspection

Root inspected all 13 report pages and the one-page summary. The final changed pages 7 and 8 were inspected again after the exponent fix; other mathematics and pages remained unchanged by that localized source edit. Page images are hash-bound in `document-checks.json`.

| Pages | Content inspected | Result |
|---|---|---|
| 1–2 | Abstract, primary values, speed/latency transformations, Amdahl fractions and limits | PASS |
| 3–4 | Phase components, matrix dimensions, KV factors/units and memory table | PASS |
| 5–6 | Paired log means, nested products, bootstrap subscripts/quantiles, interaction and sensitivity formulas, main table | PASS |
| 7–8 | Original figure, all six descriptive phase rows, intact scientific exponents, E2 interpretation, error tolerance | PASS |
| 9–10 | Maximum-error definition, strict margin proof, limits/AI contribution and notation table | PASS |
| 11–13 | Actual three-session example, resampling/quantile arithmetic, counterexamples, evidence paths and bibliography | PASS |
| Summary 1 | One-page overview, main numbers, formulas and unchanged limits | PASS |

Fractions, Greek letters, subscripts/superscripts and equation numbers are native vector mathematics. No cropped text, overlapping rows or unsupported glyphs was observed. Table 4 floats above a continued paragraph on page 8; the complete scientific quantities remain intact and readable. The main result table uses a smaller font to fit its six rows and three comparisons; it remains legible. No claim of accessibility tagging or universal viewer equivalence is made.

## Independent scope

The separate review agent checked arithmetic from old rows, mathematical/content consistency, source boundaries and selected final rendered pages, including the summary. Its own evidence is stored under `review/`; root visual inspection is not substituted for that review. A new manifest/signature binds this documentation revision without rewriting the old experiment signature. Personal mastery and external peer review remain outside acceptance.
