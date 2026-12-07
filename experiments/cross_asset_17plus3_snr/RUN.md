# Reproduce the isolated 17+3 SNR experiment

Run from `/Users/sanewu/Desktop/242` with the project virtual environment:

```bash
PY=Team5_Portfolio_Project/.venv/bin/python
EXP=Team5_Portfolio_Project/experiments/cross_asset_17plus3_snr
$PY $EXP/01_fit_validate.py
$PY $EXP/02_select_policy.py
$PY $EXP/03_test_forecasts.py
$PY $EXP/04_backtest.py
$PY $EXP/05_analyze.py
```

The first two stages read the physically restricted 2000–2014 inputs only. The third stage verifies the frozen parameter hash and validation policy choice before reading test-period data. `SOURCE_MANIFEST.json` records hashes of all copied baseline inputs; the original cross-asset folder is read only. The 15% cap applies to every one of the 20 assets.

`SUMMARY.md` is the short report. `COST_SENSITIVITY.md` shows the 0/5/10/25 bp comparisons. `RESULTS.json` contains full precision metrics and paired intervals. Per-date decisions and weights are in the `*_decisions.csv` files. `validation_selection.json`, `test_refit_audit.json`, and `BASELINE_REPRODUCTION.json` record selection, timing checks, and exact baseline reproduction.

All 2015–2026 comparisons are exploratory because the broader project had inspected part of that period before this experiment.
