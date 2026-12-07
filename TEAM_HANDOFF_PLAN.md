# Team 5 project handoff plan

**Meeting reference:** December 4, 6:00 p.m.  
**Project:** Risk forecasting and portfolio allocation

This document explains the project in plain language and gives each teammate a concrete task. The goal is for every person to be able to complete a useful part without first learning the entire codebase.

For Sane's frozen-settings audit and exact analysis commands, use [FROZEN_SETTINGS_AND_RUN.md](FROZEN_SETTINGS_AND_RUN.md). This is the run guide for the saved analysis; prototype instructions will be added after the prototype exists.

## 1. Project summary

We use daily returns for Kenneth French industry portfolios from 2000 through September 2026. The main equity universes are the 10-industry and 17-industry versions. We also have exploratory versions that add a one-year Treasury proxy, a ten-year Treasury proxy, and gold.

The project has two linked stages:

1. **Forecast risk.** For each asset, predict its near-term realized risk, measured by the root-mean-square magnitude of its future daily returns.
2. **Choose portfolio weights.** Use the risk forecasts to choose a long-only portfolio whose worst simulated 5% losses are as small as possible, while accounting for trading costs and maximum-weight limits.

The final output is therefore a recommended asset-weight vector, together with the predicted risk, estimated tail loss, turnover, and backtested portfolio outcomes.

The project does **not** claim that the machine-learning models predict stock returns accurately. The main ML task is risk forecasting. Expected return in the portfolio scenarios comes from a trailing historical mean and is treated as an assumption, not as a separately validated ML forecast.

## 2. Data and timing

The project uses the following timing rule:

- Information available through the close of day (t) is used to make the decision.
- The trade is executed at the close of day (t+1).
- The portfolio earns returns from days (t+2) through (t+6).

For the main five-day experiment, the risk target for asset (i) is

\[
v_{i,t}=
\sqrt{\frac{1}{5}\sum_{h=2}^{6}r_{i,t+h}^{2}},
\]

where (r_{i,t+h}) is the asset's daily return. The target is a realized risk magnitude, not an expected return.

The original development split is:

| Period | Role |
|---|---|
| 2000–2009 | Initial model development and training |
| 2010–2014 | Validation, including penalty and DRO-radius choices |
| 2015–2026 | Exploratory holdout evaluation |

The monthly implementation does not keep one model frozen from 2000. At each monthly refit, it uses only completed labels from the most recent five calendar years. This rolling refit is the project's response to changing financial conditions.

## 3. Why five days?

Five days is a **weekly portfolio-review assumption**. It matches the five trading days over which the portfolio earns returns after the next-close execution rule. This gives the forecast a direct operational meaning: the model estimates the risk of the exact exposure that the portfolio will hold for one review cycle.

We should not claim that five days is statistically optimal. We ran separate exploratory checks for 1, 2, 5, 10, 15, 20, and 30 trading days. Changing the horizon changes the target, trading frequency, scenario construction, and transaction costs, so the results cannot be ranked by raw MAE alone. The five-day horizon remains the main analysis because it was the prespecified weekly operating rule; the other horizons are robustness checks.

## 4. How the industries are classified

The industry labels come from Kenneth French's research portfolios. Stocks are assigned using four-digit Standard Industrial Classification (SIC) codes. The 10-industry and 17-industry files are two alternative levels of aggregation; they are not 27 separate industries used together.

The ten broad groups are: consumer nondurables, consumer durables, manufacturing, energy, high technology, telecommunications, shops, healthcare, utilities, and other.

The seventeen groups are: food, mining, oil, textiles, consumer durables, chemicals, consumer products, construction, steel, fabricated products, machinery, automobiles, transportation, utilities, retail, finance, and other.

The detailed SIC descriptions are in the appendix of the final report. These are research portfolios, not individual securities or sector ETFs. This matters because the backtest uses portfolio returns and does not represent a complete live trading system.

## 5. Models in the forecasting stage

All models predict log five-day realized risk and then transform the prediction back to the risk scale.

| Model | Plain-language description | Role |
|---|---|---|
| Trailing five-day risk | Uses the most recent five-day RMS risk directly | Simple prediction baseline |
| Ridge regression | Linear model with an L2 penalty | Main model; best-supported risk forecast |
| LASSO | Linear model with an L1 penalty that can remove features | Sparse robustness check |
| Gradient boosting | Many small trees added sequentially | Nonlinear comparison |
| MLP | Small one-hidden-layer neural network trained by backpropagation | Neural-network comparison |

