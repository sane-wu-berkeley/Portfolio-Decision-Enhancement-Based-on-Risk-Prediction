# Fixed small backpropagation MLP: industry10

A 16-unit, one-hidden-layer ReLU MLP was trained on log RMS risk by backpropagation with Adam. L2 penalty 10, at most 120 epochs, and early stopping on 10% of **completed past training rows** were fixed from the prior five-day work. The random internal early-stopping split stays entirely inside each past training window; it is not a chronological model-selection test. Monthly scalers and weights were refitted using only completed labels. The 2015–2026 results are exploratory because those years had already been inspected.

## Historical five-year blocks

| Scored year | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval |
|---|---:|---:|---:|
| 2004 | 0.218% | 0.219% | +0.001 [-0.003, +0.005] pp |
| 2009 | 0.431% | 0.425% | -0.006 [-0.025, +0.010] pp |
| 2014 | 0.247% | 0.246% | -0.001 [-0.010, +0.007] pp |

## Five-day target by training-window length

| Training window | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval |
|---|---:|---:|---:|
| 3 years | 0.375% | 0.384% | +0.009 [+0.001, +0.019] pp |
| 5 years | 0.375% | 0.384% | +0.009 [+0.002, +0.022] pp |
| 10 years | 0.369% | 0.372% | +0.003 [-0.000, +0.009] pp |

## Horizon sensitivity: five-year monthly refits

| Horizon | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval | Ridge wealth | MLP wealth |
|---|---:|---:|---:|---:|---:|
| 1 | 0.594% | 0.599% | +0.005 [-0.003, +0.017] pp | 2.805 | 2.864 |
| 2 | 0.481% | 0.492% | +0.010 [-0.000, +0.030] pp | 3.409 | 3.364 |
| 5 | 0.375% | 0.384% | +0.009 [+0.002, +0.022] pp | 3.395 | 3.456 |
| 10 | 0.331% | 0.340% | +0.009 [+0.001, +0.022] pp | 3.321 | 3.335 |
| 15 | 0.327% | 0.320% | -0.006 [-0.023, +0.003] pp | 3.395 | 3.569 |
| 20 | 0.311% | 0.317% | +0.007 [-0.000, +0.019] pp | 3.968 | 3.917 |
| 30 (post-hoc) | 0.313% | 0.317% | +0.003 [-0.002, +0.009] pp | 4.272 | 4.289 |

For the five-day reference, the paired MLP-minus-Ridge MAE difference is +0.009 pp, with 95% interval [+0.002, +0.022]. The paired annualized log-growth difference for its capped nominal policy is +0.15 percentage points, interval [-0.41, +0.72]. Compare prediction and decision outcomes separately.

The decision layer holds the same dates, 15% cap on every asset, 10 bp assumed proportional cost, 95% CVaR, and 500 completed joint scenarios for Ridge and MLP. Horizon changes still alter trading cadence and target distribution, so raw MAE across horizons cannot establish the best horizon. Thirty days was added after earlier horizon results were viewed. The two Treasury returns in mixed universes are approximations; costs and execution are assumptions. No live-profitability claim is made.

Full paired growth and tail-risk intervals, turnover, drawdown, and daily wealth are saved beside this summary. Reproduce using `mlp_backprop.py validation --universe NAME`, then `mlp_backprop.py evaluation --universe NAME`, `decision_mlp.py --universe NAME`, and `summarize_mlp.py --universe NAME` from the parent robustness folder with the project `.venv/bin/python`.
