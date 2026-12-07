# Team 5: 17-industry 30%-cap sensitivity

This folder reruns the 17-industry test with a **30% maximum weight per industry**. It is a matched sensitivity comparison with `experiments/industry17_cap20/`, which remains unchanged. The 40% K-means cluster cap is a separate constraint and was feasible in all combined decisions under both settings.

## What changed

Only the per-industry cap changed from 20% to 30%. The daily data, 2015–2026 forecast file, models, selected Ridge/LASSO/PCA/K-means settings, DRO radius, dates, CVaR level, and cost grid were held fixed. The forecast CSVs are byte-identical across cap runs. The DRO radius was selected on validation data for the 20%-cap setup and **was not reselected** for this sensitivity test.

## Results

- [CAP_COMPARISON.md](CAP_COMPARISON.md): direct 20%-versus-30% comparison with paired 12-decision block-bootstrap intervals.
- [SEVENTEEN_INDUSTRY_REPORT.md](SEVENTEEN_INDUSTRY_REPORT.md): complete 30%-cap forecast, portfolio, and cost tables.
- [FINAL_INTERPRETATION.md](FINAL_INTERPRETATION.md), [final_tables.md](final_tables.md), and [bootstrap_intervals.json](bootstrap_intervals.json): within-30%-cap interpretation and uncertainty intervals.
- [LEAKAGE_AUDIT.log](LEAKAGE_AUDIT.log): copied pre-2015 selection audit plus this run's 141 monthly test refits.
- [CAP_SENSITIVITY_MANIFEST.json](CAP_SENSITIVITY_MANIFEST.json): unchanged settings and source hashes.

## Reproduce

Use `Team5_Portfolio_Project/.venv/bin/python` to run `02_test_evaluate.py`, `03_uncertainty_analysis.py`, then `04_compare_caps.py`. The copied `01_fit_and_select.py` supplies model functions with the 30% cap and deliberately refuses to reselect hyperparameters. Local `data/` files include the frozen sources and 10-industry reference summaries. `04_compare_caps.py` also reads the neighboring 20%-cap experiment for the matched comparison.

The cap choice followed inspection of the 20%-cap results, so the 30%-cap findings are exploratory. French industry portfolios are research constructs and costs are assumed.
