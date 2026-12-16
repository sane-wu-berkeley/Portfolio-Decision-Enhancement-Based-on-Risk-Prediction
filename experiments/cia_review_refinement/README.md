# Cia review follow-up

This folder implements four review suggestions using **saved results only**. It does not change the frozen models, their forecasts, portfolio decisions, or the prototype.

1. `industry_forecast_mae.csv` checks whether the pooled Ridge gain holds within each of the 10 and 17 French industry categories.
2. `vix_state_forecast_mae.csv` and `vix_state_decision_outcomes.csv` compare low- and high-VIX dates. The split is the median of 2010–2014 VIX closes (16.915), and the decision table uses the saved 10-industry, 15%-cap, 10-bp paths. Conditional CVaR is descriptive and has a smaller tail sample.
3. The root `README.md` now distinguishes the historical return-forecasting work from the final RMS-risk study and points to the prototype's saved-data inputs.
4. `matched_mixed_universe_mae.csv` compares the same equity assets and dates across equity-only and mixed runs, with the three added assets shown separately.

`RESULTS.md` contains the tables and interpretation. Every 2015–2026 comparison is **exploratory**, because the period was inspected earlier. VIX states are associations, not interventions. Separately fitted models in the mixed and equity-only studies prevent a causal attribution of equity MAE changes to the added assets.

Reproduce from the project root with:

```sh
.venv/bin/python experiments/cia_review_refinement/analyze.py
```

The script reads existing CSVs only and overwrites files in this folder only. It uses the Python standard library.
