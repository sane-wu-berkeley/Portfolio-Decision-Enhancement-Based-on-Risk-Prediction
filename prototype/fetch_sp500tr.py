"""Freeze daily S&P 500 total-return index levels for the external benchmark.

Run from the project root: .venv/bin/python prototype/fetch_sp500tr.py
This script never changes the saved forecasts or portfolio decisions.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
OUT = HERE / "benchmarks" / "sp500tr_daily.csv"
START = int(datetime(2014, 12, 1, tzinfo=timezone.utc).timestamp())
END = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp())
SYMBOL = "^SP500TR"
URL = (f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(SYMBOL)}"
       f"?period1={START}&period2={END}&interval=1d")


def main() -> None:
    request = Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=30) as response:
        chart = json.load(response)["chart"]
    if chart["error"] is not None or not chart["result"]:
        raise RuntimeError(f"Yahoo Finance did not return {SYMBOL}: {chart['error']}")
    result = chart["result"][0]
    if result["meta"]["symbol"] != SYMBOL:
        raise ValueError("Unexpected benchmark symbol")
    closes = result["indicators"]["quote"][0]["close"]
    rows = []
    for timestamp, level in zip(result["timestamp"], closes):
        if level is None or level <= 0:
            continue
        day = datetime.fromtimestamp(timestamp, timezone.utc).date().isoformat()
        rows.append((day, float(level)))
    rows.sort()
    if len(rows) != len({day for day, _ in rows}):
        raise ValueError("Duplicate S&P 500 TR dates")
    if rows[0][0] > "2015-01-05" or rows[-1][0] < "2026-09-30":
        raise ValueError("S&P 500 TR coverage does not span the evaluation period")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("date", "index_level"))
        writer.writerows((day, f"{level:.8f}") for day, level in rows)
    print(f"Saved {len(rows)} {SYMBOL} closes: {rows[0][0]} to {rows[-1][0]} -> {OUT}")


if __name__ == "__main__":
    main()
