# Team 5: uncapped 17-industry sensitivity

This folder reruns the 17-industry portfolio test without a per-industry or cluster upper-weight cap. Portfolios remain **long-only and fully invested**. The 20% and 30% experiments remain unchanged.

The 2015–2026 forecasts are byte-identical to the capped experiments. The data vintage, target, dates, models, Ridge/LASSO/PCA settings, DRO radius, CVaR setting, and cost grid remain fixed. The DRO radius was selected on validation data under the original 20% cap and was **not reselected** for the no-cap policy. The 2000–2014 selection audit is copied from the 20% run; the no-cap script logs its own 141 monthly test refits.

## Results

- [CAP_COMPARISON.md](CAP_COMPARISON.md): direct 20%, 30%, and no-cap outcomes, paired 12-decision block intervals, cost sensitivity, and uncapped concentration.
- [SEVENTEEN_INDUSTRY_REPORT.md](SEVENTEEN_INDUSTRY_REPORT.md): full uncapped forecast, portfolio, and cost tables.
- [FINAL_INTERPRETATION.md](FINAL_INTERPRETATION.md), [final_tables.md](final_tables.md), and [bootstrap_intervals.json](bootstrap_intervals.json): within-no-cap interpretation and intervals.
- [LEAKAGE_AUDIT.log](LEAKAGE_AUDIT.log) and [NO_CAP_MANIFEST.json](NO_CAP_MANIFEST.json): timing and design record.

## Reproduce

Using `Team5_Portfolio_Project/.venv/bin/python`, run `02_test_evaluate.py`, `03_uncertainty_analysis.py`, then `04_compare_caps.py`. `01_fit_and_select.py` supplies frozen forecasting and optimizer functions and deliberately refuses to reselect parameters. The comparison script reads the neighboring 20% and 30% decision files.

This no-cap setting was requested after the capped outcomes were viewed, so it is an exploratory sensitivity. French industry portfolios are research constructs and transaction costs are assumptions.
