# Team 5 interactive prototype

A local, interactive dashboard for the risk-forecast → CVaR portfolio study. It lets a user pick a
setting and see the recommended weights, the forecasts behind them, and how that saved policy
performed historically against equal weights.

**The app only reads saved results.** It loads the per-date forecasts and per-date backtest
decisions under `experiments/`, plus independently reproduced cost-specific paths under
`prototype/cost_paths/`. It never refits a
forecast model and never re-solves a portfolio, so it starts in a few seconds and always shows
the same numbers as the report.

## Decision and execution timing

For 10 industries, the 15% cap, 10 bp and the continuous period, the dashboard defaults to **Decision close**. These targets use the drifted portfolio available at the forecast close. The actual fee uses the trade against the drifted position at the next close. Select **Execution close** to reproduce the original simulation, which assumes the optimizer can observe holdings at the execution close and trade immediately at that price. Other settings use that earlier convention. Both paths assume exact target-weight fills.

## Run it

From the project root:

```sh
python -m pip install -r prototype/requirements.txt   # streamlit, plotly, pandas, numpy
streamlit run prototype/app.py
```

Streamlit opens `http://localhost:8501`. To check that the prototype reproduces the saved results:

```sh
python prototype/check_prototype.py
```

The check compares compounded wealth with saved summaries for 20 universe and cap combinations. It also checks the continuous cost paths and verifies that predicted 95% CVaR averages the largest 25 losses in 500 scenarios. With CVXPY installed, it re-solves selected first-date portfolios and requires maximum absolute weight differences below 0.001.

## Inputs

| Input | Choices | Notes |
|---|---|---|
| Asset universe | 10 industries, 17 industries, 10 + 3, 17 + 3 | The "+3" universes add a 1Y Treasury, a 10Y Treasury and gold. Treasury/gold is a universe choice, never a toggle applied to an equity-only result. Treasuries are yield-duration approximations. |
| Decision rule | Equal weight, nominal CVaR, Wasserstein DRO | |
| Risk forecast model | Trailing 5-day RMS (baseline), pooled log-risk Ridge (main), LASSO, PCA-Ridge, gradient boosting, MLP | The last four are exploratory. DRO was only run with Ridge. |
| DRO radius | 0 or the validation-selected radius | 10: 1e-4; 17: 2.5e-4; 10+3: 1e-3; 17+3: 0 (so DRO = nominal there). Radius 0 is nominal CVaR. |
| Per-asset cap | 10%, 15%, 20%, 30%, no cap | With 10 assets a 10% cap forces equal weights. |
| Transaction cost | 0, 5, 10, 25 bp per unit of L1 turnover | 10 bp is the base run. |
| Backtest window | Continuous 2015–Sep 2026, 2015–2025, short 2026 | |
| Decision date | any saved five-day rebalance date | Defaults to the latest one (2026-09-21). |
| S&P 500 total-return benchmark | Show or hide an external index comparison | Uses the same saved execution and exit dates; dividends reinvested, with no index fees or trading costs. It is not a portfolio policy or asset-universe choice. |

## Outputs

* **Historical backtest:** terminal wealth from $1, annualized excess Sharpe, realized 5-day 95% CVaR,
  daily max drawdown and mean turnover, each with its difference from equal weights. A table
  lists every saved policy at the same universe, cap and cost.
* **Wealth path** of the selected policy and of equal weights at the displayed transaction cost.
  An optional S&P 500 total-return line and its terminal wealth provide an
  external, gross buy-and-hold reference. The KPI differences continue to use
  equal weights as the matched policy baseline.
* **Recommended weights** for the chosen date with the cap and equal weights marked, and a
  per-asset table of the forecast five-day risk and the trailing-mean return input. The weights can be downloaded as CSV.
* **Predicted portfolio CVaR (95%)**, **expected five-day return** under the trailing-mean assumption,
  **turnover** at that rebalance and the **trading cost** it implies.
* A note that everything is a historical backtest, not a forecast of future returns.

## Where the numbers come from

| Universe | Caps | Folder(s) read |
|---|---|---|
| 10 industries | 10% | `experiments/industry10_cap10/` |
| | 15% (main) | `experiments/matched_timing/` and `experiments/clean_re_run/` |
| | 20%, 30%, none | `experiments/industry10_cap_sensitivity/{cap20,cap30,no_cap}/` |
| 17 industries | 10–30%, none | `experiments/industry17_cap{10,15,20,30}/`, `industry17_no_cap/` |
| 10 + 3 | all | `experiments/cross_asset_10plus3/{cap10,…,no_cap}/` |
| 17 + 3 | all | `experiments/cross_asset_17plus3/{cap10,…,no_cap}/` |

From each folder the app reads `*_decisions.csv` (weights, five-day net returns and turnover for every
policy and date), `test_decision_results.json` or `decision_results.json` (saved metrics at 10 bp) and
`cost_sensitivity_results.json` (saved metrics at 0/5/10/25 bp). Forecasts come from the universe's
`validation_forecasts.csv` and `test_forecasts.csv` (`clean_re_run`, `industry17_cap20`,
`cross_asset_10plus3`, `cross_asset_17plus3`), and radii from those folders' `frozen_params.json`.
See `FROZEN_SETTINGS_AND_RUN.md` for how each was produced.

The optional S&P 500 line reads the frozen `prototype/benchmarks/sp500tr_daily.csv`
snapshot. Its source, alignment rule and limitations are documented in
`prototype/benchmarks/README.md`. It does not enter any saved model or policy.

For 0/5/25 bp in the continuous window, `prototype/cost_paths/` contains per-date
decisions reproduced from the frozen forecast files and the original optimizer.
`generate_cost_paths.py` records an audit and checks terminal wealth, CVaR, and
turnover against each existing cost-sensitivity summary before retaining a path.
The ten-industry 10% cap uses the exact equal-weight identity instead of a new solve.

**Predicted portfolio CVaR.** For the chosen date the app rebuilds the scenario bank exactly as the
backtests did: the 500 most recent completed joint residual vectors
`(r − trailing mean) / trailing risk`, scaled by the selected model's saved risk forecast and added to the
trailing mean. It then evaluates the saved weights on those scenarios (empirical 95% CVaR = mean of the
worst 25 losses). For DRO it also shows the robust objective `CVaR + radius / (1 − α) · ‖w‖₂`. This is
an evaluation of saved weights, not an optimization.

## Limits you will see in the app

* Cost-specific weights and wealth paths are available for the continuous 2015–2026 window
  for equal weight, trailing, Ridge, and DRO at 0/5/10/25 bp.
* Cost sensitivity was saved only for equal weight, trailing, Ridge and DRO. Exploratory models fall back to 10 bp with a note.
* The cost grid was saved only for the continuous 2015–2026 window; other windows show 10 bp.
* The cluster ("group cap") policies are in the saved files but not exposed, because their 40% cluster cap was often relaxed.
* All 2015–2026 results are exploratory: those years were inspected during the project.

## Files

| File | Purpose |
|---|---|
| `app.py` | Streamlit interface |
| `prototype_data.py` | read-only loaders, input → saved-policy mapping, scenario-bank CVaR |
| `generate_cost_paths.py` | reproducible cost-path generation and summary checks |
| `cost_paths/` | audited per-date 0/5/25 bp paths for the continuous window |
| `check_prototype.py` | consistency checks against saved results |
