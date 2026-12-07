# Multi-objective return--risk feasibility test

Objective: minimize empirical 95% CVaR minus gamma times the trailing-window predicted five-day return plus 10 bp proportional L1 turnover cost. All policies use a 15% per-industry cap, 500 completed scenarios, and the existing timing rule.

Validation selected gamma = **0.0** using mean realized five-day net return minus one-half realized CVaR. Test results are exploratory because the period was previously inspected.

| gamma | period | wealth | Sharpe | CVaR | drawdown | turnover | utility |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0.0 | validation | 1.767 | 1.870 | 2.95% | -6.0% | 0.057 | -1.084% |
| 5.0 | validation | 1.706 | 1.750 | 3.06% | -5.8% | 0.052 | -1.165% |
| 10.0 | validation | 1.710 | 1.743 | 3.07% | -5.8% | 0.058 | -1.167% |
| 25.0 | validation | 1.697 | 1.691 | 3.12% | -6.0% | 0.051 | -1.193% |
| 50.0 | validation | 1.676 | 1.623 | 3.21% | -6.3% | 0.050 | -1.248% |
| 100.0 | validation | 1.698 | 1.647 | 3.20% | -6.2% | 0.035 | -1.236% |
| 0.0 | test | 3.523 | 0.675 | 5.90% | -28.7% | 0.079 | -2.696% |
| 5.0 | test | 3.664 | 0.689 | 5.93% | -28.3% | 0.075 | -2.701% |
| 10.0 | test | 3.597 | 0.670 | 6.00% | -28.0% | 0.072 | -2.740% |
| 25.0 | test | 3.475 | 0.627 | 6.15% | -27.5% | 0.060 | -2.819% |
| 50.0 | test | 3.888 | 0.666 | 6.40% | -27.1% | 0.039 | -2.921% |
| 100.0 | test | 3.787 | 0.648 | 6.50% | -27.9% | 0.036 | -2.976% |

Paired interval format is mean net-return difference versus gamma=0, followed by the 95% moving-block interval.
Gamma 5.0 versus 0: 0.000079 [-0.000110, 0.000264]
Gamma 10.0 versus 0: 0.000055 [-0.000248, 0.000358]
Gamma 25.0 versus 0: 0.000022 [-0.000525, 0.000569]
Gamma 50.0 versus 0: 0.000251 [-0.000374, 0.000898]
Gamma 100.0 versus 0: 0.000211 [-0.000427, 0.000866]

Interpretation: gamma=0 reproduces the nominal risk-only objective. A positive gamma is feasible computationally, but it should be promoted only if its validation utility is better and its frozen test improvement is economically meaningful and uncertainty-robust. The return forecast is a trailing mean, not a validated ML return forecast; this experiment therefore tests a new decision objective, not a new return-prediction claim.
