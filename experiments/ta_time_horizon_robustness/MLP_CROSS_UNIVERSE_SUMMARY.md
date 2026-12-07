# Small neural network with backpropagation: four-universe check

## Was a neural network already used?

Yes. The earlier five-day project used a 16-unit multilayer perceptron (MLP) in all four universes. The MLP learns its weights by **backpropagation**; Adam applies the resulting gradients. This new check reruns that fixed small architecture on the matched time-window and horizon scenarios in the separate TA robustness study. It does not modify the original main results.

For input vector \(x\), the network computes \(h=\mathrm{ReLU}(W_1x+b_1)\), \(\widehat z=W_2h+b_2\), and \(\widehat v=\exp(\widehat z)\), where \(z=\log v\) is the training target. Backpropagation differentiates the squared error in \(\widehat z\) through the output and ReLU layers to update \(W_1,W_2,b_1,b_2\). The fixed configuration is one 16-unit hidden layer, L2 penalty 10, at most 120 Adam epochs, and early stopping with 10% of the **completed past training rows**. The internal early-stopping split is random within a past window rather than a chronological validation experiment; it never includes a later scored outcome. No setting was selected using 2015–2026 data.

## Five-day reference, same dates and decisions

MAE is pooled daily RMS risk in percent. The interval is the paired, 20-trading-day block interval for MLP minus Ridge MAE; positive values favor Ridge. Wealth uses the same 15% per-asset cap, 10 bp assumed cost, 95% CVaR, and 500 completed scenarios for both forecasts, over 2015-01-02–2026-09-15.

| Universe | Ridge MAE | MLP MAE | Paired MLP−Ridge MAE interval | Ridge wealth | MLP wealth |
|---|---:|---:|---:|---:|---:|
| 10 industries | 0.375% | 0.384% | +0.002 to +0.022 pp | 3.395 | 3.456 |
| 17 industries | 0.402% | 0.412% | −0.001 to +0.030 pp | 3.275 | 3.317 |
| 10+3 assets | 0.317% | 0.324% | approximately 0 to +0.019 pp | 2.369 | 2.386 |
| 17+3 assets | 0.363% | 0.373% | +0.001 to +0.025 pp | 2.422 | 2.445 |

At five days, MLP has a higher observed MAE in **all four** universes. Its slightly higher wealth in the same four comparisons is **not** a stable decision gain: each paired annualized log-growth interval versus Ridge includes zero. MLP also remains below each universe's equal-weight wealth at five days. The historical 3+1+1 blocks and 3/5/10-year training-window comparisons are in the universe reports; they show no consistent MLP advantage.

Within the mixed universes, the equity-only portion drives the MLP shortfall: five-day equity MAE is 0.369% Ridge versus 0.379% MLP in 10+3 and 0.402% versus 0.413% in 17+3. For the three added assets alone, MLP is slightly lower (0.144% versus 0.143% in 10+3) or nearly tied (both about 0.144% in 17+3). These are descriptive subgroup scores, not established subgroup gains.

## Across holding horizons

The full comparison covers 1, 2, 5, 10, 15, 20, and 30 earned trading days, each with a matching risk target, monthly refits, completed-label audit, and nominal portfolio backtest. The network does **not** have a robust, repeatable MAE advantage over Ridge across horizons and universes. A few individual point estimates favor MLP (for example, 15 days in 10 industries), but their paired intervals include zero. Raw MAE across horizons is not a valid ranking of the horizons because longer-window risk targets are smoother and trading frequency changes. The 30-day check is post hoc.

All new 2015–2026 comparisons are exploratory because that period had been inspected earlier in the project. The MLP configuration is one small network, so these results do not rule out every neural architecture. They do show that simply invoking backpropagation does not, by itself, improve the present five-day forecasts or produce a reliable portfolio gain. Ridge remains the better-supported reference for the main analysis; the MLP belongs in the robustness appendix.

The audit logged **1,842 actual monthly network fits per universe**, with zero cases where a training feature date reached the refit date or a training label exited after it. The original Ridge/equal/trailing portfolio paths were reproduced exactly by the matched decision code. The mixed-universe Treasury return series are approximations; costs and next-close execution are assumptions. No live-profitability claim is made.

## Detailed results and reproducibility

- [10 industries](mlp_backprop/RESULTS.md)
- [17 industries](industry17/mlp_backprop/RESULTS.md)
- [10+3 assets](industry10_plus3/mlp_backprop/RESULTS.md)
- [17+3 assets](industry17_plus3/mlp_backprop/RESULTS.md)
- Scripts: `mlp_backprop.py` (forecast and audit), `decision_mlp.py` (matched decisions), `summarize_mlp.py` (paired intervals and reports). Run each with `--universe` and the project `.venv/bin/python`.

Implementation reference: [scikit-learn MLPRegressor documentation](https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPRegressor.html), [supervised neural-network guide](https://scikit-learn.org/stable/modules/neural_networks_supervised.html).
