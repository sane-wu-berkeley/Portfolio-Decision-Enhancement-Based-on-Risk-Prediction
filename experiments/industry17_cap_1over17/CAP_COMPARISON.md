# 17-industry cap of exactly 1/17

For long-only weights summing to one, the constraints $w_i\leq 1/17$ force every $w_i=1/17$ exactly. Therefore all ten saved policies have the same equal-weight path. This is a mathematical constraint identity, not a forecast-performance result. Saved forecasts, dates, costs, and the DRO radius remain unchanged. The comparison is exploratory.

## Combined 2015–2026 at 10 bp

All policies: terminal wealth **3.844**, observed five-day CVaR **6.698%**, mean L1 turnover **0.015** (590 decisions).

## Cluster-cap feasibility

With fixed weights of 1/17, each K-means cluster's weight equals its number of industries divided by 17. The separate requested 40% cap is infeasible whenever a cluster contains at least seven industries. It required relaxation on **590/590** combined-period decisions; the largest effective cap was **70.6%**. Group policies match equal weight only after this relaxation. Per-date cluster sizes and required caps are in `cluster_feasibility.csv` (627 distinct dates across all three saved calendar paths).

## Matched cap outcomes at 10 bp

| Cap | Nominal Ridge wealth | DRO Ridge wealth | Nominal Ridge CVaR | DRO Ridge CVaR |
|---|---:|---:|---:|---:|
| 1/17 | 3.844 | 3.844 | 6.698% | 6.698% |
| 10% | 3.444 | 3.392 | 5.998% | 6.004% |
| 15% | 3.528 | 3.542 | 5.714% | 5.707% |
| 20% | 3.428 | 3.346 | 5.527% | 5.549% |
| 30% | 3.238 | 3.179 | 5.284% | 5.333% |
| none | 2.952 | 3.081 | 5.264% | 5.302% |

## Paired 1/17-minus-10% intervals at 10 bp

Positive wealth favors 1/17; negative CVaR is lower tail loss. Intervals condition on the already inspected policy paths.

| Policy | Wealth difference [95% interval] | CVaR difference, pp [95% interval] |
|---|---:|---:|
| nominal_trailing | +1.195 [+0.131, +4.319] | +0.634 [+0.401, +0.855] |
| nominal_ridge | +0.400 [-0.382, +2.663] | +0.700 [+0.545, +0.879] |
| dro_ridge | +0.452 [-0.341, +2.770] | +0.694 [+0.537, +0.868] |

## Calendar slices

Each slice restarts wealth at one; the short 2026 check ends in September.

| Period | Decisions | Wealth, all policies | CVaR, all policies |
|---|---:|---:|---:|
| historical_2015_2025 | 552 | 3.637 | 6.889% |
| short_2026 | 37 | 1.040 | 2.685% |

## Cost sensitivity

| Assumed proportional cost | Wealth, all policies | CVaR, all policies |
|---|---:|---:|
| 0 bp | 3.879 | 6.696% |
| 5 bp | 3.861 | 6.697% |
| 10 bp | 3.844 | 6.698% |
| 25 bp | 3.791 | 6.700% |

`RESULTS.json` gives all eight common-policy comparisons and paired intervals versus 10%, 15%, 20%, 30%, and no cap. Kenneth French industries are research portfolios and costs are assumed. The 1/17 cap was tested after prior test results were inspected, so these are exploratory results.
