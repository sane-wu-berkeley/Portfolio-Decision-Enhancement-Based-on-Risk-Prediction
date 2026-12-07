# Fixed small backpropagation MLP: industry17

A 16-unit, one-hidden-layer ReLU MLP was trained on log RMS risk by backpropagation with Adam. L2 penalty 10, at most 120 epochs, and early stopping on 10% of **completed past training rows** were fixed from the prior five-day work. The random internal early-stopping split stays entirely inside each past training window; it is not a chronological model-selection test. Monthly scalers and weights were refitted using only completed labels. The 2015–2026 results are exploratory because those years had already been inspected.

## Historical five-year blocks

| Scored year | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval |
|---|---:|---:|---:|
| 2004 | 0.249% | 0.249% | -0.000 [-0.003, +0.003] pp |
| 2009 | 0.494% | 0.496% | +0.002 [-0.014, +0.018] pp |
| 2014 | 0.266% | 0.268% | +0.001 [-0.007, +0.008] pp |

## Five-day target by training-window length

| Training window | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval |
|---|---:|---:|---:|
| 3 years | 0.410% | 0.416% | +0.006 [+0.000, +0.015] pp |
| 5 years | 0.402% | 0.412% | +0.010 [-0.001, +0.030] pp |
| 10 years | 0.404% | 0.399% | -0.005 [-0.016, +0.002] pp |

## Horizon sensitivity: five-year monthly refits

| Horizon | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval | Ridge wealth | MLP wealth |
|---|---:|---:|---:|---:|---:|
| 1 | 0.659% | 0.664% | +0.006 [-0.003, +0.022] pp | 2.887 | 2.725 |
| 2 | 0.530% | 0.538% | +0.008 [-0.002, +0.025] pp | 3.457 | 3.221 |
| 5 | 0.402% | 0.412% | +0.010 [-0.001, +0.030] pp | 3.275 | 3.317 |
| 10 | 0.347% | 0.358% | +0.011 [-0.000, +0.029] pp | 2.973 | 3.047 |
| 15 | 0.341% | 0.345% | +0.004 [-0.008, +0.018] pp | 3.849 | 4.013 |
| 20 | 0.321% | 0.325% | +0.005 [-0.001, +0.013] pp | 4.484 | 4.354 |
| 30 (post-hoc) | 0.319% | 0.319% | +0.000 [-0.006, +0.004] pp | 4.336 | 3.967 |

For the five-day reference, the paired MLP-minus-Ridge MAE difference is +0.010 pp, with 95% interval [-0.001, +0.030]. The paired annualized log-growth difference for its capped nominal policy is +0.11 percentage points, interval [-0.86, +1.18]. Compare prediction and decision outcomes separately.

The decision layer holds the same dates, 15% cap on every asset, 10 bp assumed proportional cost, 95% CVaR, and 500 completed joint scenarios for Ridge and MLP. Horizon changes still alter trading cadence and target distribution, so raw MAE across horizons cannot establish the best horizon. Thirty days was added after earlier horizon results were viewed. The two Treasury returns in mixed universes are approximations; costs and execution are assumptions. No live-profitability claim is made.

Full paired growth and tail-risk intervals, turnover, drawdown, and daily wealth are saved beside this summary. Reproduce using `mlp_backprop.py validation --universe NAME`, then `mlp_backprop.py evaluation --universe NAME`, `decision_mlp.py --universe NAME`, and `summarize_mlp.py --universe NAME` from the parent robustness folder with the project `.venv/bin/python`.
