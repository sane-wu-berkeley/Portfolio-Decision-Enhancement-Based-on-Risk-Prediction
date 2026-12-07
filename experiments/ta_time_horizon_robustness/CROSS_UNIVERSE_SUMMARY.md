# TA robustness checks across four asset universes

The original 10-industry check has now been repeated for 17 industries, 10 industries plus three assets, and 17 industries plus three assets. Each new universe has its own pre-2015 parameter selection, monthly rolling refits, historical blocks, 3/5/10-year lookback check, and 1/2/5/10/15/20/30-day target-and-holding experiment. The original main results were not overwritten. All newly reported historical and 2015–2026 comparisons are exploratory; the latter period had already been inspected. The 30-day check was added after the initial four horizon results were viewed and is additionally post hoc.

## Training-window check

Pooled Ridge MAE for the five-day target on identical 2015–2026 dates, in percentage points. The Ridge penalty for each window was selected on pre-2015 validation; full reports also hold the penalty fixed to isolate window length.

| Universe | 3-year fit | 5-year fit | 10-year fit | Paired 10-year minus 5-year MAE interval |
|---|---:|---:|---:|---:|
| 10 industries | 0.375% | 0.375% | 0.369% | −0.015 to +0.001 pp |
| 17 industries | 0.410% | 0.402% | 0.404% | −0.003 to +0.008 pp |
| 10 + 3 | 0.318% | 0.317% | 0.311% | −0.020 to +0.002 pp |
| 17 + 3 | 0.370% | 0.363% | 0.359% | −0.011 to +0.001 pp |

All three 3+1+1 historical blocks in each universe gave a lower scored-year Ridge MAE than the matched trailing-risk baseline. Selected Ridge penalties differed across blocks. Across the common-date checks, there is no stable evidence that shortening the monthly training window to three years improves prediction. The lower pooled MAE in mixed universes partly reflects adding low-risk assets, so do **not** read this table as a ranking of asset universes.

## Separate horizon-and-holding experiment

The tables below are descriptive policy outcomes for the same 2015-01-02–2026-09-15 calendar interval. Each universe uses its own equal-weight benchmark; capped nominal Ridge uses a 15% cap on **every** asset, 10 bp assumed cost per unit L1 turnover, 95% CVaR, and 500 completed joint scenarios. Return targets, baselines, scenario banks, and non-overlapping holding schedules change with the horizon. The full reports show every horizon and also the trailing-risk policy.

| Universe | Five-day equal wealth | Five-day Ridge wealth | Twenty-day equal wealth | Twenty-day Ridge wealth | Thirty-day Ridge wealth* |
|---|---:|---:|---:|---:|---:|
| 10 industries | 3.753 | 3.395 | 3.778 | 3.968 | 4.272 |
| 17 industries | 3.792 | 3.275 | 3.800 | 4.484 | 4.336 |
| 10 + 3 | 3.260 | 2.369 | 3.264 | 2.796 | 2.789 |
| 17 + 3 | 3.480 | 2.422 | 3.476 | 2.694 | 2.555 |

\*Thirty-day check added after the first four horizon results were viewed.

The higher twenty-day Ridge wealth in both equity-only universes does **not** establish that twenty days is optimal: the paired annualized log-growth intervals against their own equal-weight benchmarks include zero, and 20-day trading is less frequent than five-day trading. In both mixed universes, equal weights retain higher wealth at five, twenty, and thirty days, while optimized portfolios often show lower tail losses. Comparisons across universes are not controlled causal tests of adding assets: equal-weight allocations, return distributions, and the approximated Treasury series all change.

The five-day choice remains justified as a weekly operating cadence whose risk target exactly covers the five returns earned after next-close execution. This expanded experiment shows it is **not** empirically established as the unique best horizon. Short-horizon QLIKE is unstable when rounded daily returns produce zero or near-zero trailing-risk forecasts; the reports use MAE as the primary forecast comparison and give QLIKE floor diagnostics.

## Audit and files

Each universe logged 1,867 monthly fits with **zero** recorded violations of the rule that training feature dates precede the refit and training labels exit no later than the refit. Scripts compiled successfully. The mixed universes use the previously saved duration-based 1Y/10Y Treasury return approximations and price-based gold returns; those series are research inputs, not directly investable total-return instruments. All transaction costs and next-close execution remain assumptions. There is no live-profitability claim.

- [10-industry details](RESULTS.md)
- [17-industry details](industry17/RESULTS.md)
- [10+3 details](industry10_plus3/RESULTS.md)
- [17+3 details](industry17_plus3/RESULTS.md)
- [Data-source construction](../cross_asset_feasibility/DATA_SOURCES.md)

Reproduce any new universe by running `run_robustness.py select --universe NAME`, `run_robustness.py evaluate --universe NAME`, `decision_horizons.py --universe NAME`, and `summarize.py --universe NAME` from the project root with `.venv/bin/python` and `NAME` equal to `industry17`, `industry10_plus3`, or `industry17_plus3`. Each stage writes only within that universe's new robustness folder.
