# Revised risk-forecasting proposal: end-to-end feasibility run

**Status:** Completed December 3, 2026. The previously inspected 2015--2025 period is exploratory. No 2026 returns or VIX observations were evaluated.

## Inputs and timing

- The existing Kenneth French ten-industry and risk-free series were kept unchanged. The additional VIX file is a frozen extract through 2025-12-31 from [FRED VIXCLS](https://fred.stlouisfed.org/series/VIXCLS), retrieved December 3, 2026. SHA-256: `a6c6c519b20a758926d1a15ebe514a1c1801e2da1d953ee2a59609a0954371da`.
- VIX matched every industry trading date in the sample; zero values required forward filling.
- Features use information through decision close `t`. Execution is at `t+1` close. The target is each industry's root-mean-square daily return over earned days `t+2` through `t+6`.
- Ridge, histogram gradient boosting, and a one-hidden-layer MLP were refitted monthly on trailing five-calendar-year windows using only completed five-day labels. Hyperparameters were fixed for this pilot. The simple reference is trailing five-day realized volatility.

## Forecast results

MAE below is in **percentage points of daily realized volatility** (0.289 means 0.289 percentage points). Lower is better. QLIKE was also evaluated in the saved JSON files.

| Forecast | Validation 2010--2014 MAE | Exploratory 2015--2025 MAE |
|---|---:|---:|
| Trailing five-day volatility | 0.373 | 0.468 |
| HAR-style pooled Ridge + VIX | **0.289** | **0.373** |
| Gradient-boosted trees + VIX | 0.325 | 0.405 |
| Small MLP + VIX | 0.293 | 0.383 |

Ridge improved MAE over the trailing baseline by 22.5% on validation and 20.4% on the exploratory later period. A paired 20-trading-day block interval for its later-period MAE improvement was 0.074 to 0.114 percentage points; that interval is descriptive because this period had already been inspected. Neither nonlinear model beat Ridge on MAE. The MLP's later-period QLIKE was markedly worse than Ridge's, suggesting unstable variance calibration despite a competitive MAE.

## Matched portfolio check

The policies used the same dates, common rolling-mean return forecasts, 500 completed joint standardized residual scenarios, five-day holdings, and an assumed 10 bp cost per unit of absolute weight traded. The positive Wasserstein radius `0.0005` is illustrative, **not** validation-selected. Terminal wealth starts at 1.00. CVaR is the average loss of the worst 5% of five-day net returns; lower is better. Turnover is mean L1 turnover per rebalance. Drawdown is measured at five-day block closes.

| Policy | Validation wealth | Later-period wealth | Later-period CVaR | Later-period drawdown | Later-period turnover |
|---|---:|---:|---:|---:|---:|
| Equal weights | 1.716 | **3.518** | 6.37% | -31.6% | 0.014 |
| Nominal CVaR, trailing volatility | 1.590 | 1.924 | 6.06% | -32.6% | 1.269 |
| Nominal CVaR, Ridge risk | 1.651 | 2.605 | **5.66%** | -34.3% | 0.186 |
| Illustrative DRO, Ridge risk | 1.739 | 2.802 | 5.68% | -34.2% | 0.153 |
| Nominal CVaR, Ridge risk, 15% cap | **1.766** | 3.514 | 5.90% | **-28.7%** | 0.087 |

Better risk forecasts reduced nominal optimization's turnover and improved its observed tail loss, but the later-period paired block interval for the CVaR reduction of Ridge versus trailing-volatility scenarios was `[-0.00137, 0.00952]` in decimal loss units; it includes zero. The illustrative positive DRO radius had essentially the same later-period CVaR as nominal Ridge and did not match equal-weight wealth. The simple 15% cap was close to equal-weight wealth and had the shallowest reported block-close drawdown. These outcomes support keeping the cap as an explicit control rather than attributing diversification to DRO.

## Interpretation for the TA meeting

The revised prediction task is feasible: a regularized model consistently beats a simple, causal volatility baseline. It does **not** yet show that nonlinear ML beats Ridge, or that DRO adds value beyond direct diversification controls. A credible next analysis would calibrate the radius on validation data, apply the same concentration constraints to nominal and DRO rules, check forecast calibration around 2020, and run a fresh 2026 holdout without changing settings after inspection. Present these as preliminary findings, not a proven portfolio improvement.

## Reproduction

From the project root, using the existing `.venv`:

```text
.venv/bin/python experiments/risk_forecast_pilot/run_forecasts.py validation
.venv/bin/python experiments/risk_forecast_pilot/run_forecasts.py test
.venv/bin/python experiments/risk_forecast_pilot/run_decisions.py validation
.venv/bin/python experiments/risk_forecast_pilot/run_decisions.py test
```

Detailed outputs are the four metrics JSON files and the forecast/decision CSV files in this folder. The earlier return-forecasting project files and the revised proposal were not changed by this run.
