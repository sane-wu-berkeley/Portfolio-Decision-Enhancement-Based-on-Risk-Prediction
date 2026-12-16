# External S&P 500 total-return benchmark

`sp500tr_daily.csv` is a frozen daily-close snapshot of Yahoo Finance's
[`^SP500TR` series](https://finance.yahoo.com/quote/%5ESP500TR/history/), downloaded
December 11, 2026 by `prototype/fetch_sp500tr.py`. It covers December 1, 2014
through September 30, 2026. The saved columns are `date` and `index_level`.
The [index provider's explanation](https://www.spglobal.com/spdji/en/research-insights/index-literacy/methodology-matters/)
distinguishes total return, which includes reinvested dividends, from the
price-only S&P 500 index. Yahoo Finance is the distributor of this snapshot;
it is not a live feed in the prototype.

The dashboard aligns each saved portfolio interval to the same execution and
exit closes. The reference return is
`index_level[exit_date] / index_level[execution_date] - 1`; its wealth starts
at 1 at the first execution date of the selected window. All 12 combinations
of four asset universes and three backtest windows have complete index levels
on every saved execution and exit date, and their intervals are continuous.

This is an **external buy-and-hold index reference**, not a portfolio policy
over the project's 10, 17, 13, or 20 assets. It is gross of investment fees,
taxes, and trading costs. The project's saved policies include the assumed
trading costs and may have different exposures, so comparisons are descriptive.
The S&P 500 series is not used to fit models, select parameters, construct
return scenarios, or optimize weights. The original equal-weight policy
remains the primary matched baseline.

To refresh the snapshot, run `.venv/bin/python prototype/fetch_sp500tr.py`
from the project root, then rerun the prototype consistency check. Refreshing
changes only this external historical reference.
