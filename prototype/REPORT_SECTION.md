# Draft: prototype section for the final report

*Draft for team review. The LaTeX version of the same text replaces the old "Prototype status" paragraph in
`outputs/Team5_Final_Consolidated_Report.tex`.*

## Interactive prototype

We built a local, interactive decision dashboard (`prototype/app.py`, Streamlit) that turns the saved
analysis into a tool a portfolio manager could query. Run `streamlit run prototype/app.py` from the project root.

**Design choice: read, don't refit.** The prototype loads only the per-date forecasts and per-date backtest
decisions already saved by the frozen experiments. It does not refit forecast models or re-solve portfolios. This keeps the
demonstration fast (a few seconds to start) and guarantees that every number on screen matches the
report. A check script (`prototype/check_prototype.py`) confirms this. Compounding the saved five-day
returns reproduces all saved terminal wealths for the 20 universe-by-cap settings. Re-solving the CVaR
problem on the rebuilt scenario bank reproduces the saved weights to within 1e-7.

**User inputs.** The user chooses (i) the universe: 10 or 17 industries, or either one plus a 1Y Treasury, a 10Y
Treasury and gold. Treasury/gold is a universe choice rather than a toggle, and the Treasury returns are
labeled as yield approximations. They also choose (ii) the risk forecast: trailing 5-day RMS, Ridge, or the exploratory LASSO, PCA-Ridge,
gradient boosting or MLP; (iii) the decision rule: equal weight, nominal CVaR or Wasserstein DRO; (iv) the DRO
radius: zero or the validation-selected value; (v) a per-asset cap of 10%, 15%, 20%, 30% or none; (vi) a transaction
cost of 0, 5, 10 or 25 bp; (vii) the backtest window; and (viii) the decision date.

**Outputs.** For the chosen date the prototype shows the recommended weight for every asset against the cap
and equal weights. It also shows each asset's predicted five-day risk and trailing-mean return, and the
predicted portfolio 95% CVaR, which evaluates the saved weights on the same 500 completed joint residual
scenarios used by the optimizer. The other date-level outputs are the expected five-day return, the
turnover and the implied trading cost. For the backtest it reports terminal
wealth, annualized excess Sharpe ratio, realized 95% CVaR, maximum drawdown and mean turnover. Each is
shown next to its difference from equal weights, and a table ranks all saved policies at the same
setting. A footer states that the results are historical backtests, not forecasts of future returns.

**Example.** In the main setting (10 industries, 15% cap, 10 bp, Ridge, nominal CVaR) the latest decision
(2026-09-21) holds six industries at the 15% cap and Telecom at 9.9%. It holds essentially no Durables,
Manufacturing or Energy, which have the highest forecast risk. Its predicted CVaR is 3.70%, against 4.40% for equal
weights. The trade-off is a lower trailing-mean return (0.193% against 0.234% per five days). Historically
this policy ends with wealth 3.685 against 3.761 for equal weights, with lower realized CVaR (5.71% against
6.18%) and a smaller drawdown (−34.0% against −36.7%). This matches the report's central finding: better risk
forecasts change and de-risk allocations but do not guarantee higher wealth.

**Limitations.** Weights and wealth paths were saved only for the 10 bp base run. Changing the cost updates
the saved summary metrics, which were re-optimized at each cost, while the weights stay on the 10 bp path. Cost
sensitivity exists only for equal, trailing, Ridge and DRO, and the cluster-cap policies are not exposed. The
interface labels each of these cases on screen.
