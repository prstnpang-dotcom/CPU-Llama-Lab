# Report figure reproduction

This directory is presentation-only and does not alter the frozen inference runner. Use the system Python with matplotlib; provenance records its executable and versions.

After the formal study and independent acceptance, first run the frozen `scripts/analyze_formal.py` with the freeze, reviewer authorization and runner-produced accepted_sessions.json. It validates all accepted raw/session/warmup evidence before creating report.json. Then run:

```powershell
python presentation/plot_study.py --report results/derived/main-formal/report.json --out docs/figures/main-formal
```

The output includes two PNG figures, exact plotted values and provenance hashes. Paths above are expected destinations, not a claim that formal results already exist. The plotting script refuses non-formal or unbound reports and existing output directories. Numerical reproduction compares plotted-values.csv and report statistics; rendered PNG bytes can depend on matplotlib/font versions, which are recorded. No inference, timing, tuning or data edits are performed here.
