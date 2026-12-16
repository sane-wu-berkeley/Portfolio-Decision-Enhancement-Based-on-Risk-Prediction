# Team 5 portfolio project

## When Do Risk Forecasts Improve Portfolio Decisions?

[Final report](outputs/Team5_Final_Consolidated_Report.pdf) · [Prototype](prototype/README.md) · [Reproduction guide](FROZEN_SETTINGS_AND_RUN.md)

The primary 10-industry comparison fixes allocations at the forecast close and charges for actual trades at the next close. The [matched timing study](experiments/matched_timing/) compares this rule with the original execution-close simulation on the same 590 dates. All 2015–2026 comparisons are exploratory because the team inspected these years during development.

## Current final-analysis map (December 2026)

The sections below record the project's earlier **return-forecasting stage** and are historical background. The final report and prototype use **five-day RMS risk forecasts**, with Ridge as the main risk model and histogram gradient boosting as the tree comparison. The older five-day return target and random-forest results are not prototype inputs.

- Main 10-industry risk study: `experiments/clean_re_run/` (authoritative `frozen_params.json`, `test_forecasts.csv`, and saved decisions).
- 17-industry risk study: `experiments/industry17_cap20/`, with cap variants in their separate folders.
- Mixed assets: `experiments/cross_asset_10plus3/` and `experiments/cross_asset_17plus3/`; the Treasury returns are approximations.
- Final report source: `outputs/Team5_Final_Consolidated_Report.tex`; prototype: `prototype/app.py` with data routing in `prototype/prototype_data.py`.
- Reproduction commands and distinct frozen settings: `FROZEN_SETTINGS_AND_RUN.md`.
- Cia's saved-result subgroup checks: `experiments/cia_review_refinement/RESULTS.md`.

The prototype maps 10/17/10+3/17+3 to those risk-forecast folders and reads saved decisions. Its data consistency check is `prototype/check_prototype.py`. No result from the old `src/` return-forecasting scripts should be presented as a final risk forecast.

**Project:** When Should We Trust Return Forecasts? Robust Portfolio Allocation under Prediction Errors and Transaction Costs  
**Original team:** Sane Wu, Cia Chen, Yiyang Luo, Cynthia Cui, Chern Hui Er  
**Working arrangement:** Sane is handling the project solo for now; the proposal's team assignments remain proposals, not completed work.

## Start here

The first dependency is a verified, time-aligned data set. It is now prepared:

- `docs/242A_Team_5_Proposal.pdf` is the submitted proposal.
- `data/raw/` contains frozen Kenneth French archives from the same **202609 CRSP** vintage and extracted copies of their CSV files. See `data/raw/SOURCES.md` for their origins and hashes.
- `src/prepare_data.py` checks the archives and writes `data/processed/industry_returns_daily.csv`, `data/processed/modeling_panel.csv`, and `reports/data_audit.json`. It uses only Python's standard library.
- The audit found **6,539 trading dates** in 2000–2025, ten industries, no missing-value codes, no duplicate dates, and a complete daily risk-free-rate match. The modeling panel has **6,521 eligible decision dates** after removing labels that cross split or sample-end boundaries.

To regenerate the processed files:

```sh
python3 src/prepare_data.py
```

Returns and the risk-free rate in the processed files are **decimals**, converted from the source's percentages. `modeling_panel.csv` has one row per industry and decision date. Its splits are training 2000–2009, validation 2010–2014, and test 2015–2025. Features use only information available through the decision close.

## Timing correction to the proposal

The proposal says to use information through close **t**, execute at the **next close**, and hold for five days. A trade entered at close t+1 cannot earn the close-to-close return from t to t+1. The prepared target therefore compounds returns **t+2 through t+6**, with execution at close t+1 and exit at close t+6. The panel records all three dates. This correction must also be used in forecasting, residual construction, and the backtest.

Five-day labels overlap across adjacent decision dates. Rows crossing train/validation/test boundaries are purged. During rolling evaluation, fit on rows whose **exit date has passed**; never treat a still-open five-day outcome as known. For a first portfolio backtest, rebalance on nonoverlapping five-day entry dates, or explicitly model overlapping sleeves. Keep that choice common to all allocation rules.

## Forecasting progress and next task

