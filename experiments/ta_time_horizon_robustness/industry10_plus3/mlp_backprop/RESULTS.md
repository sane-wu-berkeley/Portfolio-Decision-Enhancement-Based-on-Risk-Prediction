# Fixed small backpropagation MLP: industry10_plus3

A 16-unit, one-hidden-layer ReLU MLP was trained on log RMS risk by backpropagation with Adam. L2 penalty 10, at most 120 epochs, and early stopping on 10% of **completed past training rows** were fixed from the prior five-day work. The random internal early-stopping split stays entirely inside each past training window; it is not a chronological model-selection test. Monthly scalers and weights were refitted using only completed labels. The 2015–2026 results are exploratory because those years had already been inspected.

## Historical five-year blocks

| Scored year | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval |
|---|---:|---:|---:|
| 2004 | 0.197% | 0.198% | +0.000 [-0.002, +0.003] pp |
| 2009 | 0.361% | 0.365% | +0.004 [-0.002, +0.011] pp |
| 2014 | 0.213% | 0.216% | +0.004 [-0.002, +0.009] pp |

## Five-day target by training-window length

| Training window | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval |
|---|---:|---:|---:|
| 3 years | 0.318% | 0.329% | +0.012 [+0.002, +0.028] pp |
| 5 years | 0.317% | 0.324% | +0.007 [-0.000, +0.019] pp |
| 10 years | 0.311% | 0.316% | +0.005 [-0.001, +0.016] pp |

## Horizon sensitivity: five-year monthly refits

| Horizon | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval | Ridge wealth | MLP wealth |
|---|---:|---:|---:|---:|---:|
| 1 | 0.511% | 0.519% | +0.008 [-0.002, +0.025] pp | 2.076 | 2.124 |
| 2 | 0.413% | 0.419% | +0.006 [-0.000, +0.017] pp | 2.326 | 2.255 |
| 5 | 0.317% | 0.324% | +0.007 [-0.000, +0.019] pp | 2.369 | 2.386 |
| 10 | 0.280% | 0.287% | +0.007 [+0.001, +0.017] pp | 2.234 | 2.186 |
| 15 | 0.273% | 0.275% | +0.003 [-0.004, +0.011] pp | 2.429 | 2.463 |
| 20 | 0.261% | 0.266% | +0.005 [+0.001, +0.012] pp | 2.796 | 2.753 |
| 30 (post-hoc) | 0.261% | 0.271% | +0.010 [+0.001, +0.022] pp | 2.789 | 2.822 |

For the five-day reference, the paired MLP-minus-Ridge MAE difference is +0.007 pp, with 95% interval [-0.000, +0.019]. The paired annualized log-growth difference for its capped nominal policy is +0.06 percentage points, interval [-0.41, +0.44]. Compare prediction and decision outcomes separately.

The decision layer holds the same dates, 15% cap on every asset, 10 bp assumed proportional cost, 95% CVaR, and 500 completed joint scenarios for Ridge and MLP. Horizon changes still alter trading cadence and target distribution, so raw MAE across horizons cannot establish the best horizon. Thirty days was added after earlier horizon results were viewed. The two Treasury returns in mixed universes are approximations; costs and execution are assumptions. No live-profitability claim is made.

Full paired growth and tail-risk intervals, turnover, drawdown, and daily wealth are saved beside this summary. Reproduce using `mlp_backprop.py validation --universe NAME`, then `mlp_backprop.py evaluation --universe NAME`, `decision_mlp.py --universe NAME`, and `summarize_mlp.py --universe NAME` from the parent robustness folder with the project `.venv/bin/python`.
