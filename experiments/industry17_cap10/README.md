# 17-industry 10% cap sensitivity

This isolated experiment changes the single-industry weight cap to 10%. It reuses the byte-identical 17-industry saved forecasts and the parameter values selected for the earlier 20% cap experiment, including the DRO radius. No forecasting model or hyperparameter was refitted or reselected. The 2015–2026 results are exploratory because the 10% cap was requested after inspecting earlier cap results.

## Results

- [Full 17-industry results](SEVENTEEN_INDUSTRY_REPORT.md)
- [Matched 10%, 15%, 20%, 30%, and no-cap comparison](CAP_COMPARISON.md)
- [Paired uncertainty interpretation](FINAL_INTERPRETATION.md)
- [Full uncertainty tables](final_tables.md)
- [Machine-readable cap comparison](cap10_comparison_intervals.json)
- [Machine-readable bootstrap intervals](bootstrap_intervals.json)

The 10% single-industry cap held on all 590 saved rebalance dates. The separate requested 40% K-means cluster cap was relaxed on 78 of 590 dates, reaching 50%; the group policies therefore have a variable effective cluster cap.

## Reproduce

From `/Users/sanewu/Desktop/242`, run these with `Team5_Portfolio_Project/.venv/bin/python`:

1. `Team5_Portfolio_Project/experiments/industry17_cap10/run_saved_forecast_backtest.py`
2. `Team5_Portfolio_Project/experiments/industry17_cap10/03_uncertainty_analysis.py`
3. `Team5_Portfolio_Project/experiments/industry17_cap10/04_compare_caps.py`

`02_test_evaluate.py` supplies reusable backtest functions; direct execution is guarded to prevent forecast refitting. `frozen_params.json`, `CAP_SENSITIVITY_MANIFEST.json`, and `LEAKAGE_AUDIT.log` document the frozen settings and inherited timing audit.
