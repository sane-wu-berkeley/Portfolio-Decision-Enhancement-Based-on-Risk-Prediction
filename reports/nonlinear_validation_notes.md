# Random forest and neural network: validation run

## What was built

`src/nonlinear_validation.py` trains a separate model per industry at the same **60 monthly refit dates** used by the rolling mean and ridge. It reads the prepared modeling panel and writes selected forecasts to `data/processed/random_forest_validation_predictions.csv` and `data/processed/mlp_validation_predictions.csv`. Candidate settings, pooled and per-industry metrics, convergence counts, library versions, and selected settings are in `reports/nonlinear_validation_metrics.json`.

The models use the same eight trailing momentum, volatility, and cross-industry features as ridge. Each candidate produces **12,520 forecasts on 1,252 validation decision dates**. All four models' saved predictions have exactly matching `(decision_date, industry, execution_date, exit_date)` keys.

## Model choices and validation scores

The random forest uses 40 trees, a fixed random seed, and no feature scaling. The limited grid compares a shallow forest (maximum depth 5, minimum leaf size 20) with a moderately flexible forest (depth 8, leaf size 10). The shallow forest wins by pooled validation MAE.

The neural network uses one hidden layer of eight tanh units and the L-BFGS solver. For each refit and industry, it standardizes features and scales the target using **only eligible training rows**. Forecasts are converted back to decimal-return units before evaluation. The two final candidate penalties are 10 and 100; the penalty of 100 wins by validation MAE. The random internal early-stopping split is disabled, and the seed is fixed. An initial 120-iteration run produced widespread convergence warnings, so the final run raised the cap to 800 and used stronger regularization. **Neither final candidate produced a convergence warning in any of its 600 fits.** The complete change is documented here because it was made after examining validation behavior, before any test scoring.

| Selected model | Five-day return MAE | RMSE |
| --- | ---: | ---: |
| Rolling mean | 0.0181404 | 0.0247085 |
| Ridge, alpha 1 | 0.0180960 | 0.0246834 |
| Random forest, shallow | 0.0182444 | 0.0249401 |
| Neural network, alpha 100 | 0.0180990 | 0.0246763 |

These are decimal-return errors, equivalent to multiplying each by 100 for percentage-point errors. Ridge has the smallest MAE by a tiny amount; the neural network has the smallest RMSE by a tiny amount. The forest is worse than the rolling mean on both pooled metrics. The selected neural network is heavily regularized and its forecasts are close to the historical mean; this run does not show a clear nonlinear forecasting benefit. Overlapping dates and correlated industries mean these counts are not independent observations. Model selection used these validation outcomes, so only the untouched 2015–2025 test period can assess whether the ranking generalizes. Forecast error alone is not the project's portfolio objective.

## Date problems and decisions

1. **Model fitting must wait for completed five-day outcomes.** At each monthly refit, training rows satisfy `exit_date <= refit_date`, not merely `decision_date < refit_date`. A decision from the previous week can still have an unknown five-day target.
2. **Trading days are irregular.** Entry and exit follow the ordered source trading dates. The five-day target is the compounded return from `t+2` through `t+6` after next-close entry at `t+1`, rather than five calendar days after the decision.
3. **The first refit of a month need not be the first calendar day.** Both models use the first eligible validation decision close of each month: January 2010 begins on **2010-01-04**. Predictions within a month share that month's fitted model.
4. **Five calendar years contain varying numbers of usable rows.** Holidays, leap years, incomplete five-day outcomes, and purged boundary rows make the completed training count vary from **1,246 to 1,252 per industry**. The same five-calendar-year helper and row filter used by the first two models are reused here.
5. **Randomly splitting overlapping observations would break the chronology.** The neural network's internal random early-stopping validation is disabled. Both model families are selected using only the chronological 2010–2014 validation predictions.
6. **The validation/test boundary is purged.** The last eligible validation decision is **2014-12-22**. No 2015–2025 test outcome is fitted or scored by this script.

## Checks and reproduction

An independent audit verified all four models' prediction keys and actual returns, 60 refit dates, 12,520 unique forecasts per model, date ordering, pooled MAE/RMSE, and selected February 2012 refits for both nonlinear models. Sampled saved predictions were reproduced from their eligible training rows. The final MLP run recorded zero convergence warnings.

From the project root: create a virtual environment with `python3 -m venv .venv`, install `requirements.lock.txt`, then run `.venv/bin/python src/nonlinear_validation.py`. The lock file records the versions used for these results.
