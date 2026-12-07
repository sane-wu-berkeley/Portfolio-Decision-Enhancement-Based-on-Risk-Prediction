# Team 5: complete analysis inventory for discussion

**INDENG 242A · December 2026 · Sane Wu, Cia Chen, Yiyang Luo, Cynthia Cui, Chern Hui Er**

**Status.** This report organizes existing saved experiments. It does not introduce new forecasts, backtests, model selection, or test-period results. All 2015–September 2026 comparisons are exploratory because later-period results were inspected during the project. The final project report is a shorter companion document; the interactive prototype is still pending.

## 1. What was studied

The project began with forecasting five-day industry returns, where the rolling historical mean beat Ridge, random forest, and an MLP on test MAE. It then shifted to the more predictable target of *next-five-day realized RMS risk*:

$$
v_{i,t}=\sqrt{\frac15\sum_{h=2}^{6}r_{i,t+h}^{2}}.
$$

Information through close $t$ supports assumed execution at close $t+1$; the earned returns are $t+2$ through $t+6$. Initial training is 2000–2009, validation 2010–2014, and exploratory evaluation 2015–September 2026. Models are refitted monthly on trailing five-calendar-year windows, using completed labels only. The common risk-decision method uses 500 completed joint return scenarios, 95% CVaR, long-only full investment, and assumed proportional trading costs of 0/5/10/25 basis points per unit of absolute weight traded.

The four evaluated asset sets are separate studies, not interchangeable portfolios:

| Universe | Assets | Data and primary caveat |
|---|---:|---|
| 10 industries | 10 | Kenneth French value-weighted research portfolios. |
| 17 industries | 17 | A different partition of underlying U.S. stocks, not seven independently added sectors. |
| 10+3 | 13 | Ten industries plus yield-derived 1Y and 10Y Treasury return approximations and gold spot returns. |
| 17+3 | 20 | Seventeen industries plus the same three approximate/spot assets. |

The 1Y series called `Cash1Y` is **not** a risk-free cash account. The gold source changes around 2015. The mixed-asset data sources and construction are documented in [DATA_SOURCES.md](../experiments/cross_asset_feasibility/DATA_SOURCES.md). French industry portfolios are not directly traded funds. No result establishes executable or live profitability.

## 2. Forecasting findings

![Pooled risk-forecast MAE by universe](discussion_charts/forecast_mae.png){width=68%}

MAE values are percentage points of daily five-day RMS risk. The lower pooled errors in the mixed universes partly reflect their three lower-volatility assets; industry-only errors are listed after the table.

| Universe | Trailing 5d MAE | Ridge | Gradient boosting | MLP | LASSO | PCA-Ridge | Ridge QLIKE |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10 industries | 0.471% | 0.375% | 0.406% | 0.384% | 0.365% | 0.372% (3 PCs) | −7.749 |
| 17 industries | 0.524% | 0.402% | 0.441% | 0.412% | 0.413% | 0.402% (3 PCs) | −7.665 |
| 10+3 | 0.404% | 0.318% | 0.337% | 0.325% | 0.311% | 0.316% (2 PCs) | −8.556 |
| 17+3 | 0.473% | 0.364% | 0.391% | 0.373% | 0.370% | 0.362% (2 PCs) | −8.158 |

Ridge materially improves on trailing-five-day risk in each universe. The 10-industry LASSO point MAE of 0.365% is below Ridge's 0.375%, but their paired difference is −0.010 percentage points with 95% interval [−0.034, +0.004]. In 17 industries, LASSO's 0.413% is worse than Ridge's 0.402%; the LASSO-minus-Ridge interval is [+0.004, +0.016] percentage points. In 10+3, LASSO-minus-Ridge is −0.007 [−0.024, +0.002]; in 17+3 it is +0.006 [−0.006, +0.014]. These rankings do not establish a robust general advantage for sparse regression.

The mixed-universe **industry-only** Ridge MAEs are 0.371% (10+3) and 0.403% (17+3), while the corresponding three added-asset MAEs are 0.144% in both. These stratified values prevent the lower-volatility assets from masking industry errors. Boosting and the MLP did not consistently beat Ridge. PCA captured common risk variation but did not produce a stable material improvement over Ridge. The original return-forecasting project was a negative result: the rolling-mean baseline had pooled test MAE 2.081% and RMSE 3.097%, better than the original Ridge, random forest, and MLP return models. This motivated the shift to risk forecasting rather than an unverified claim of improved return prediction.

### Fixed-15%-cap SNR extension in 17+3

