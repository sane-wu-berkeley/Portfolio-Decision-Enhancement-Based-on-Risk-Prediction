# Concentration of saved no-cap portfolio weights

This is a descriptive analysis of the saved `combined_2015_2026_decisions.csv` weight vectors. No forecasts, optimization, or backtests were rerun. The file contains 590 matched rebalance dates from 2015-01-02 through 2026-09-01 for each policy. The 2026 segment is a short check.

Active means weight **strictly greater than 1%**. HHI is the sum of squared weights; effective assets equal 1/HHI. Percentiles use the standard linear quantile interpolation across dates.

## Distribution across rebalance dates

| Policy | Metric | Mean | Median | 10th percentile | 90th percentile |
|---|---|---:|---:|---:|---:|
| nominal_ridge | Active industries (>1%) | 4.91 | 5.00 | 3.00 | 8.00 |
| nominal_ridge | Maximum single-industry weight | 45.92% | 45.58% | 31.35% | 61.80% |
| nominal_ridge | HHI | 0.3412 | 0.3246 | 0.2044 | 0.5005 |
| nominal_ridge | Effective number of assets | 3.23 | 3.08 | 2.00 | 4.89 |
| nominal_ridge | Sum of top-3 weights | 87.05% | 89.49% | 69.70% | 100.00% |
| dro_ridge | Active industries (>1%) | 5.71 | 5.00 | 4.00 | 8.00 |
| dro_ridge | Maximum single-industry weight | 40.94% | 40.00% | 28.56% | 56.44% |
| dro_ridge | HHI | 0.2939 | 0.2792 | 0.1836 | 0.4317 |
| dro_ridge | Effective number of assets | 3.76 | 3.58 | 2.32 | 5.45 |
| dro_ridge | Sum of top-3 weights | 81.56% | 82.99% | 64.43% | 97.62% |
| equal | Active industries (>1%) | 17.00 | 17.00 | 17.00 | 17.00 |
| equal | Maximum single-industry weight | 5.88% | 5.88% | 5.88% | 5.88% |
| equal | HHI | 0.0588 | 0.0588 | 0.0588 | 0.0588 |
| equal | Effective number of assets | 17.00 | 17.00 | 17.00 | 17.00 |
| equal | Sum of top-3 weights | 17.65% | 17.65% | 17.65% | 17.65% |

## Concentration frequency

| Policy | Max >30% | Max >50% | Max >70% | Fewer than 3 active |
|---|---:|---:|---:|---:|
| nominal_ridge | 93.73% (553/590) | 35.08% (207/590) | 3.05% (18/590) | 6.44% (38/590) |
| dro_ridge | 83.22% (491/590) | 20.17% (119/590) | 0.34% (2/590) | 3.56% (21/590) |
| equal | 0.00% (0/590) | 0.00% (0/590) | 0.00% (0/590) | 0.00% (0/590) |

## Example nominal Ridge weight vectors

The examples are the observed dates at the 10th, 50th, and 90th ranks of nominal Ridge HHI, representing low, median, and high concentration. Values are target weights at the rebalance.

| Industry | Low: 2026-04-28 | Median: 2015-05-20 | High: 2022-02-17 |
|---|---:|---:|---:|
| Food | 31.33% | 10.02% | 0.00% |
| Mines | 0.00% | 0.00% | 0.00% |
| Oil | 0.00% | 0.00% | 0.00% |
| Clths | 5.23% | 3.53% | 0.00% |
| Durbl | 0.00% | 0.00% | 0.00% |
| Chems | 0.00% | 0.00% | 0.00% |
| Cnsum | 2.48% | 0.00% | 48.49% |
| Cnstr | 0.00% | 0.00% | 0.00% |
| Steel | 0.00% | 0.00% | 0.00% |
| FabPr | 8.01% | 1.03% | 0.00% |
| Machn | 12.06% | 1.19% | 0.00% |
| Cars | 1.90% | 9.83% | 0.00% |
| Trans | 0.00% | 0.00% | 0.00% |
| Utils | 24.78% | 3.57% | 51.51% |
| Rtail | 14.20% | 51.39% | 0.00% |
| Finan | 0.00% | 19.44% | 0.00% |
| Other | 0.00% | 0.00% | 0.00% |

| Example | Active | Largest weight | HHI | Effective assets | Top-3 sum |
|---|---:|---:|---:|---:|---:|
| Low (2026-04-28) | 8 | 31.33% | 0.2044 | 4.89 | 70.32% |
| Median (2015-05-20) | 8 | 51.39% | 0.3244 | 3.08 | 80.85% |
| High (2022-02-17) | 2 | 51.51% | 0.5005 | 2.00 | 100.00% |

The full per-date metrics for the three policies are in `concentration_metrics.csv`.
