# 10-industry 10% cap: exact result

With ten nonnegative industry weights summing to one and each at most 10%, the only feasible portfolio is 10% in every industry. Thus **all eight forecast/decision policies coincide exactly with the equal-weight policy**. This is an exact constraint result, not evidence that their forecasts became equally accurate. The requested cluster constraint is excluded here, matching the previous 10-industry cap sensitivities. The DRO radius stays fixed at its original 15%-cap validation value. All later-period comparisons are exploratory.

## Combined 2015–2026 outcomes at 10 bp

| Cap | Equal / nominal Ridge / DRO Ridge wealth | CVaR | Mean turnover |
|---|---:|---:|---:|
| 10%, all policies | 3.761 | 6.182% | 0.014 |
| 15%, nominal_ridge | 3.685 | 5.714% | 0.083 |
| 15%, dro_ridge | 3.657 | 5.713% | 0.081 |
| 20%, nominal_ridge | 3.531 | 5.648% | 0.104 |
| 20%, dro_ridge | 3.493 | 5.637% | 0.105 |
| 30%, nominal_ridge | 2.810 | 5.566% | 0.142 |
| 30%, dro_ridge | 2.845 | 5.559% | 0.138 |
| none, nominal_ridge | 2.797 | 5.425% | 0.180 |
| none, dro_ridge | 2.723 | 5.430% | 0.173 |

## Calendar slices at 10 bp

Each slice restarts wealth at one; the 2026 check is short and ends in September.

| Period | 10% wealth, all policies | 10% CVaR | Decisions |
|---|---:|---:|---:|
| historical_2015_2025 | 3.518 | 6.365% | 552 |
| short_2026 | 1.063 | 1.828% | 37 |

## Cost sensitivity

All policies are equal-weight at every cost because the feasible set has one portfolio.

| Assumed cost | 10% terminal wealth | 10% CVaR |
|---|---:|---:|
| 0 bp | 3.792 | 6.181% |
| 5 bp | 3.777 | 6.181% |
| 10 bp | 3.761 | 6.182% |
| 25 bp | 3.713 | 6.184% |

## Paired 10%-minus-15% intervals at 10 bp

Positive wealth favors the 10% cap; negative CVaR indicates lower tail loss. Intervals are conditional on saved paths and do not undo earlier test inspection.

| Policy | Wealth difference [95% interval] | CVaR difference, pp [95% interval] |
|---|---:|---:|
| nominal_trailing | +0.892 [-0.011, +3.136] | +0.369 [+0.165, +0.582] |
| nominal_ridge | +0.076 [-0.821, +1.781] | +0.468 [+0.294, +0.692] |
| dro_ridge | +0.103 [-0.779, +1.844] | +0.469 [+0.296, +0.690] |

The saved `RESULTS.json` contains all eight policies, comparisons with 15%/20%/30%/no cap, the three calendar slices, and the 0/5/10/25 bp cost grid. The 2026 check ends in September. French industry portfolios are research constructs and costs are assumed.