1. **Done:** A rolling historical-mean forecast was validated for 2010–2014. See `reports/rolling_mean_validation_notes.md`, the prediction CSV in `data/processed/`, and the metrics JSON in `reports/`.
2. **Done:** Ridge regression uses the same dates and training windows, with feature scaling fitted only on completed training rows at each refit. See `reports/ridge_validation_notes.md`, `reports/ridge_validation_metrics.json`, and `data/processed/ridge_validation_predictions.csv`. The selected alpha is 1 by validation MAE; the gain over the rolling mean is small.
3. **Done:** Random forest and a small neural network were validated on the same dates. See `reports/nonlinear_validation_notes.md`, `reports/nonlinear_validation_metrics.json`, and their prediction CSVs in `data/processed/`. The forest did not beat the rolling mean on pooled MAE/RMSE; the selected, heavily regularized neural network was close to ridge. The nonlinear script needs the packages in `requirements.lock.txt` (a project `.venv` is already installed on this machine).
4. **Done:** Frozen choices in `config/frozen_models.json` produced 2015–2025 test forecasts. A matched nominal mean–CVaR decision comparison also assessed how forecast differences change weights and realized results. See `reports/test_forecasts_and_decision_bridge.md`, `reports/test_forecast_metrics.json`, and `reports/nominal_decision_bridge_metrics.json`. The diagnostic holds the residual bank common across predictors; it does not replace the full DRO comparison.
5. **Done:** Validation-only radius calibration and matched nominal/fixed/adaptive Wasserstein DRO test comparisons are in `reports/dro_study_notes.md`. The validation-selected radius is zero; positive predeclared radii are reported as exploratory sensitivity. Paired moving-block bootstrap intervals are in `reports/dro_paired_bootstrap_intervals.json`. The original test settings, forecast files, and nominal report were not changed.
6. **Done:** Validation-matched 15% concentration-cap and 0.01 turnover-budget controls, plus an ex-ante uncertainty-regime analysis, are documented in `reports/control_and_regime_study.md`. They suggest simpler diversification/trading controls can reproduce much of positive-radius DRO's effect; the high-uncertainty group has larger forecast and allocation disagreements, without a clear adaptive-DRO utility advantage. These are exploratory test analyses.
7. **Next:** Add the proposal's cost and CVaR-confidence sensitivity checks, compare model-specific residual scenarios, then build the dashboard and final presentation/report. The proposal's prototype milestone is December 4 and final report deadline is December 18, 2026, 11:59 p.m. Pacific.

## Research boundaries

The industry portfolios are research series, not directly executable funds. The assumed transaction costs and next-close execution cannot be validated from these archives. Historical backtest results should be described as a controlled comparison under stated assumptions, not evidence of live profitability. Predeclare the main validation settings before viewing test outcomes, and report negative results too.

## Exploratory model-complexity robustness study

`reports/complexity_robustness/results_and_interpretation.md` summarizes the Ridge penalty sweep, a chronologically early-stopped MLP, shallower forests, and a training-only feature screen. `reports/complexity_robustness/results_table.csv` contains validation and test MAE/RMSE, gaps, training error, and paired uncertainty intervals for every setting. The validation-frozen choices and feature ranking are saved alongside the reports. Reproduce with `src/complexity_robustness_study.py validation`, then `test`, then `src/summarize_complexity_robustness.py`, using the project `.venv`. The original four-model forecasts, frozen settings, and DRO results were not changed. New test comparisons are exploratory because the test period had already been inspected.

## Exploratory decision-layer value study

`reports/decision_value/study_notes.md` interprets the matched six-forecast × six-rule matrix across costs and CVaR levels. `reports/decision_value/full_matrix_validation_test.csv` gives all validation and test metrics and paired forecast-versus-rolling intervals; `utility_attribution.csv` separates forecast, rule, and interaction terms. The validation-selected ML shrinkage weight is zero. At 10 bp and CVaR 0.95, Ridge and MLP show a conditional utility advantage under a tight turnover budget, but it does not persist at CVaR 0.90. Keep these new test comparisons exploratory. Reproduce with `src/decision_value_study.py calibrate`, then `matrix`, followed by `src/analyze_decision_value.py` using `.venv`.
