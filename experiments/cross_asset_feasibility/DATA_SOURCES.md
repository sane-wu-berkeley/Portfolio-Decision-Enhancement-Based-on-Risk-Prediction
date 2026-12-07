# Cross-asset data sources and construction

Retrieved 2026-12-04. Raw source snapshots are in `raw/`; `cross_asset_audit.json` records their hashes and exact missing dates. The panel ends 2026-09-30 and is exploratory. No existing equity-only model, forecast, optimizer, or parameter was changed.

| Asset | Chosen source | Construction | Why |
|---|---|---|---|
| Cash | [1-year Treasury yield, DGS1](https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS1&cosd=1999-12-30&coed=2026-09-30) | yield_approximation | A full-window, freely downloadable daily 1-year total-return or price series was not found. SHY starts in 2002 and is a 1–3 year fund. |
| Bond | [10-year Treasury yield, DGS10](https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10&cosd=1999-12-30&coed=2026-09-30) | yield_approximation | A full-window, freely downloadable daily 10-year total-return or price series was not found. IEF starts in 2002 and is a 7–10 year fund. |
| Gold | [daily XAU/USD spot price](https://www.goldprice.com/gold-price-history.csv) | price | The downloaded daily price covers the full study period. GoldPrice.com credits LBMA fixes before 2015 and Metals.dev daily closes afterward; this source splice is a limitation. |

**Direct-series feasibility check.** [SHY and IEF](https://www.ishares.com/us/literature/brochure/ishares-product-list-en-us.pdf) launched on 2002-07-22. Public [Safe Rate Treasury total-return indices](https://saferate.com/treasury/indices) begin in 2008. Neither source supplies a direct daily Treasury return for the entire 2000–2026 window, so the two yield approximations are used throughout without mixing methods.

**Approximation.** DGS1 and DGS10 are [Federal Reserve H.15 daily constant-maturity yields](https://fred.stlouisfed.org/series/DGS1), not prices. They are converted using the user's specified carry-duration-convexity formula with modified durations 1 and 8 and 10Y convexity 80. The approximation omits roll-down, coupon timing, changes in duration and convexity, and trading frictions. The asset named Cash is therefore a *1-year Treasury risk approximation*, not a risk-free cash account.

**Gold quality.** [GoldPrice.com](https://www.goldprice.com/gold-price-history) supplies one price CSV; its stated underlying publisher changes around 2015. Forty-four weekend records in the study-window snapshot were excluded. An initial Crystal Ball Markets XAU/USD download was rejected because its prices changed on many weekends despite its business-day reference description. Neither gold source is an investable ETF return series.

**Calendar rule.** Each source is aligned as of the most recent observation on or before an industry trading date. Only the industry trading calendar is emitted; no later value fills an earlier date. A missing gold quote produces a zero return until the next available quote captures the move. The first industry date is dropped because no preceding aligned equity-calendar gold price exists. See the audit for missing-date lists and counts.
