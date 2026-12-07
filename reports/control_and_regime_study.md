# Mechanism controls and prior-uncertainty regimes

## Purpose and status

This is an **exploratory mechanism analysis** following the primary validation-calibrated DRO result. The validation-selected radius remains **zero**. The positive fixed-radius DRO policy at predeclared grid index 3 (`epsilon = 0.0032551`) is used here only as a representative robustness-strength reference. The existing 2015–2025 forecast settings, test decision grid, risk coefficient 0.5, CVaR level 0.95, 500 common completed residual vectors, next-close execution, and 10-basis-point proportional cost assumption were not changed.

The question is whether a positive DRO radius's test behavior can be explained by simpler diversification or trading controls, and whether any differences are concentrated in periods identifiable from **past** forecast errors. The unrestricted-support Wasserstein penalty in this project is equivalent to an L2 weight regularizer, so concentration is an especially important mechanism to inspect. This analysis is not a new test-period policy selection.

## Validation-matched simple controls

`config/control_plan.json` specifies two nominal mean–CVaR alternatives: a maximum industry-weight cap, and a decision-time L1 turnover budget. Both retain the original cost coefficient and use the same scenarios as nominal and DRO. Their strengths were selected using **150 rolling-mean validation decisions from 2012–2014** to approximate the representative positive DRO policy's validation *mean concentration* and *mean turnover*, respectively. The cap grid initially matched concentration well; the first turnover grid was too loose, so smaller budgets were added and the matching was rerun **before test controls were evaluated**. The initial frozen selection is preserved in `reports/control_validation_initial_grid.json`.

| Validation quantity | Reference positive DRO | Matched simple control |
| --- | ---: | ---: |
| Mean concentration `sum(weights^2)` | 0.1371 | 0.1424 with a **15% industry cap** |
| Mean L1 turnover per rebalance | 0.0134 | 0.0119 with a **0.01 decision-time L1 budget** |

The selected strengths are frozen in `config/controls_frozen_from_validation.json`. The turnover budget constrains holdings known at the **decision close**; actual transaction cost is charged at the next execution close after the old portfolio's final daily drift. Realized turnover may therefore be slightly different from the decision-time budget. The cap and budget each match one statistic on rolling-mean validation data; they are not jointly matched and need not match the DRO policy for other predictors.

## Matched test comparison

`src/control_study.py` evaluated the frozen cap and budget for all four predictors on the same **552** nonoverlapping test decisions. `data/processed/control_test_decisions.csv` contains **6,624** policy decisions, including a nominal control for parity. Nominal wealth agrees with the earlier diagnostic to within **$0.000001 per initial dollar**. The positive DRO reference rows are from the existing `data/processed/dro_test_decisions.csv`; those results were not recalibrated.

The table reports realized mean net five-day return minus **0.5 times realized 95% five-day loss CVaR** (larger is preferable). The positive DRO column is exploratory because validation selected zero radius.

| Predictor | Nominal | Positive DRO, fixed 0.003255 | 15% cap | 0.01 turnover budget |
| --- | ---: | ---: | ---: | ---: |
| Rolling mean | **-0.026208** | -0.026604 | -0.026627 | -0.026424 |
| Ridge | -0.027322 | -0.028088 | -0.028057 | **-0.025808** |
| Random forest | -0.037949 | -0.032532 | -0.028930 | **-0.025713** |
| Neural network | -0.029892 | -0.027897 | -0.027531 | **-0.025835** |

For rolling mean, the cap and positive DRO utility are nearly identical, while nominal is slightly higher. For the weaker nonlinear predictors, the simple controls improve utility relative to nominal, and the turnover budget has the highest observed utility among these four policies. These rows **do not prove** the controls are universally preferable: the study uses one risk/cost setting, multiple comparisons, and a test period whose earlier aggregate results had already been inspected. The controls were matched to rolling-mean validation, so their test concentrations or turnovers can differ from positive DRO for ridge, forest, and neural network.

The mechanism is visible in rolling-mean test holdings: nominal mean concentration is **0.410** and mean turnover **0.035**; positive DRO changes them to **0.132** and **0.013**. The cap gives **0.140** and **0.021**; the turnover budget gives **0.257** and **0.013**. Thus, positive DRO's diversification and turnover effects can largely be reproduced by simpler restrictions under this reference setting. Complete wealth, utility, risk, and turnover results are in `reports/control_test_comparison.json` and the existing `reports/dro_test_comparison.json`.

Paired moving-block bootstrap intervals (2,000 replications, 12 five-day decisions per block) are in `reports/uncertainty_regime_analysis.json`. For rolling mean, the 15% cap minus positive DRO realized utility difference is **-0.000022**, with a descriptive 95% interval **[-0.000518, 0.000642]**. This is consistent with little distinction between them under this test setting. Several forest and neural-network control comparisons have intervals above zero, but the intervals are **not adjusted for the many comparisons** and are exploratory.

## Uncertainty known before each decision

`src/uncertainty_regimes.py` computed one signal for each of the 552 test decision dates. It divides the **mean L2 norm of the latest 20 completed rolling-mean forecast-error vectors** by the **median norm of the latest 252 completed vectors**. All vectors satisfy `exit_date <= decision_date`; no unfinished outcome enters the signal. The prewritten rule calls a date **high uncertainty** when this ratio exceeds 1. It labeled **329 high** and **223 low** dates. `data/processed/uncertainty_regime_by_date.csv` records the ratio and latest eligible residual date for inspection.

The controlled equal-start allocation difference from the rolling-mean policy is larger in the high group:

| Predictor | Mean allocation L1 distance: high | Low | High minus low, paired 95% interval |
| --- | ---: | ---: | ---: |
| Ridge | 0.571 | 0.381 | [0.092, 0.295] |
| Random forest | 1.249 | 0.927 | [0.170, 0.465] |
| Neural network | 0.610 | 0.435 | [0.067, 0.291] |

Forecast vectors also disagree more in the high group. For ridge, the mean L2 forecast distance from rolling mean is **0.0105 high** versus **0.0065 low**; the median allocation-response ratio per unit of forecast difference is similar across groups. The same pattern holds broadly for forest and neural network. Thus, the larger allocation gap mainly reflects **larger forecast disagreements**, not clear evidence that the optimizer becomes more sensitive per unit of disagreement.

The signal identifies historically riskier outcomes: rolling-mean nominal realized five-day loss CVaR is **0.0695 high** versus **0.0278 low**. Yet the representative positive fixed/adaptive DRO policies did **not** show a clear risk-adjusted advantage specifically in the high group. For rolling mean, positive fixed-radius utility is **-0.033812 high** versus nominal **-0.033353**, and **-0.012508 low** versus nominal **-0.012371**. Conditional mean-return differences and paired block intervals are in the JSON. These are descriptive strata, not causal effects of the signal or an out-of-sample validation of the adaptive rule.

## Verification and interpretation

All 6,624 new control-policy rows have valid nonnegative weights summing to one; net returns match gross returns and charged costs; and final wealth equals the product of saved net five-day returns. The nominal-control replay reproduces the earlier nominal wealth within **$0.000001**. All 552 regime labels use a residual decision date strictly earlier than the current decision. The primary test setting files were left untouched.

The stronger project conclusion is about **mechanism**: sophisticated forecasts can create large and costly allocation changes; adding robustness often acts through diversification and lower turnover; simple controls can produce comparable effects; and an ex-ante error signal flags periods with larger forecast disagreement but does not automatically make adaptive DRO superior. The primary validation-selected zero radius remains the headline DRO choice. Cost/CVaR-level sensitivity, model-specific residual scenarios, and a dashboard remain for the full proposal.
