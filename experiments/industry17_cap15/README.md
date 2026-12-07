# 17-industry 15% cap sensitivity

This isolated experiment changes the per-industry upper bound from 20% to 15%. It uses the same 17 industries, saved forecasting inputs, frozen model settings, DRO radius (selected under the 20% cap), dates, decision rules, costs, and 40% requested K-means cluster cap as the parent run. The 2015–2026 findings are exploratory because this cap was tested after the other cap results were inspected.

## Results

- [Main report](SEVENTEEN_INDUSTRY_REPORT.md)
- [Matched 15%, 20%, 30%, no-cap comparison](CAP_COMPARISON.md)
- [Bootstrap intervals and interpretation](FINAL_INTERPRETATION.md)
- [All uncertainty tables](final_tables.md)
- [Machine-readable cap comparison](cap15_comparison_intervals.json)
- [Machine-readable uncertainty intervals](bootstrap_intervals.json)

## Reproduce

From `/Users/sanewu/Desktop/242`, using `Team5_Portfolio_Project/.venv/bin/python`:

1. Run `experiments/industry17_cap15/02_test_evaluate.py` for the fixed-parameter forecasts and backtests.
2. Run `experiments/industry17_cap15/03_uncertainty_analysis.py` for paired 12-decision moving-block intervals.
3. Run `experiments/industry17_cap15/04_compare_caps.py` for matched cap comparisons.

`01_fit_and_select.py` contains shared model definitions and a guard against reselection. Do not run selection for this sensitivity. `frozen_params.json`, `CAP_SENSITIVITY_MANIFEST.json`, and `LEAKAGE_AUDIT.log` document the inherited settings and monthly timing.

The 15% single-industry cap held on every saved decision. The separate requested 40% cluster cap required relaxation on 45 of 590 decisions, reaching 42.5%; those group policies are variable-cluster-cap policies.
