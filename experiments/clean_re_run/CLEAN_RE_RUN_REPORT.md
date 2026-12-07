# Clean rerun report

**Status:** isolated software and timing audit, not a newly unseen statistical test.

The selection script read only physically restricted 2000-2014 CSVs and froze parameters before the evaluation script opened the 2015-2026 file. Every monthly fit was restricted to a trailing five-calendar-year window, features no later than two trading days before the refit close, and labels with exits no later than that close. `LEAKAGE_AUDIT.log` records every monthly fit/evaluation date range.

This separation can check implementation leakage. It **cannot prove** that 2015-2025 was unpolluted by prior human model selection or data inspection: those outcomes were already examined before this rerun, and the fixed nonlinear settings came from the earlier pilot. The 2026 observations were also inspected by the previous project. All later-period claims remain exploratory.

## Frozen selections

Ridge alpha **10.0**, LASSO alpha **0.01**, PCA components **3**, K-means K **3**, and DRO radius **0.0001**. Ridge/PCA/radius used 2010-2014 validation; LASSO/K used 2000-2009 only. Validation radius utility was mean five-day net return minus one-half empirical CVaR. HGB/MLP architecture was held at the earlier pilot settings, rather than retuned.

## Forecast results

MAE is shown as a percentage of daily five-day RMS risk; lower is better. QLIKE is unitless; lower is better. Available 2026 data end September 30, so the 2026 column is a short check rather than a full year.

| Model | Combined 2015-2026 MAE | Combined QLIKE | 2015-2025 MAE | 2026 MAE |
|---|---:|---:|---:|---:|
| trailing_5d | 0.471% | -7.381 | 0.469% | 0.506% |
| ridge | 0.375% | -7.749 | 0.375% | 0.370% |
| gradient_boosting | 0.406% | -7.724 | 0.408% | 0.379% |
| mlp | 0.384% | -7.154 | 0.385% | 0.370% |
| lasso | 0.365% | -7.878 | 0.365% | 0.365% |
| pca3 | 0.372% | -7.857 | 0.372% | 0.376% |

## Portfolio results

Terminal wealth starts at 1. CVaR is observed worst-5% five-day net loss; turnover is mean L1 weight change. Costs are assumed 10 bp per unit traded. The primary continuous block does not reset wealth at 2026.

| Policy | Combined wealth | Combined CVaR | Combined turnover | 2015-2025 wealth | 2026 wealth |
|---|---:|---:|---:|---:|---:|
| equal | 3.761 | 6.182% | 0.014 | 3.518 | 1.063 |
| nominal_trailing | 2.869 | 5.813% | 0.414 | 2.793 | 1.037 |
| nominal_ridge | 3.685 | 5.714% | 0.083 | 3.502 | 1.047 |
| dro_ridge | 3.657 | 5.713% | 0.081 | 3.477 | 1.048 |
| nominal_gradient_boosting | 3.380 | 5.633% | 0.134 | 3.193 | 1.050 |
| nominal_mlp | 3.570 | 5.753% | 0.095 | 3.394 | 1.052 |
| nominal_lasso | 3.685 | 5.640% | 0.079 | 3.516 | 1.048 |
| nominal_pca | 3.809 | 5.656% | 0.083 | 3.603 | 1.048 |
| group_nominal | 3.922 | 6.153% | 0.118 | 3.799 | 1.024 |
| group_dro | 3.952 | 6.152% | 0.117 | 3.828 | 1.026 |

## Cost sensitivity

All rows reoptimize nominal and DRO policies at the stated cost; other parameters are frozen.

| Cost | Combined equal wealth | Combined nominal Ridge wealth | Combined DRO Ridge wealth | Combined nominal CVaR | Combined DRO CVaR |
|---|---:|---:|---:|---:|---:|
| 0 bp | 3.792 | 3.918 | 3.918 | 5.707% | 5.708% |
| 5 bp | 3.777 | 3.738 | 3.783 | 5.713% | 5.711% |
| 10 bp | 3.761 | 3.685 | 3.657 | 5.714% | 5.713% |
| 25 bp | 3.713 | 3.574 | 3.548 | 5.694% | 5.702% |

## Comparison with earlier outputs

The following forecast comparison uses only dates and industries present in both runs. Exact agreement measures matching predictions, not statistical independence.

| Forecast | Earlier common-row MAE | Rerun common-row MAE | Exact prediction agreement |
|---|---:|---:|---:|
| trailing_5d | 0.471% | 0.471% | 100.0% |
| ridge | 0.373% | 0.375% | 0.0% |
| gradient_boosting | 0.404% | 0.406% | 0.0% |
| mlp | 0.382% | 0.384% | 0.0% |

The earlier separate portfolio paths can be compared with the rerun's separate paths on the same decision dates. Terminal wealth below is for 2015-2025; both paths restart at 1.

| Policy | Earlier wealth | Rerun wealth | Earlier CVaR | Rerun CVaR |
|---|---:|---:|---:|---:|
| equal | 3.518 | 3.518 | 6.365% | 6.365% |
| nominal_trailing | 2.790 | 2.793 | 6.000% | 5.999% |
| nominal_ridge | 3.514 | 3.502 | 5.899% | 5.913% |
| dro_ridge | 3.499 | 3.477 | 5.903% | 5.912% |

The equal-weight forecast and backtest agree exactly, which checks the common data and execution convention. The fitted-model predictions differ. Validation chose Ridge alpha 10 and DRO radius 0.0001 here, versus alpha 100 and radius 0.00025 in the earlier run; refit cutoffs and rolling-window endpoints can also change estimates. The new continuous 2015-2026 wealth path is not comparable to two separately restarted paths. Numerical agreement cannot prove that an already inspected period was never used for human model choices.

The earlier separate backtests had 552 decisions in 2015-2025 and 37 in 2026; the clean separate slices have 552 and 37. The continuous block is a new evaluation definition and its wealth is not directly comparable to two wealth paths each restarted at 1.

## Interpretation and limits

The restricted-file boundary and per-refit assertions support a code-level no-future-information finding. Forecast gains and portfolio outcomes should be judged separately. A positive DRO radius is not automatically useful after the common 15% asset cap. The nominal 40% cluster cap was infeasible and relaxed in 410 of 590 combined decisions; the maximum effective cap was 70.0%. Thus group-policy results must not be described as enforcing a fixed 40% cap. Historical French industry portfolios are research constructs, not executable securities; transaction costs are assumed. The combined holdout still contains previously inspected outcomes, so it must not be called a fresh out-of-sample confirmation.

## Reproduction

Run `01_fit_and_select.py` first, then `02_test_evaluate.py` in this directory with the existing project `.venv`. The selection stage reads only `data/train_validation_returns.csv` and `data/train_validation_vix.csv`; their maximum dates and hashes are in `data/RESTRICTED_INPUT_MANIFEST.json`. The evaluation stage verifies `frozen_params.json` before loading the full file. Forecasts, decisions, selections, prior-output comparisons, and the complete date audit are saved beside these scripts.
