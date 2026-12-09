# Cap and transaction-cost sensitivity

IEOR 242A · Team 5 · Yiyang Luo

At 10 basis points (bp) per unit of turnover, nominal Ridge achieved higher terminal wealth than the trailing-risk strategy in all 19 configurations that allowed different portfolio weights. In those same configurations, equal weighting achieved higher terminal wealth, while Ridge achieved lower five-day tail loss.

## Experiment

The exploratory backtest spans January 2015 through September 2026 and includes 590 five-day rebalances. The audit covers 21 universe–cap settings across four transaction-cost rates (0, 5, 10, and 25 bp), for 84 combinations and 514 policy rows.

| Asset universe | Per-asset caps |
|---|---|
| 10 industry portfolios | 10%, 15%, 20%, 30%, none |
| 17 industry portfolios | 1/17, 10%, 15%, 20%, 30%, none |
| 10 industries + 3 assets | 10%, 15%, 20%, 30%, none |
| 17 industries + 3 assets | 10%, 15%, 20%, 30%, none |

The core comparisons are equal weighting, nominal CVaR with trailing five-day risk, nominal CVaR with a Ridge risk forecast, and distributionally robust Ridge (DRO). Portfolios are long-only and fully invested. The 10% cap in the 10-industry universe and the 1/17 cap in the 17-industry universe force equal weights. The three additional assets are one-year and ten-year Treasury proxies and gold. Treasury returns are approximated from yields and durations.

## Results

**Ridge reduced trading across the cost grid.** Its mean L1 turnover was below the trailing-risk strategy in all 19 settings with flexible weights at every cost tested. Ridge led trailing risk on terminal wealth in 7 of 19 settings at 0 bp, 17 at 5 bp, and all 19 at both 10 and 25 bp. In the main 10-industry case at a 15% cap and 10 bp, Ridge reduced mean L1 turnover from 41.37% to 8.30% and increased terminal wealth from 2.869 to 3.685.

**The wealth–risk trade-off persisted across asset universes.**

| Universe at 15% cap and 10 bp | Equal-weight wealth | Ridge wealth | Equal-weight CVaR | Ridge CVaR |
|---|---:|---:|---:|---:|
| 10 industries | 3.761 | 3.685 | 6.18% | 5.71% |
| 17 industries | 3.844 | 3.528 | 6.70% | 5.71% |
| 10 industries + 3 assets | 3.247 | 2.362 | 4.75% | 3.29% |
| 17 industries + 3 assets | 3.506 | 2.337 | 5.70% | 3.17% |

In the 17+3 universe at 10 bp, removing the 15% cap reduced Ridge CVaR from 3.17% to 0.74% and terminal wealth from 2.337 to 1.200. The one-year Treasury proxy averaged 93.1% of the uncapped portfolio.

**DRO results varied by setting.** At 10 bp, DRO Ridge achieved higher terminal wealth than nominal Ridge in 8 settings, lower wealth in 6, and tied in 7. The ties include both forced equal-weight settings and all five 17+3 caps, where the selected DRO radius was zero. In the main 10-industry case, the paired 95% interval for the nominal-minus-DRO wealth difference was [−0.010, +0.099].

## Audit and reproduction

- [Team5_Cap_Cost_Rerun_Audit.csv](Team5_Cap_Cost_Rerun_Audit.csv) contains the rerun metrics. Columns prefixed with `prior_` contain the saved reference, and `delta_` columns contain the rerun minus that reference.
- Terminal wealth starts at 1. CVaR measures the mean loss in the worst 5% of realized five-day net outcomes. L1 turnover is the sum of absolute weight changes from the pre-trade portfolio. The CSV stores CVaR and turnover as decimals.
- See `FROZEN_SETTINGS_AND_RUN.md` in the project root for the frozen inputs, parameters, and commands. The main paired intervals are in `experiments/clean_re_run/final_tables.md`. The concentration results are in `experiments/cross_asset_17plus3/CAP_COMPARISON.md`.

Across 514 policy rows, the maximum absolute differences from the saved results were 1.26 × 10⁻¹⁰ in terminal wealth, 4.46 × 10⁻¹³ in CVaR, and 3.12 × 10⁻¹¹ in turnover. All configurations reuse the same historical evaluation period. The win counts describe sensitivity across settings on that shared path.
