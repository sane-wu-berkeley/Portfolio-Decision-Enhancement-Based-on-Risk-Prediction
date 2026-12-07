# Cross-asset daily correlation check

Matched observations: **6,725** (2000-01-04 through 2026-09-30). The source equity calendar has 6,726 dates; the first date is dropped to construct a gold price return. There are no further dropped equity dates. Missing observations are carried forward only as of earlier dates on that calendar; see `cross_asset_audit.json` for dates and counts. Treasury returns are approximations, not observed total returns.

| Asset | Approx. 1Y Treasury | Approx. 10Y Treasury | Gold spot price | Equal-weight 10 industries |
|---|---:|---:|---:|---:|
| Approx. 1Y Treasury | +1.000 | +0.562 | +0.129 | -0.197 |
| Approx. 10Y Treasury | +0.562 | +1.000 | +0.113 | -0.279 |
| Gold spot price | +0.129 | +0.113 | +1.000 | +0.015 |
| Equal-weight 10 industries | -0.197 | -0.279 | +0.015 | +1.000 |

Average pairwise correlation among the **three new assets**: **+0.268**.
Average pairwise correlation among **all four series**: **+0.057**.

Correlations with equal-weight 10-industry returns: Approx. 1Y Treasury **-0.197**, Approx. 10Y Treasury **-0.279**, Gold spot price **+0.015**.

These are same-date descriptive correlations over the matched sample. They do not establish hedging performance in a portfolio, and no optimization was run.