The main conclusion is that Ridge improves risk MAE relative to the trailing baseline, while the nonlinear models do not provide a stable additional advantage. The MLP was tested, but it should remain a robustness comparison rather than the main model.

## 6. Optimization stage

The optimizer uses 500 completed historical joint return scenarios. It minimizes empirical 95% CVaR plus proportional trading cost:

\[
\min_w \operatorname{CVaR}_{0.95}(-w^\top R)
 +\kappa\lVert w-w^-\rVert_1,
\]

subject to

\[
\sum_iw_i=1,\qquad 0\leq w_i\leq c.
\]

Here:

- (w_i) is the recommended weight of asset (i);
- (R) is a simulated joint return vector;
- (w^-) is the portfolio after previous holdings drift;
- (kappa) is the assumed proportional trading cost;
- (c) is the maximum weight allowed for one asset.

The project compares equal weights, nominal CVaR, DRO, and several cap limits. The cap is especially important because an uncapped optimizer can concentrate heavily in one industry. A positive DRO radius is tested as a robustness extension, but the selected radius was zero in the original main cap analysis, so DRO is not presented as a universal improvement.

## 7. Prototype design

The prototype should expose only parameters that the saved analysis can support:

**User inputs**

- Universe: 10 industries, 17 industries, 10+3, or 17+3;
- risk forecast: trailing baseline, Ridge, or an exploratory model;
- per-asset cap: 10%, 15%, 20%, 30%, or no cap;
- transaction cost: 0, 5, 10, or 25 basis points;
- decision rule: equal weight, nominal CVaR, or DRO;
- DRO radius: zero or a saved validation-selected value;
- whether to include Treasury and gold assets in the mixed universe.

The cash/Treasury choice should be a universe selection, not an arbitrary toggle applied to an equity-only result. The Treasury series are duration-based approximations and should be labeled clearly.

**Prototype outputs**

- Recommended weight for every asset;
- predicted five-day risk by asset;
- predicted portfolio CVaR;
- expected five-day return under the trailing-mean assumption;
- estimated turnover and transaction cost;
- historical terminal wealth, Sharpe ratio, CVaR, and maximum drawdown for the selected saved experiment;
- a comparison with equal weights;
- a short note showing that the results are historical backtest outputs, not guaranteed future returns.

The prototype should read saved forecasts and decision results rather than silently refitting models. This keeps the demonstration fast and makes it reproducible.

## 8. Work allocation

The following assignments are designed so that teammates can work in parallel.

| Person | Primary responsibility | Concrete deliverable |
|---|---|---|
| **Sane** | Rerun coordination and prototype | Confirm the final frozen settings; implement the prototype controls and outputs; write the run instructions; ask the group to review before changing the main analysis |
| **Cia** | Data and industry explanation | Verify the French data files, date coverage, return units, 10- and 17-industry lists, and mixed-asset source notes; write a one-page data memo |
| **Yiyang** | Forecasting models | Reproduce the Ridge, LASSO, gradient-boosting, and MLP tables; prepare one clear chart comparing MAE/QLIKE; explain which model is selected and why |
| **Cynthia** | Optimization and robustness | Reproduce cap, cost, CVaR, DRO, turnover, and drawdown tables; check that equal weights and capped policies use matched dates; write the decision-analysis paragraph |
| **Chern Hui Er** | Report and presentation integration | Assemble the methods/results narrative, insert the data and optimization tables, check notation and references, and prepare the 2–3 slides explaining the decision workflow |
| **Chrissy and Sane** | Presentation | Prepare the spoken story and prototype demonstration; practice explaining the five-day choice, industry classification, and why equal weights remain an important benchmark |

Each person should commit a short written memo or checked table, not only verbal comments. Everyone should review the final numerical claims before submission.

## 9. Immediate handoff checklist

1. Cia confirms the data description and industry lists.
2. Yiyang confirms the forecast table and selected Ridge result.
3. Cynthia confirms the matched decision tables and the role of the cap.
4. Sane builds the prototype from saved outputs and adds a README.
5. Chern Hui combines the checked material into the presentation and report.
6. The full team reviews the final claims, especially the distinction between prediction accuracy, portfolio outcomes, assumptions, and causal effects.

The main story should be simple: better risk forecasts can make optimization trade less and manage tail risk better, but simple diversification constraints and equal weights remain difficult benchmarks. The project demonstrates how forecasts support decisions; it does not claim guaranteed investment profits.
