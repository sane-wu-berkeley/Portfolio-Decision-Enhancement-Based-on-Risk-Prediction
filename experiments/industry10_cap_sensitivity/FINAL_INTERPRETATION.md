# Interpretation of the 10-industry cap sensitivity

The three tests use identical saved forecasts, dates, assets, risk settings, and costs. They change only the single-industry portfolio cap. All portfolios are long-only and fully invested. The original 15%-cap backtest was reproduced exactly before running these sensitivities.

At the default 10 bp cost, terminal wealth for **nominal Ridge** is **3.531** with a 20% cap, **2.810** with a 30% cap, and **2.797** without a cap. For **DRO Ridge**, the corresponding figures are **3.493**, **2.845**, and **2.723**. Equal weights reach **3.761** under every setting. In the paired 12-decision block bootstrap, the 30%-minus-20% wealth intervals for nominal Ridge and DRO Ridge are below zero. The no-cap-minus-20% wealth intervals include zero.

The observed nominal Ridge CVaR falls from **5.648%** at 20% to **5.566%** at 30% and **5.425%** without a cap. The paired CVaR intervals for these cap changes include zero. Mean nominal Ridge turnover and concentration rise as the cap loosens: its mean largest industry weight is **20.00%**, **29.79%**, and **47.29%** across the three settings; without a cap, the largest industry exceeds 50% on **36.95%** of rebalance dates.

These are exploratory sensitivity results. The DRO radius was selected under the original 15% cap and held fixed; no new hyperparameter selection was performed. The later-period outcomes were already inspected in earlier project work. See [CAP_COMPARISON.md](CAP_COMPARISON.md) for all policies, separate calendar slices, paired intervals, costs, and concentration.
