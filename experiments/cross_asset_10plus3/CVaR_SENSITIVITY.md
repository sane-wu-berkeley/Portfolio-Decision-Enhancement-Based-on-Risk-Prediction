# CVaR confidence sensitivity at the 20% cap

The forecast paths, dates, 10 bp cost, 20% cap, and validation-selected DRO radius stay fixed. Only the optimizer's CVaR confidence changes. The 0.90 and 0.99 settings are exploratory; 0.95 is the main run. Observed CVaR in the table is measured at the same level as the corresponding optimizer, so compare within a row when assessing tail loss.

| CVaR confidence | Equal wealth | Nominal Ridge wealth | DRO Ridge wealth | Nominal observed CVaR | DRO observed CVaR |
|---:|---:|---:|---:|---:|---:|
| 0.90 | 3.247 | 1.977 | 2.044 | 1.967% | 1.946% |
| 0.95 | 3.247 | 2.011 | 2.091 | 2.755% | 2.719% |
| 0.99 | 3.247 | 2.077 | 2.125 | 5.482% | 5.745% |

The 0.99 tail estimate uses very few decisions and is especially noisy. The 1Y/10Y Treasury return series are approximations, so the sensitivity is not evidence of executable bond performance.