This later experiment is **exploratory** and uses a different, 15%-cap validation radius from the original 17+3 cap grid. Each method is evaluated against the original unsmoothed target.

| Risk input | Test MAE | Test QLIKE | Nominal wealth at 10 bp | Nominal CVaR | Mean turnover |
|---|---:|---:|---:|---:|---:|
| Trailing 5d | 0.473% | −7.285 | 1.809 | 3.415% | 0.616 |
| Ridge | 0.364% | −8.158 | 2.337 | 3.165% | 0.106 |
| Smoothed-label Ridge | 0.367% | −8.180 | 2.313 | 3.217% | 0.211 |
| PCA-Ridge | 0.362% | −8.149 | 2.341 | 3.136% | 0.109 |
| LASSO-screened Ridge | 0.364% | −8.167 | 2.411 | 3.213% | 0.123 |
| Four-model forecast average | 0.363% | −8.169 | 2.370 | 3.192% | 0.115 |
| Volatility-scaled-feature Ridge | 0.369% | −8.141 | 2.352 | 3.125% | 0.113 |

None of the five enhanced methods has a paired MAE or nominal-wealth interval excluding zero in its favor over Ridge. Smoothed-label Ridge's QLIKE interval favors it, but the test involved multiple exploratory methods and its MAE and wealth did not improve reliably. The original 17+3 cap-grid radius is zero; the separate fixed-15% SNR exercise selected 0.00025 using its own validation question. They are different calibrations and must not be conflated.

## 3. Decision findings across the five requested caps

![Terminal wealth by cap and universe](discussion_charts/wealth_by_cap.png){width=67%}

Wealth starts at 1. The horizontal equal-weight line is an action benchmark, not a forecast. All lines are saved exploratory 2015–September 2026 outcomes at an assumed 10 bp trading cost. A 10% cap for ten industries forces exactly 10% in each industry.

![Observed CVaR by cap and universe](discussion_charts/cvar_by_cap.png){width=58%}

Observed worst-5% five-day net-loss CVaR is shown in the third plot. Lower CVaR under looser caps can come with lower wealth or heavy exposure to the approximate 1Y Treasury; it is not automatically a superior decision.

The next tables include **only equal weights and the requested 10%, 15%, 20%, 30%, and no-cap cases**. “Trailing” means nominal CVaR with trailing-five-day risk. “Ridge” and “DRO” use the Ridge risk forecast. Every cap applies to every asset in that universe.

### Equity-only universes

| Universe | Cap | Equal wealth | Trailing wealth | Nominal Ridge wealth | DRO Ridge wealth | Nominal Ridge CVaR | Nominal Ridge turnover |
|---|---|---:|---:|---:|---:|---:|---:|
| 10 | 10%* | 3.761 | 3.761 | 3.761 | 3.761 | 6.182% | 0.014 |
| 10 | 15% | 3.761 | 2.869 | 3.685 | 3.657 | 5.714% | 0.083 |
| 10 | 20% | 3.761 | 2.715 | 3.531 | 3.493 | 5.648% | 0.104 |
| 10 | 30% | 3.761 | 2.358 | 2.810 | 2.845 | 5.566% | 0.142 |
| 10 | No cap | 3.761 | 1.992 | 2.797 | 2.723 | 5.425% | 0.180 |
| 17 | 10% | 3.844 | 2.648 | 3.444 | 3.392 | 5.998% | 0.093 |
| 17 | 15% | 3.844 | 2.388 | 3.528 | 3.542 | 5.714% | 0.118 |
| 17 | 20% | 3.844 | 2.103 | 3.428 | 3.346 | 5.527% | 0.140 |
| 17 | 30% | 3.844 | 1.966 | 3.238 | 3.179 | 5.284% | 0.146 |
| 17 | No cap | 3.844 | 1.385 | 2.952 | 3.081 | 5.264% | 0.156 |

*With ten industries, fully invested nonnegative weights each at most 10% must equal 10%. The 10%-cap identity cannot demonstrate model value. At 10-industry 15% cap, Ridge reduces turnover from trailing risk's 0.414 to 0.083. At 17-industry 20% cap, it falls from 0.892 to 0.140. The paired nominal Ridge-minus-trailing wealth differences are +0.816 [+0.223, +2.140] in the 10-industry 15% setting and +1.324 [+0.394, +2.934] in the 17-industry 20% setting. Their observed CVaR reductions have intervals that include zero.

### Mixed universes

