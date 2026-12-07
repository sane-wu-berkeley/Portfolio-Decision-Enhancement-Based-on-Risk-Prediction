# Team 5: 17-industry, 20%-cap experiment

This is a separate replication of the risk-forecast and portfolio-decision study. It does not replace or modify `experiments/clean_re_run/`. The asset universe is Kenneth French's 17 value-weighted industry portfolios. Every industry weight is capped at 20%; the separately tested K-means cluster cap is 40% and was feasible at all 590 combined test decisions.

## Main results

- [SEVENTEEN_INDUSTRY_REPORT.md](SEVENTEEN_INDUSTRY_REPORT.md): data, frozen choices, forecasting, portfolios, cost sensitivity, and descriptive 10/17 comparison.
- [FINAL_INTERPRETATION.md](FINAL_INTERPRETATION.md): concise conclusions and limits.
- [final_tables.md](final_tables.md) and [bootstrap_intervals.json](bootstrap_intervals.json): paired 12-decision moving-block intervals.
- [LEAKAGE_AUDIT.log](LEAKAGE_AUDIT.log): every monthly training and evaluation date range.

## Reproduce

Run these scripts in order with `Team5_Portfolio_Project/.venv/bin/python` from the project workspace:

1. `00_prepare_data.py` reads the official 202609 Kenneth French archives and the frozen VIX file in `data/`, creates decimal-return CSVs, and records hashes in `data/DATA_PROVENANCE.json`.
2. `01_fit_and_select.py` reads only the physical 2000–2014 snapshots. It selects Ridge, LASSO, PCA, K-means, and DRO settings and writes `frozen_params.json` plus its hash.
3. `02_test_evaluate.py` verifies the frozen files, then runs monthly 2015–2026 refits and writes all forecast, decision, and cost tables. The 10-industry comparison uses local reference summary snapshots in `data/`.
4. `03_uncertainty_analysis.py` computes paired bootstrap intervals. It re-evaluates only fixed cost settings needed for the pathwise intervals and verifies their wealth totals against the saved cost table.

The 2015–2026 analysis is exploratory in the broader project: the 17-industry universe was chosen after reviewing the 10-industry study. The 2026 data end September 30. The industry portfolios are research constructs and the transaction costs are assumptions.
