# Fixed small backpropagation MLP: industry17_plus3

A 16-unit, one-hidden-layer ReLU MLP was trained on log RMS risk by backpropagation with Adam. L2 penalty 10, at most 120 epochs, and early stopping on 10% of **completed past training rows** were fixed from the prior five-day work. The random internal early-stopping split stays entirely inside each past training window; it is not a chronological model-selection test. Monthly scalers and weights were refitted using only completed labels. The 2015–2026 results are exploratory because those years had already been inspected.

## Historical five-year blocks

| Scored year | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval |
|---|---:|---:|---:|
| 2004 | 0.230% | 0.230% | -0.000 [-0.003, +0.002] pp |
| 2009 | 0.443% | 0.435% | -0.009 [-0.021, +0.002] pp |
| 2014 | 0.242% | 0.243% | +0.001 [-0.005, +0.007] pp |

## Five-day target by training-window length

| Training window | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval |
|---|---:|---:|---:|
| 3 years | 0.370% | 0.375% | +0.005 [+0.000, +0.012] pp |
| 5 years | 0.363% | 0.373% | +0.009 [+0.001, +0.025] pp |
| 10 years | 0.359% | 0.364% | +0.004 [+0.001, +0.008] pp |

## Horizon sensitivity: five-year monthly refits

| Horizon | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval | Ridge wealth | MLP wealth |
|---|---:|---:|---:|---:|---:|
| 1 | 0.596% | 0.601% | +0.005 [-0.003, +0.018] pp | 2.140 | 2.098 |
| 2 | 0.480% | 0.487% | +0.007 [-0.000, +0.021] pp | 2.411 | 2.415 |
| 5 | 0.363% | 0.373% | +0.009 [+0.001, +0.025] pp | 2.422 | 2.445 |
| 10 | 0.314% | 0.314% | -0.000 [-0.003, +0.002] pp | 2.257 | 2.238 |
| 15 | 0.304% | 0.309% | +0.005 [-0.001, +0.014] pp | 2.643 | 2.562 |
| 20 | 0.288% | 0.297% | +0.009 [+0.000, +0.025] pp | 2.694 | 2.746 |
| 30 (post-hoc) | 0.290% | 0.300% | +0.011 [+0.001, +0.026] pp | 2.555 | 2.486 |

For the five-day reference, the paired MLP-minus-Ridge MAE difference is +0.009 pp, with 95% interval [+0.001, +0.025]. The paired annualized log-growth difference for its capped nominal policy is +0.08 percentage points, interval [-0.64, +0.87]. Compare prediction and decision outcomes separately.

The decision layer holds the same dates, 15% cap on every asset, 10 bp assumed proportional cost, 95% CVaR, and 500 completed joint scenarios for Ridge and MLP. Horizon changes still alter trading cadence and target distribution, so raw MAE across horizons cannot establish the best horizon. Thirty days was added after earlier horizon results were viewed. The two Treasury returns in mixed universes are approximations; costs and execution are assumptions. No live-profitability claim is made.

Full paired growth and tail-risk intervals, turnover, drawdown, and daily wealth are saved beside this summary. Reproduce using `mlp_backprop.py validation --universe NAME`, then `mlp_backprop.py evaluation --universe NAME`, `decision_mlp.py --universe NAME`, and `summarize_mlp.py --universe NAME` from the parent robustness folder with the project `.venv/bin/python`.