| Universe | Cap | Equal wealth | Trailing wealth | Nominal Ridge wealth | DRO Ridge wealth | Nominal Ridge CVaR | Nominal Ridge turnover |
|---|---|---:|---:|---:|---:|---:|---:|
| 10+3 | 10% | 3.247 | 2.553 | 2.853 | 2.890 | 4.110% | 0.069 |
| 10+3 | 15% | 3.247 | 2.090 | 2.362 | 2.417 | 3.286% | 0.099 |
| 10+3 | 20% | 3.247 | 1.799 | 2.011 | 2.091 | 2.755% | 0.107 |
| 10+3 | 30% | 3.247 | 1.408 | 1.718 | 1.760 | 1.937% | 0.091 |
| 10+3 | No cap | 3.247 | 1.186 | 1.192 | 1.231 | 0.743% | 0.023 |
| 17+3 | 10% | 3.506 | 2.129 | 2.813 | 2.813 | 4.107% | 0.101 |
| 17+3 | 15% | 3.506 | 1.809 | 2.337 | 2.337 | 3.165% | 0.106 |
| 17+3 | 20% | 3.506 | 1.640 | 2.067 | 2.067 | 2.618% | 0.098 |
| 17+3 | 30% | 3.506 | 1.371 | 1.838 | 1.838 | 1.862% | 0.081 |
| 17+3 | No cap | 3.506 | 1.176 | 1.200 | 1.200 | 0.743% | 0.022 |

The 17+3 cap-grid validation radius is 0, so its nominal and DRO columns match exactly. In 10+3, validation selected radius 0.001, the upper endpoint of the prespecified grid; DRO has higher point wealth under each cap, but same-cap paired 95% wealth intervals include zero. The cap effect is especially strong in the mixed universes because the optimizer can shift to the low-volatility approximate 1Y Treasury. At no cap, nominal Ridge averages 93.1% in that asset in both mixed universes. The associated lower tail loss and lower wealth are a different risk-return mix, not a victory for forecasting accuracy.

### Risk, drawdown, and the anchor mismatch

The commonly quoted **3.761 equal vs 3.685 Ridge wealth** and **6.18% vs 5.71% CVaR** come from the **10-industry equity 15%-cap** analysis. Its saved daily maximum drawdowns are **−36.74%** for equal weights and **−34.02%** for nominal Ridge. The **−33.62% vs −19.00%** drawdowns come from the **17+3 mixed 15%-cap** analysis, where wealth is **3.506 vs 2.337** and CVaR is **5.699% vs 3.165%**. The latter is a larger reduction in drawdown, accompanied by a materially larger wealth sacrifice. These are two distinct comparisons and cannot be merged into one claim.

