# Forecast-noise proposal: feasibility check (December 3, 2026)

## What was checked

The submitted proposal asks whether five-day industry-return forecast quality improves long-only portfolio decisions, and whether Wasserstein DRO helps under tail-risk and cost assumptions. Its original four predictors and 2015–2025 test settings remain the reference analysis. This check did not read or modify test predictions, test policies, or the frozen configuration.

The externally supplied suggestion contains useful hypotheses but overstates the transferability of the cited evidence. A 2017 study of **corn futures forward curves** found benefits from wavelet-thresholding finest-scale coefficients before state-space estimation; it is not evidence that the same preprocessing improves five-day industry returns ([Power et al.](https://doi.org/10.1016/j.econmod.2017.03.032)). A recent study of **monthly aggregate equity volatility** reports gains from a sophisticated forecast-selection and shrinkage procedure, but its target, frequencies, and predictors differ from ours ([Nonejad](https://doi.org/10.1515/snde-2025-0168)). The purported 2026 comparison establishing Kalman filtering as best among several price denoisers was not identifiable from the supplied description and should not be used as a project claim without a full citation. Even if located, a comparison on another target would not establish a gain here.

## Reproducible validation-only check

`src/forecast_combination_validation.py` aligns the four saved 2010–2014 validation prediction files by decision, execution, exit, and industry, checks matching realized targets, and scores four fixed blends. The scores below are decimal five-day-return errors; e.g., 0.018140 is 1.8140 percentage points.

| Forecast | Validation MAE | Validation RMSE |
| --- | ---: | ---: |
| Rolling mean | 0.01814040 | 0.02470850 |
| Ridge | 0.01809599 | 0.02468344 |
| Random forest | 0.01824439 | 0.02494015 |
| Small neural network | 0.01809901 | 0.02467627 |
| 50% mean + 50% ridge | 0.01810677 | 0.02468303 |
| 50% mean + 50% neural network | 0.01811128 | 0.02468251 |
| Equal four-model blend | **0.01809441** | **0.02465994** |
| 75% mean + 25% equally split among others | 0.01811805 | 0.02468046 |

The four-model blend's MAE improvement over the mean is 0.000046 in decimal returns, or **0.0046 percentage points** and about **0.25% of the baseline MAE**. A descriptive paired moving-block bootstrap over decision dates gives a 95% interval of **[-0.0000144, 0.0001078]** for that MAE improvement. It includes zero and does not account for searching over blends. More importantly, the ridge, forest, and neural-network configurations were originally chosen with the full 2010–2014 validation outcomes. Scoring blends on the same years is **not an independent out-of-sample test**. The split-period scores in `forecast_combination_validation.json` are diagnostics, not a cure for this selection reuse.

Four-model disagreement on a date was higher when rolling-mean absolute errors were higher in the validation sample: the lowest and highest disagreement quartiles had mean absolute errors 0.0139 and 0.0268 respectively. This is a descriptive association. Both disagreement and errors may increase with volatility; disagreement is not independently validated as a forecast-error estimator, and it is not automatically a Wasserstein radius.

## Exploratory check on the already-inspected test period

For practical feasibility, `src/forecast_combination_exploratory_test.py` read the four **existing** frozen 2015–2025 test prediction files and applied the same equal-four arithmetic blend. It did not refit a model, change a setting, or overwrite the original predictions or decisions. Because this period was already examined in earlier project work, this is a post-hoc **exploratory** comparison, not a fresh confirmatory test.

| Forecast | Test MAE | Test RMSE |
| --- | ---: | ---: |
| Rolling mean | **0.02081401** | **0.03097162** |
| Equal four-model blend | 0.02086942 | 0.03110041 |

The blend's MAE is **0.00554 percentage points worse** than the rolling mean. A paired 20-decision-date block interval for MAE improvement is **[-0.000163, 0.000057]** in decimal returns, spanning both deterioration and improvement. Annual differences change sign. Thus, even the most promising simple validation blend does **not** meet the user's goal of better observed test accuracy in this run. See `reports/forecast_combination_exploratory_test.json` for every year's score.

## A simpler signal-shrinkage check

`src/pooled_mean_shrinkage.py` uses the ten saved, causally fitted rolling industry means. On each decision date it predicts `alpha * own industry mean + (1-alpha) * average of ten industry means`. It chooses alpha from `{0, 0.25, 0.5, 0.75, 1}` by 2010–2014 validation MAE and then scores that fixed choice on the existing 2015–2025 predictions. The validation minimum was **alpha = 0**, complete pooling. This says the validation sample did not reward historical industry-specific mean differences.

| Forecast | Validation MAE | Exploratory test MAE | Exploratory test RMSE |
| --- | ---: | ---: | ---: |
| Original industry rolling mean | 0.01814040 | 0.02081401 | 0.03097162 |
| Validation-selected pooled mean | **0.01813098** | **0.02080606** | **0.03095336** |

The pooled mean has a **tiny** test MAE improvement: 0.00000795 in decimal returns, or **0.000795 percentage points**. The descriptive paired 20-date-block 95% interval for its MAE improvement is **[-0.0000196, 0.0000376]**, including zero. This is a plausible noise-reduction model and it meets the literal point-estimate direction, but it does **not establish a reliable forecasting improvement**. Since all ten forecasts become identical on a given date, a downstream portfolio may be driven by the residual distribution, risk penalty, and costs rather than predicted industry returns. That mechanism should be explicit. The already-inspected test period makes this an exploratory result. Details are in `reports/pooled_mean_shrinkage.json`.

## Recommended research design

1. **Forecasting extension:** Keep the original four predictors. The pooled historical mean is a transparent fifth, exploratory forecast to compare with them. The fixed four-model blend did not help test accuracy. If feature filtering is attempted, use one causal, one-sided filter on a lagged signal and fit its parameters using past data only. A full-sample Kalman smoother or wavelet transform can use future observations; avoid it. The existing 5/20/60-day momentum and volatility features are already smoothed summaries, so extra filtering may remove useful changes. Treat wavelets as optional rather than a dependency.
2. **Evaluation:** To claim a new predictor improves out-of-sample accuracy, run a fresh nested walk-forward experiment in an unexamined period or obtain later data. The 2015–2025 test has already been inspected; a new blend applied there is a post-hoc exploratory result. Report MAE and RMSE, paired date-block intervals, and performance by date regime. A tiny pooled-MAE gain is not enough by itself to claim a better model.
3. **Decision extension:** Hold each date, asset universe, execution convention, cost, risk coefficient, and residual-bank construction fixed. Factorially compare original forecast + nominal, blended forecast + nominal, original forecast + DRO, and blended forecast + DRO, alongside equal weight and the existing cap/turnover controls. Compare forecast error, weight response, turnover, realized net utility, tail risk, and drawdown. This connects the extension directly to the proposal's forecast-to-decision question.
4. **Radius rule:** A disagreement-scaled radius can be examined as a *heuristic* after validating that disagreement predicts subsequent error conditional on volatility. Under the current unrestricted-support Euclidean Wasserstein formulation, the radius adds a coefficient on the L2 norm of weights. It therefore mainly changes diversification, and must be compared with a direct concentration constraint. The validation-selected base radius is **zero**, so multiplying it by any disagreement signal still gives zero. A new positive base radius would require a new validation rule, and any resulting test comparison would be exploratory given prior test inspection.

## Decision

The most feasible near-term extension is to use the pooled historical mean as a deliberately simple noise-reduction comparator in a matched decision study. It has a marginally better observed test MAE but no reliable evidence of superior accuracy, and no cross-industry mean differentiation. Feature denoising is lower priority. Neither a meaningful accuracy gain nor a DRO advantage can be promised. A valuable final finding could be that the tiny forecasting gain does not matter for decisions, while direct allocation controls handle forecast noise more transparently.
