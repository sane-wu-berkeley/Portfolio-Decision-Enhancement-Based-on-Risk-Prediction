# Final interpretation: 13-asset cross-asset experiment

## Forecasting

The 2015–September 2026 pooled next-five-day RMS-volatility MAE falls from 0.404% for the trailing-5d baseline to 0.318% for Ridge. Its paired MAE difference is -0.085 [-0.101, -0.066] percentage points. Industry-only and new-asset metrics are separate in `CAP_COMPARISON.md`; the three lower-volatility new assets should not be allowed to conceal industry forecasting errors.

## Portfolio decisions

At 10 bp, the equal-weight policy ends with wealth 3.247. Under a 20% single-asset cap, nominal Ridge ends at 2.011 with observed five-day CVaR 2.755%. Looser caps reduce observed CVaR but move weight toward the approximate one-year Treasury: no-cap nominal Ridge averages 93.1% there. This is a risk-return allocation tradeoff, not a forecast-accuracy finding.

## DRO and group limits

The validation-selected DRO radius is 0.001. This is the upper endpoint of the prespecified grid. DRO Ridge has higher wealth point estimates than nominal Ridge under the five caps, but each paired 95% wealth interval includes zero.

At a 10% single-asset cap, the separate requested 40% K-means group limit needed relaxation on 434/590 decisions. The actual maximum effective group limit was 80.0%. These are variable-group-cap results. The single-asset limit itself held on every saved portfolio.

## Interpretation limits

The 1-year and 10-year Treasury return series are duration-based yield approximations, and Cash1Y is not a risk-free cash account. The gold price source changes around 2015. Industry portfolios are research constructs; costs are assumptions. The 2015–2026 period and cap grid have been inspected, so these are exploratory results. The short 2026 slice has only 37 decisions. Paired bootstrap intervals condition on saved policy paths and do not account for model selection or data-source error. No result establishes live investable performance.

See `CAP_COMPARISON.md`, `CVaR_SENSITIVITY.md`, `RESULTS.json`, and `../cross_asset_feasibility/DATA_SOURCES.md`.
