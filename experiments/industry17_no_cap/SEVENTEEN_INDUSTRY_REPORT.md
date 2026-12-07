# 17-industry experiment without portfolio weight caps

**Status:** matched no-cap sensitivity using the frozen 17-industry forecasts and settings from the 20%-cap experiment. Portfolio weights satisfy nonnegativity and sum to one; there are no per-industry or cluster upper bounds. The DRO radius remains the 20%-validated value. Results are exploratory.

## Data and isolation

The official Kenneth French 17-industry value-weighted daily returns, risk-free rate, and frozen VIX cover 2000-01-03 through 2026-09-30. The 2000-2014 model-selection audit was copied from the 20%-cap run; this experiment logs its own 141 monthly refits. Forecasts must match the capped run exactly.

## Frozen settings

Ridge alpha 10.0; LASSO alpha 0.03; PCA components 3; DRO radius 0.00025; CVaR confidence 95%; base cost 10 bp. No portfolio weight cap is imposed. No model or policy parameter was reselected.

## Forecast results

MAE is a percentage of daily five-day RMS volatility; QLIKE is unitless. These results are identical to the capped run.

| Model | Combined MAE | QLIKE | 2015-2025 MAE | 2026 MAE |
|---|---:|---:|---:|---:|
| trailing_5d | 0.524% | -7.132 | 0.522% | 0.567% |
| ridge | 0.402% | -7.665 | 0.402% | 0.412% |
| gradient_boosting | 0.441% | -7.533 | 0.442% | 0.428% |
| mlp | 0.412% | -7.588 | 0.413% | 0.408% |
| lasso | 0.413% | -7.630 | 0.412% | 0.425% |
| pca3 | 0.402% | -7.661 | 0.400% | 0.427% |

## Portfolio results at 10 bp

Terminal wealth starts at 1; CVaR is observed worst-5% five-day net loss; turnover is mean L1 weight change. The 2026 short check ends September 30.

| Policy | Combined wealth | CVaR | Turnover | 2015-2025 wealth | 2026 wealth |
|---|---:|---:|---:|---:|---:|
| equal | 3.844 | 6.698% | 0.015 | 3.637 | 1.040 |
| nominal_trailing | 1.385 | 5.823% | 1.363 | 1.400 | 1.041 |
| nominal_ridge | 2.952 | 5.264% | 0.156 | 2.821 | 1.040 |
| dro_ridge | 3.081 | 5.302% | 0.151 | 2.925 | 1.039 |
| nominal_gradient_boosting | 2.249 | 5.505% | 0.307 | 2.166 | 1.042 |
| nominal_mlp | 3.185 | 5.364% | 0.198 | 3.023 | 1.049 |
| nominal_lasso | 3.281 | 5.705% | 0.232 | 3.148 | 1.020 |
| nominal_pca | 3.020 | 5.188% | 0.167 | 2.828 | 1.059 |

## Cost sensitivity

Nominal and DRO policies are reoptimized under each assumed proportional cost.

| Cost | Equal wealth | Nominal Ridge wealth | DRO Ridge wealth | Nominal CVaR | DRO CVaR |
|---|---:|---:|---:|---:|---:|
| 0 bp | 3.879 | 3.180 | 3.422 | 5.289% | 5.331% |
| 5 bp | 3.861 | 3.014 | 3.217 | 5.296% | 5.328% |
| 10 bp | 3.844 | 2.952 | 3.081 | 5.264% | 5.302% |
| 25 bp | 3.791 | 2.825 | 2.910 | 5.300% | 5.307% |

## Comparison and limits

See `CAP_COMPARISON.md` for matched 20%/30%/no-cap results with paired intervals. The 17-industry results remain exploratory because this no-cap setting was requested after viewing the capped results. French industry portfolios are research constructs, not directly traded assets; transaction costs are assumed. The no-cap decision rule can concentrate heavily in one industry.

## Reproduction

Run `02_test_evaluate.py`, `03_uncertainty_analysis.py`, and `04_compare_caps.py` with the project virtual environment. The first script imports frozen model functions from `01_fit_and_select.py`, which deliberately refuses parameter reselection. Data, selection snapshots, hash manifests, and monthly date audit are local to this folder.
