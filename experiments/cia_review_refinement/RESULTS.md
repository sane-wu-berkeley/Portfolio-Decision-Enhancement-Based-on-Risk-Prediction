# Cia review: saved-result subgroup checks

All results are exploratory because 2015--2026 was previously inspected. Only saved forecasts are read; no model, penalty, or policy is refitted. MAE and differences are percentage points of daily RMS risk. The VIX split uses the median of 2010--2014 available daily closes, chosen without later outcomes. A high-VIX date is at or above that threshold. VIX is a state observable at the decision close, not a causal treatment.

## Industry-level performance (equity-only runs)

| universe | industry | n | trailing_mae_pct | ridge_mae_pct | improvement_pct |
|---|---|---|---|---|---|
| 10 | Durbl | 2947 | 0.849 | 0.675 | 20.438 |
| 10 | Enrgy | 2947 | 0.614 | 0.508 | 17.342 |
| 10 | HiTec | 2947 | 0.493 | 0.394 | 20.153 |
| 10 | Hlth | 2947 | 0.368 | 0.295 | 19.845 |
| 10 | Manuf | 2947 | 0.424 | 0.327 | 22.918 |
| 10 | NoDur | 2947 | 0.329 | 0.257 | 22.076 |
| 10 | Other | 2947 | 0.444 | 0.346 | 22.092 |
| 10 | Shops | 2947 | 0.410 | 0.315 | 23.205 |
| 10 | Telcm | 2947 | 0.398 | 0.316 | 20.543 |
| 10 | Utils | 2947 | 0.380 | 0.314 | 17.261 |
| 17 | Cars | 2947 | 0.789 | 0.614 | 22.203 |
| 17 | Chems | 2947 | 0.522 | 0.390 | 25.331 |
| 17 | Clths | 2947 | 0.605 | 0.455 | 24.820 |
| 17 | Cnstr | 2947 | 0.506 | 0.389 | 23.196 |
| 17 | Cnsum | 2947 | 0.341 | 0.270 | 20.886 |
| 17 | Durbl | 2947 | 0.497 | 0.366 | 26.261 |
| 17 | FabPr | 2947 | 0.515 | 0.392 | 23.903 |
| 17 | Finan | 2947 | 0.492 | 0.376 | 23.704 |
| 17 | Food | 2947 | 0.340 | 0.261 | 23.278 |
| 17 | Machn | 2947 | 0.570 | 0.446 | 21.784 |
| 17 | Mines | 2947 | 0.632 | 0.487 | 22.869 |
| 17 | Oil | 2947 | 0.620 | 0.494 | 20.454 |
| 17 | Other | 2947 | 0.400 | 0.311 | 22.314 |
| 17 | Rtail | 2947 | 0.460 | 0.345 | 24.937 |
| 17 | Steel | 2947 | 0.787 | 0.594 | 24.517 |
| 17 | Trans | 2947 | 0.462 | 0.347 | 24.754 |
| 17 | Utils | 2947 | 0.380 | 0.306 | 19.357 |

## Decision-date VIX state

| universe | vix_state | n_dates | trailing_mae_pct | ridge_mae_pct | improvement_pct |
|---|---|---|---|---|---|
| 10 | low | 1539 | 0.367 | 0.281 | 23.504 |
| 10 | high | 1408 | 0.584 | 0.477 | 18.343 |
| 17 | low | 1539 | 0.418 | 0.313 | 25.063 |
| 17 | high | 1408 | 0.641 | 0.500 | 22.006 |
| 10+3 | low | 1539 | 0.319 | 0.245 | 23.335 |
| 10+3 | high | 1408 | 0.496 | 0.399 | 19.585 |
| 17+3 | low | 1539 | 0.379 | 0.284 | 24.976 |
| 17+3 | high | 1408 | 0.576 | 0.452 | 21.472 |

The following conditional portfolio outcomes use the saved 10-industry, 15%-cap, 10-bp decision paths. Group membership is set from VIX at the decision close. Tail estimates have fewer observations than the full test and are descriptive; these rows are not separate cumulative-wealth backtests.

| policy | vix_state | n_decisions | mean_turnover_l1 | cvar95_net_loss_pct |
|---|---|---|---|---|
| equal | low | 307 | 0.012 | 4.534 |
| equal | high | 283 | 0.017 | 7.112 |
| nominal_trailing | low | 307 | 0.440 | 4.133 |
| nominal_trailing | high | 283 | 0.385 | 6.797 |
| nominal_ridge | low | 307 | 0.069 | 3.986 |
| nominal_ridge | high | 283 | 0.098 | 6.654 |

## Matched equity assets versus mixed universes

| comparison | source | n | trailing_mae_pct | ridge_mae_pct |
|---|---|---|---|---|
| 10 vs 10+3 | 10 | 29470 | 0.471 | 0.375 |
| 10 vs 10+3 | 10+3 equity | 29470 | 0.471 | 0.371 |
| 10 vs 10+3 | 10+3 added | 8841 | 0.180 | 0.144 |
| 17 vs 17+3 | 17 | 50099 | 0.524 | 0.402 |
| 17 vs 17+3 | 17+3 equity | 50099 | 0.524 | 0.403 |
| 17 vs 17+3 | 17+3 added | 8841 | 0.180 | 0.144 |

The matched equity rows use identical industry/date keys, but the equity-only and mixed-universe Ridge models were fitted separately. A difference is descriptive; it does not identify a causal benefit of adding assets. The added-asset MAE is reported separately. Portfolio diversification effects must be evaluated from matched decisions, not inferred from pooled forecast MAE.
