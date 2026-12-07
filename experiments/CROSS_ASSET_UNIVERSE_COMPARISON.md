# Exploratory cross-asset universe comparison

Both experiments add the same approximate 1-year and 10-year Treasury returns and gold spot price returns to different Kenneth French industry partitions. They use the same 6,725 aligned source dates, temporal protocol, cost grid, CVaR level, scenario count, model families, and per-asset cap choices. Each universe selected its own forecast settings and 20%-cap DRO radius on pre-2015 training/validation data. Because the equity partitions and fitted models differ, the rows below are descriptive and do not isolate a causal effect of adding industries.

## Forecasts

| Universe | Trailing-5d test MAE | Ridge test MAE | Best test MAE | Validation-selected DRO radius |
|---|---:|---:|---:|---:|
| 10 industries + 3 | 0.404% | 0.318% | lasso: 0.311% | 0.001 |
| 17 industries + 3 | 0.473% | 0.364% | pca3: 0.362% | 0.0 |

The lowest test MAE in this table is descriptive only; it was not used to reselect a forecast model.

## Combined 2015–September 2026 at 10 bp

Wealth starts at one; CVaR is observed worst-5% five-day net loss.

| Universe | Cap | Equal wealth | Nominal Ridge wealth | DRO Ridge wealth | Nominal CVaR | DRO CVaR |
|---|---|---:|---:|---:|---:|---:|
| 10 industries + 3 | cap10 | 3.247 | 2.853 | 2.890 | 4.110% | 4.106% |
| 10 industries + 3 | cap15 | 3.247 | 2.362 | 2.417 | 3.286% | 3.276% |
| 10 industries + 3 | cap20 | 3.247 | 2.011 | 2.091 | 2.755% | 2.719% |
| 10 industries + 3 | cap30 | 3.247 | 1.718 | 1.760 | 1.937% | 1.946% |
| 10 industries + 3 | no_cap | 3.247 | 1.192 | 1.231 | 0.743% | 1.111% |
| 17 industries + 3 | cap10 | 3.506 | 2.813 | 2.813 | 4.107% | 4.107% |
| 17 industries + 3 | cap15 | 3.506 | 2.337 | 2.337 | 3.165% | 3.165% |
| 17 industries + 3 | cap20 | 3.506 | 2.067 | 2.067 | 2.618% | 2.618% |
| 17 industries + 3 | cap30 | 3.506 | 1.838 | 1.838 | 1.862% | 1.862% |
| 17 industries + 3 | no_cap | 3.506 | 1.200 | 1.200 | 0.743% | 0.743% |

## Equity-only references at the same nominal cap

These are earlier saved equity-only runs. Assets, fitted models, scenarios, and in some cases selected DRO radii differ, so the table is descriptive. Equal-weight portfolios also differ because they average a different number of assets.

| Equity partition | Cap | Equity-only nominal Ridge wealth | Mixed nominal Ridge wealth | Equity-only nominal CVaR | Mixed nominal CVaR |
|---|---|---:|---:|---:|---:|
| 10 industries | cap10 | 3.761 | 2.853 | 6.182% | 4.110% |
| 10 industries | cap15 | 3.685 | 2.362 | 5.714% | 3.286% |
| 10 industries | cap20 | 3.531 | 2.011 | 5.648% | 2.755% |
| 10 industries | cap30 | 2.810 | 1.718 | 5.566% | 1.937% |
| 10 industries | no_cap | 2.797 | 1.192 | 5.425% | 0.743% |
| 17 industries | cap10 | 3.444 | 2.813 | 5.998% | 4.107% |
| 17 industries | cap15 | 3.528 | 2.337 | 5.714% | 3.165% |
| 17 industries | cap20 | 3.428 | 2.067 | 5.527% | 2.618% |
| 17 industries | cap30 | 3.238 | 1.838 | 5.284% | 1.862% |
| 17 industries | no_cap | 2.952 | 1.200 | 5.264% | 0.743% |

Read the [13-asset details](cross_asset_10plus3/CAP_COMPARISON.md), [20-asset details](cross_asset_17plus3/CAP_COMPARISON.md), and [source audit](cross_asset_feasibility/cross_asset_audit.json). The Treasury returns are yield approximations, the gold price source changes around 2015, costs are assumed, and later-period results remain exploratory. No existing equity-only experiment was modified.
