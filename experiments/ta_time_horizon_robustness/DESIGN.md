# TA follow-up: time-window and horizon robustness protocols

Status: implemented and evaluated for the 10-industry reference universe, then repeated for 17 industries, 10+3, and 17+3 in separate subfolders. Results are in `RESULTS.md`, each universe subfolder's `RESULTS.md`, and `CROSS_UNIVERSE_SUMMARY.md`. No existing main experiment was changed. These are separate exploratory checks, not replacements for the frozen five-day main analysis.

## A. Time-window robustness: does recency matter?

### Question

The main pipeline already refits coefficients and scalers monthly on the trailing five calendar years, using only completed labels. Its 2000–2009/2010–2014 split governs the original model selection, not a single model carried unchanged into 2026. This check asks whether *the length and stability of the recent training window* matter. It must distinguish a fixed hyperparameter such as Ridge alpha from continually re-estimated coefficients.

### A1. Three pre-2015 chronological five-year blocks

| Block | Initial fit | Hyperparameter validation | Scored year |
|---|---|---|---|
| 1 | 2000–2002 | 2003 | 2004 |
| 2 | 2005–2007 | 2008 | 2009 |
| 3 | 2010–2012 | 2013 | 2014 |

Within each block, use the three-year history only to initialize Ridge. During the validation and scored years, refit monthly on the trailing **three calendar years** restricted to dates within that block. Select Ridge's penalty from a predeclared grid using its block's validation year; then freeze that setting during the block's scored year. At each refit date T, a row is eligible only if its feature date precedes T and its label exit date is at or before T. Keep feature engineering causal and permit prior data only for historical feature lags, not for fitting outside the block. The scored year is an out-of-sample result for that block's *preselected rule*, not a pool for picking a winning setting. Never choose the final hyperparameter by looking at these scored-year results and then present those same years as independent confirmation.

Report each block separately with its paired loss difference against the matching trailing-risk baseline. Do not pool individual industry-date rows as if they were independent. Report MAE, QLIKE, and selected penalties. These three blocks are a small, historically diverse diagnostic, not proof of generalization.

### A2. More direct recency check on common dates

On the same calendar-year evaluation dates, compare rolling three-, five-, and ten-calendar-year training windows, all refitted monthly. Use the **same Ridge family, features, hyperparameter grid, target, and baseline** for all windows. Select penalties only from pre-2015 rolling-origin validation (score 2010–2014 with completed information before each refit); also compare at a common fixed penalty to isolate lookback length. In the later 2015–September 2026 period, report performance separately by calendar year, but do not pick a winner there. A three-year window may adapt faster but estimate noisier coefficients; a ten-year window may be more stable but adapt slowly. This comparison is the actual test of the TA's distribution-shift concern.

The block check and common-date recency check answer different questions. A1 tests whether tuning and performance persist across historical eras. A2 isolates the effect of training-window length on identical future dates. Preserve the frozen main analysis and save all outputs only in this experiment folder.

## B. Separate forecast/holding-horizon experiment

### Why five days in the main study?

Five trading days approximate a weekly portfolio review cycle and exactly match the five daily close-to-close returns earned between the assumed close-(t+1) execution and close-(t+6) exit. The forecast therefore targets the risk of the actual exposure being chosen. Five is an **operational design assumption**, not a statistically established optimum; one-, two-, ten-, fifteen-, or twenty-day horizons are plausible for different trading mandates. Say this directly in the paper. A five-day result cannot justify the horizon by itself.

### Predeclared comparison

Primary comparison: h = 1, 5, 10, 20 trading days (daily, roughly weekly, two-week, and monthly holding). Supplementary checks: h = 2 and 15. A 30-day check was added after the first four horizon results had been viewed, in response to the original user example; label it explicitly **post-hoc exploratory**. Do not promote any horizon after examining 2015–2026 results.

At decision close t, assume execution at close t+1. For every horizon use the same definition

    v^(h)_{i,t} = sqrt[(1/h) sum_{j=2}^{h+1} r^2_{i,t+j}],

where r_{i,t+j} is the simple daily return. The label exits at close t+h+1; it enters training only after that close. The h=1 target is absolute next-earned-day return. Hold each allocation for exactly h earned daily returns, then rebalance a single non-overlapping portfolio. A fixed trading-calendar anchor determines the rebalance dates for every strategy within a horizon; use the same feasible **calendar start and end dates** across horizons for portfolio performance comparisons, even though their rebalance dates differ. Retain the same asset universe, source-vintage, execution convention, and per-unit-turnover cost assumption.

For each h, retain the same causal 5/20/60-day, VIX, and industry-identity Ridge inputs to isolate the target/horizon change; regenerate the trailing-h-day risk baseline and h-specific return scenarios from **completed** historical h-day outcomes. Fit Ridge and its scaler only within each trailing monthly training window. No five-day label, scenario, or cost should be reused as if it were an h-day quantity. Preserve the 2000–2009 development, 2010–2014 pre-2015 selection, and exploratory 2015–September 2026 evaluation chronology; a horizon-specific implementation needs its own validation-frozen Ridge penalty. The 2015–2026 data were previously inspected in this project, so all new horizon comparisons remain exploratory.

Forecast comparison: report Ridge MAE and QLIKE **relative to the matching h-day trailing-risk baseline**, with paired uncertainty intervals within h. Short-horizon QLIKE is unstable where rounded returns make the trailing baseline zero or near zero, so emphasize MAE and report QLIKE floor sensitivity separately. Do not rank horizons by raw MAE: their targets have different distributions and noise levels. Report calendar-year scores, not only a pooled number. Decision comparison: report net calendar-time terminal wealth or CAGR, annualized Sharpe, maximum drawdown, realized tail loss over common 20-trading-day windows, turnover per year, and cost deducted per year. Compare equal weights and the same nominal capped decision policy first; extend to DRO only if h-specific scenario and radius definitions can be recalibrated from pre-2015 information. A lower-turnover longer horizon should not be credited to its forecast alone; report turnover and costs separately. For bootstrap inference use calendar-time blocks of the same length for every horizon, not 12 decisions when decisions are daily for one h and monthly for another.

The primary interpretation should be a **trade-off curve**, not a contest to declare the numerically best horizon: short horizons may adapt faster but trade more and have noisier one-day risk labels; long horizons may smooth noise but react slower and provide fewer independent decisions. If five days is not clearly superior, describe it as a reasonable weekly operating point rather than an empirically optimal choice. If the goal is to select a new horizon for future use, make that choice using pre-2015 validation only and seek genuinely new data for independent confirmation.

## Leakage and reporting gates

1. Before each fit, log the first/last feature date and the latest label exit date. Enforce latest exit date <= fit date for every h and every block.
2. Fit all transforms on past eligible rows; do not reset a rolling feature at an arbitrary block boundary using future observations.
3. Preserve raw data files, frozen main results, and the existing report tables. Save each check in this folder under distinct output names.
4. Label every 2015–2026 result exploratory because this period was already inspected. No retrospective split or script isolation can undo that inspection.
5. Report negative and inconclusive results, uncertainty intervals, and the number of decision dates per horizon and year.

## Sources for the design

- Kenneth French, Data Library: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
- Corsi (2009), *A Simple Approximate Long-Memory Model of Realized Volatility*: https://doi.org/10.1093/jjfinec/nbp001 (supports modeling different volatility horizons, not that five is optimal).
- scikit-learn, `TimeSeriesSplit`: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html (chronological splits; explicit label-exit checks are still required here).