The evidence supports a cautious three-part story: better risk forecasts can reduce turnover; risk-focused allocation can lower observed tail loss at a cost in wealth; and simple caps curb concentration. It does **not** support the absolute statement that no ML policy can ever beat equal weights: some exploratory policies outside the core matched comparisons have higher wealth point estimates. Nor does it show that a 15% cap is universally best. The related [DeMiguel, Garlappi, and Uppal (2009)](https://doi.org/10.1093/rfs/hhm075) paper explains why a simple 1/N benchmark can be hard to beat when portfolio inputs are estimated with error; it does not prove a universal ranking for these data.

## 4. Concentration, DRO, and group-cap checks

| Study | No-cap nominal Ridge mean largest weight | Share of dates largest >50% | Other evidence |
|---|---:|---:|---|
| 10 industries | 47.29% | 36.95% | Mean 4.48 industries above 1% weight. |
| 17 industries | 45.92% | 35.08% | Mean 4.91 industries above 1% weight; top three weights sum to 87.05% on average. |
| 10+3 | 93.1% mean weight in approximate 1Y Treasury | — | No-cap nominal wealth 1.192; observed CVaR 0.743%. |
| 17+3 | 93.1% mean weight in approximate 1Y Treasury | — | No-cap nominal wealth 1.200; observed CVaR 0.743%. |

In equity-only 10 industries, moving the nominal Ridge cap from 20% to 30% lowers terminal wealth by 0.721, with paired interval [−1.893, −0.139], while the CVaR difference interval includes zero. In 17 industries, the 15%-minus-20% nominal Ridge wealth interval includes zero. In 10+3 and 17+3, no-cap-minus-20%-cap nominal Ridge wealth intervals are [−1.826, −0.183] and [−1.815, −0.220], respectively, while the corresponding observed CVaR differences favor no cap. These are exploratory trade-offs, not post hoc cap recommendations.

The equity-only DRO radius is 0.00025 in the saved core runs. Under the ten-industry 15% and seventeen-industry 20% caps, paired nominal-minus-DRO Ridge wealth intervals include zero. In the original 17+3 cap grid, validation selected a zero radius; DRO and nominal are therefore identical there. The fixed-15%-cap SNR study separately selected a positive radius, giving a small saved-path nominal-minus-DRO Ridge wealth interval below zero but a CVaR interval crossing zero. This cost- and calibration-specific exploratory result does not show a stable DRO advantage across universes or cap settings.

The K-means **40% group-cap** controls are separate from the per-industry caps above. Their feasibility varied. In the 10-industry run, the requested 40% group cap was relaxed on **410/590** decisions and reached **70%**; that result is a variable-cap policy, not a fixed-40%-cap success. In seventeen industries, the 20%-industry-cap version needed **0/590** relaxations, while the 15%-cap version needed **45/590** and reached **42.5%**. In the mixed 10+3 universe, the 10%-asset-cap version needed **434/590** relaxations and reached **80%**; in 17+3, the 10%-asset-cap version needed **1/590** and reached **50%**. These controls remain exploratory and do not change the main cap-grid interpretation.

## 5. Cost and tail sensitivity

The optimizers were re-solved at each assumed proportional cost. The table uses the representative 20% cap; terminal wealth starts at 1.

| Universe, nominal Ridge | 0 bp | 5 bp | 10 bp | 25 bp |
|---|---:|---:|---:|---:|
| 10 industries | 3.569 | 3.461 | 3.531 | 3.253 |
| 17 industries | 3.743 | 3.624 | 3.428 | 3.057 |
| 10+3 | 2.165 | 2.084 | 2.011 | 1.929 |
| 17+3 | 2.197 | 2.106 | 2.067 | 1.987 |

Net wealth can be nonmonotone in assumed cost because each cost induces a different optimizer solution, in addition to a different trading deduction. The main CVaR confidence is 0.95; 0.90 and exploratory 0.99 were tested at representative caps, with especially noisy tail estimation at 0.99. The five-day targets overlap; paired moving-block intervals use 12 decision blocks. Intervals condition on saved paths, do not repeat tuning, and do not undo earlier test inspection. The 2026-only check contains 37 decisions and is too short to support strong tail claims.

## 6. What to present and what remains

For the presentation, lead with the matched ten-industry 15%-cap comparison: **0.414 to 0.083 turnover**, **2.869 to 3.685 wealth** against trailing risk, and **3.761 equal-weight wealth with 6.18% CVaR versus 3.685 Ridge wealth with 5.71% CVaR**. Then show the cap and concentration chart, followed by the separate 17+3 drawdown example. Explain that a risk forecast changes decisions without predicting returns, while equal weights and explicit caps remain essential benchmarks. The positive SNR and DRO point estimates should remain exploratory checks, not headline claims.

The required prototype is not yet implemented. It should read saved outputs and let users switch universe, cap, forecast, nominal/DRO, and assumed cost, showing weights, wealth, CVaR, turnover, and drawdown. The final submitted report should describe and demonstrate the *implemented* interface. Team members should review the data provenance, numerical tables, limitations, and how to explain the three findings in their own words.

### Source map for detailed replication

- [Ten-industry clean rerun](../experiments/clean_re_run/CLEAN_RE_RUN_REPORT.md), [paired intervals](../experiments/clean_re_run/final_tables.md), [10% cap](../experiments/industry10_cap10/CAP_COMPARISON.md), and [20%/30%/no-cap analysis](../experiments/industry10_cap_sensitivity/CAP_COMPARISON.md).
- [Seventeen-industry 10%–no-cap comparison](../experiments/industry17_cap10/CAP_COMPARISON.md), [20%-cap model report](../experiments/industry17_cap20/SEVENTEEN_INDUSTRY_REPORT.md), and [no-cap concentration](../experiments/industry17_no_cap/CONCENTRATION_SUMMARY.md).
- [10+3 cap comparison](../experiments/cross_asset_10plus3/CAP_COMPARISON.md), [17+3 cap comparison](../experiments/cross_asset_17plus3/CAP_COMPARISON.md), and [cross-asset data audit](../experiments/cross_asset_feasibility/DATA_SOURCES.md).
- [17+3 fixed-15%-cap SNR study](../experiments/cross_asset_17plus3_snr/SUMMARY.md) and its [full numeric results](../experiments/cross_asset_17plus3_snr/RESULTS.json).

**AI use.** ChatGPT assisted framing, methods and code review, chart/report assembly, and drafting. ChatGPT and Claude supported earlier outlines. The team is responsible for validating all sources, calculations, and claims before submission.
