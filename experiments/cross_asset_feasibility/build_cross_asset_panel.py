"""Build an exploratory three-asset return panel; no forecasting or optimization."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from bisect import bisect_right
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
EQUITY = HERE.parents[1] / "experiments/risk_forecast_final/data/industry_returns_through_2026_09.csv"
START, END = "2000-01-03", "2026-09-30"
RETRIEVED = "2026-12-04"
URL = {
    "cash": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS1&cosd=1999-12-30&coed=2026-09-30",
    "bond": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10&cosd=1999-12-30&coed=2026-09-30",
    "gold": "https://www.goldprice.com/gold-price-history.csv",
}
NAMES = ("cash_ret", "bond_ret", "gold_ret", "equity_equal_ret")


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def valid_series(path: Path, date_col: str, value_col: str,
                 exclude_weekends: bool = False) -> tuple[dict[str, float], dict]:
    raw = read_csv(path)
    out = {}
    blanks = []
    weekends = []
    for row in raw:
        day = row[date_col]
        if day in out:
            raise ValueError(f"Duplicate date in {path}: {day}")
        if exclude_weekends and date.fromisoformat(day).weekday() >= 5:
            weekends.append(day)
            continue
        cell = row[value_col].strip()
        if cell in ("", ".", "NaN"):
            blanks.append(day)
            continue
        value = float(cell)
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"Nonpositive or nonfinite {path}: {day}={cell}")
        out[day] = value
    keys = sorted(out)
    if keys != list(out):
        out = {day: out[day] for day in keys}
    return out, {"raw_rows": len(raw), "valid_rows": len(out),
                 "blank_or_missing_values": len(blanks),
                 "excluded_weekend_rows": len(weekends),
                 "raw_first_date": raw[0][date_col], "raw_last_date": raw[-1][date_col]}


def asof(series: dict[str, float], calendar: list[str]) -> tuple[list[float], list[str], list[str]]:
    keys = list(series)
    values, source_dates, missing = [], [], []
    for day in calendar:
        if day not in series:
            missing.append(day)
        position = bisect_right(keys, day) - 1
        if position < 0:
            raise ValueError(f"No historical observation on or before {day}")
        used = keys[position]
        if used > day:
            raise ValueError("Future observation used")
        values.append(series[used])
        source_dates.append(used)
    return values, source_dates, missing


def main() -> None:
    equity_rows = read_csv(EQUITY)
    calendar = [row["date"] for row in equity_rows]
    assert len(calendar) == len(set(calendar)) == 6726
    assert calendar == sorted(calendar) and (calendar[0], calendar[-1]) == (START, END)
    industries = [key for key in equity_rows[0] if key not in ("date", "RF")]
    assert len(industries) == 10

    y1, meta1 = valid_series(RAW / "DGS1.csv", "observation_date", "DGS1")
    y10, meta10 = valid_series(RAW / "DGS10.csv", "observation_date", "DGS10")
    gold, meta_gold = valid_series(RAW / "GOLDPRICE_XAUUSD.csv", "date",
                                   "close_usd_per_troy_oz", exclude_weekends=True)
    aligned = {}
    for name, series in (("cash", y1), ("bond", y10), ("gold", gold)):
        aligned[name] = asof(series, calendar)

    # The first equity date has no prior equity-calendar observation for a
    # gold price relative; drop it from all columns rather than invent a return.
    output = []
    for i in range(1, len(calendar)):
        day = calendar[i]
        old1, new1 = aligned["cash"][0][i-1], aligned["cash"][0][i]
        old10, new10 = aligned["bond"][0][i-1], aligned["bond"][0][i]
        oldgold, newgold = aligned["gold"][0][i-1], aligned["gold"][0][i]
        dy1 = (new1-old1)/100
        dy10 = (new10-old10)/100
        cash = (old1/100)/252 - dy1  # modified duration 1, negligible convexity
        bond = (old10/100)/252 - 8*dy10 + .5*80*dy10**2
        gold_return = newgold/oldgold - 1
        equity_equal = sum(float(equity_rows[i][a]) for a in industries)/10
        values = (cash, bond, gold_return, equity_equal)
        if not all(math.isfinite(x) for x in values):
            raise ValueError(f"Nonfinite return {day}")
        output.append({"date": day, "cash_ret": cash, "bond_ret": bond,
                       "gold_ret": gold_return, "equity_equal_ret": equity_equal})

    with (HERE / "cross_asset_returns.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("date", "cash_ret", "bond_ret", "gold_ret"))
        writer.writeheader()
        writer.writerows({key: row[key] for key in writer.fieldnames} for row in output)
    values = np.array([[row[name] for name in NAMES] for row in output], dtype=float)
    matrix = np.corrcoef(values, rowvar=False)
    if not np.all(np.isfinite(matrix)):
        raise ValueError("Invalid correlation matrix")
    pair3 = [float(matrix[i,j]) for i in range(3) for j in range(i+1,3)]
    pair4 = [float(matrix[i,j]) for i in range(4) for j in range(i+1,4)]

    def audit_asset(name, series, meta, source, series_id, construction, notes):
        _, dates_used, absent = aligned[name]
        runs = []
        current = 0
        for day, used in zip(calendar, dates_used):
            current = current + 1 if day != used else 0
            runs.append(current)
        return {"source": source, "source_url": URL[name], "series_id_or_ticker": series_id,
                "download_date": RETRIEVED, "method": construction,
                "raw_snapshot": f"raw/{'GOLDPRICE_XAUUSD' if name=='gold' else series_id}.csv",
                "raw_snapshot_sha256": sha(RAW / ("GOLDPRICE_XAUUSD.csv" if name=="gold" else f"{series_id}.csv")),
                "coverage": {"first_valid_date": next(iter(series)),
                             "last_valid_date": next(reversed(series)),
                             "original_equity_calendar_dates": len(calendar),
                             "direct_observations_on_equity_dates": len(calendar)-len(absent),
                             "missing_equity_dates": len(absent),
                             "forward_filled_return_dates": sum(day in absent for day in calendar[1:]),
                             "max_consecutive_forward_filled_equity_dates": max(runs),
                             "aligned_return_dates": len(output)},
                "missing_dates_on_equity_calendar": absent,
                "raw_quality": meta,
                "preprocessing_notes": notes}

    audit = {"study_range": {"start": START, "end": END},
             "created_date": RETRIEVED,
             "equity_source_file": str(EQUITY.resolve()),
             "equity_source_sha256": sha(EQUITY),
             "equity_calendar_dates": len(calendar),
             "matched_return_dates": len(output),
             "dropped_equity_dates": [calendar[0]],
             "calendar_alignment": "As-of last observation dated on or before each equity trading date; no future observation. Only the existing industry trading calendar is emitted. A missing yield holds the prior yield; a missing gold quote holds the prior price, so gold return is zero on that equity date and the next available quote captures the intervening move. Weekend gold rows are excluded before as-of alignment. The first equity date is dropped because there is no preceding equity-calendar price for the gold return.",
             "assets": {
               "cash": audit_asset("cash", y1, meta1,
                   "Federal Reserve Board H.15 via FRED", "DGS1", "yield_approximation",
                   "Daily 1-year constant-maturity yield in percent. r_t=(y_{t-1}/100)/252-1*((y_t-y_{t-1})/100). Approximate duration-1 return with carry; no convexity. Yield is not a directly observed bond return. The FRED value is carried forward only across missing equity-calendar dates. Direct full-window 1-year daily total-return/price series was not freely downloadable among the checked sources; SHY begins 2002 and covers 1-3 years rather than exactly one year."),
               "bond": audit_asset("bond", y10, meta10,
                   "Federal Reserve Board H.15 via FRED", "DGS10", "yield_approximation",
                   "Daily 10-year constant-maturity yield in percent. r_t=(y_{t-1}/100)/252-8*((y_t-y_{t-1})/100)+0.5*80*((y_t-y_{t-1})/100)^2. Approximate duration-8, convexity-80 return with carry. A constant-maturity yield is not a held bond price or directly observed total return. Direct full-window daily 10-year total-return/price series was not freely downloadable among checked sources; IEF begins 2002 and covers 7-10 years rather than exactly 10 years."),
               "gold": audit_asset("gold", gold, meta_gold,
                   "GoldPrice.com historical daily gold close; page credits LBMA fixes before 2015 and Metals.dev daily closes thereafter", "XAUUSD nominal USD per troy ounce", "price",
                   "Simple daily price return after as-of alignment to the industry calendar. Filtered 44 weekend rows from the downloaded snapshot before alignment; weekend data were not used. The vendor's pre/post-2015 source splice may introduce measurement differences. The price is indicative spot, not an ETF total return, and source publication time is not verified for same-day trading use.")},
             "rejected_gold_candidate": {"url": "https://crystalballmarkets.com/markets/data/xauusd-since-1999.csv",
                 "reason": "Rejected after quality check: many changing weekend prices despite its page describing business-day reference observations. Its downloaded file was not used in the panel."},
             "correlation": {"asset_order": list(NAMES), "matrix": matrix.tolist(),
                             "average_pairwise_new_assets": float(np.mean(pair3)),
                             "average_pairwise_all_four": float(np.mean(pair4))}}
    (HERE / "cross_asset_audit.json").write_text(json.dumps(audit, indent=2) + "\n")

    labels = ("Approx. 1Y Treasury", "Approx. 10Y Treasury", "Gold spot price", "Equal-weight 10 industries")
    lines = ["# Cross-asset daily correlation check", "",
             f"Matched observations: **{len(output):,}** ({output[0]['date']} through {output[-1]['date']}). "
             f"The source equity calendar has {len(calendar):,} dates; the first date is dropped to construct a gold price return. "
             "There are no further dropped equity dates. Missing observations are carried forward only as of earlier dates on that calendar; see `cross_asset_audit.json` for dates and counts. Treasury returns are approximations, not observed total returns.", "",
             "| Asset | " + " | ".join(labels) + " |",
             "|---|" + "---:|"*4]
    for label, row in zip(labels, matrix):
        lines.append("| " + label + " | " + " | ".join(f"{x:+.3f}" for x in row) + " |")
    lines += ["",
              f"Average pairwise correlation among the **three new assets**: **{np.mean(pair3):+.3f}**.",
              f"Average pairwise correlation among **all four series**: **{np.mean(pair4):+.3f}**.", "",
              "Correlations with equal-weight 10-industry returns: " +
              ", ".join(f"{label} **{matrix[i,3]:+.3f}**" for i,label in enumerate(labels[:3])) + ".", "",
              "These are same-date descriptive correlations over the matched sample. They do not establish hedging performance in a portfolio, and no optimization was run.", ""]
    (HERE / "cross_asset_correlation.md").write_text("\n".join(lines))

    sources = ["# Cross-asset data sources and construction", "",
       "Retrieved 2026-12-04. Raw source snapshots are in `raw/`; `cross_asset_audit.json` records their hashes and exact missing dates. The panel ends 2026-09-30 and is exploratory. No existing equity-only model, forecast, optimizer, or parameter was changed.", "",
       "| Asset | Chosen source | Construction | Why |", "|---|---|---|---|"]
    for asset, label, reason in (
        ("cash", "1-year Treasury yield, DGS1", "A full-window, freely downloadable daily 1-year total-return or price series was not found. SHY starts in 2002 and is a 1–3 year fund."),
        ("bond", "10-year Treasury yield, DGS10", "A full-window, freely downloadable daily 10-year total-return or price series was not found. IEF starts in 2002 and is a 7–10 year fund."),
        ("gold", "daily XAU/USD spot price", "The downloaded daily price covers the full study period. GoldPrice.com credits LBMA fixes before 2015 and Metals.dev daily closes afterward; this source splice is a limitation.")):
        method = audit["assets"][asset]["method"]
        sources.append(f"| {asset.capitalize()} | [{label}]({URL[asset]}) | {method} | {reason} |")
    sources += ["", "**Direct-series feasibility check.** [SHY and IEF](https://www.ishares.com/us/literature/brochure/ishares-product-list-en-us.pdf) launched on 2002-07-22. Public [Safe Rate Treasury total-return indices](https://saferate.com/treasury/indices) begin in 2008. Neither source supplies a direct daily Treasury return for the entire 2000–2026 window, so the two yield approximations are used throughout without mixing methods.", "",
                "**Approximation.** DGS1 and DGS10 are [Federal Reserve H.15 daily constant-maturity yields](https://fred.stlouisfed.org/series/DGS1), not prices. They are converted using the user's specified carry-duration-convexity formula with modified durations 1 and 8 and 10Y convexity 80. The approximation omits roll-down, coupon timing, changes in duration and convexity, and trading frictions. The asset named Cash is therefore a *1-year Treasury risk approximation*, not a risk-free cash account.", "",
                "**Gold quality.** [GoldPrice.com](https://www.goldprice.com/gold-price-history) supplies one price CSV; its stated underlying publisher changes around 2015. Forty-four weekend records in the study-window snapshot were excluded. An initial Crystal Ball Markets XAU/USD download was rejected because its prices changed on many weekends despite its business-day reference description. Neither gold source is an investable ETF return series.", "",
                "**Calendar rule.** Each source is aligned as of the most recent observation on or before an industry trading date. Only the industry trading calendar is emitted; no later value fills an earlier date. A missing gold quote produces a zero return until the next available quote captures the move. The first industry date is dropped because no preceding aligned equity-calendar gold price exists. See the audit for missing-date lists and counts.", ""]
    (HERE / "DATA_SOURCES.md").write_text("\n".join(sources))
    print(json.dumps({"matched_dates": len(output), "dropped_dates": [calendar[0]],
                      "missing_on_equity_dates": {name: len(aligned[name][2]) for name in aligned},
                      "average_pairwise_new_assets": float(np.mean(pair3)),
                      "equity_correlations": {name: float(matrix[i,3]) for i,name in enumerate(("cash","bond","gold"))}}, indent=2))


if __name__ == "__main__":
    main()
