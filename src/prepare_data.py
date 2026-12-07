"""Audit the frozen French archives and build a leakage-aware modeling panel.

Run from any directory: python3 /path/to/Team5_Portfolio_Project/src/prepare_data.py
Uses only the Python standard library.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
import zipfile
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
INDUSTRIES = ("NoDur", "Durbl", "Manuf", "Enrgy", "HiTec", "Telcm", "Shops", "Hlth", "Utils", "Other")
START, END = "2000-01-01", "2025-12-31"


def read_zip_lines(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        members = archive.namelist()
        if len(members) != 1:
            raise ValueError(f"Expected one CSV in {path.name}; got {members}")
        return archive.read(members[0]).decode("latin1").splitlines()


def parse_daily_block(lines: list[str], expected_columns: tuple[str, ...]) -> dict[str, dict[str, float]]:
    header = "," + ",".join(expected_columns)
    try:
        start = next(i for i, line in enumerate(lines) if line.replace(" ", "") == header)
    except StopIteration as exc:
        raise ValueError(f"Could not find daily block: {header}") from exc
    output: dict[str, dict[str, float]] = {}
    for line in lines[start + 1 :]:
        cells = next(csv.reader([line]))
        key = cells[0].strip() if cells else ""
        if not (len(key) == 8 and key.isdigit()):
            break
        if len(cells) != len(expected_columns) + 1:
            raise ValueError(f"Wrong column count on {key}")
        date = datetime.strptime(key, "%Y%m%d").date().isoformat()
        if date in output:
            raise ValueError(f"Duplicate date {date}")
        values = [float(cell.strip()) for cell in cells[1:]]
        if any(x in (-99.99, -999.0) or not math.isfinite(x) for x in values):
            raise ValueError(f"Missing or invalid value on {date}")
        output[date] = dict(zip(expected_columns, (x / 100 for x in values)))
    if not output:
        raise ValueError("Daily block is empty")
    return output


def compounded(values: list[float]) -> float:
    return math.prod(1 + value for value in values) - 1


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    industry_zip = RAW / "10_Industry_Portfolios_daily_CSV.zip"
    factors_zip = RAW / "F-F_Research_Data_Factors_daily_CSV.zip"
    industry_lines = read_zip_lines(industry_zip)
    factors_lines = read_zip_lines(factors_zip)
    if "202609" not in industry_lines[0] or "202609" not in factors_lines[0]:
        raise ValueError("The two raw archives do not have the expected 202609 CRSP vintage")
    industry = parse_daily_block(industry_lines, INDUSTRIES)
    factors = parse_daily_block(factors_lines, ("Mkt-RF", "SMB", "HML", "RF"))
    dates = sorted(date for date in industry if date <= END)
    selected_dates = [date for date in dates if START <= date <= END]
    missing_rf = [date for date in selected_dates if date not in factors]
    if missing_rf:
        raise ValueError(f"Risk-free data absent on {len(missing_rf)} industry dates; first: {missing_rf[0]}")
    if len(selected_dates) != 6539:
        raise ValueError(f"Expected 6539 daily observations in 2000-2025; found {len(selected_dates)}")

    daily_rows = [{"date": date, **industry[date], "RF": factors[date]["RF"]} for date in selected_dates]
    write_csv(PROCESSED / "industry_returns_daily.csv", ["date", *INDUSTRIES, "RF"], daily_rows)

    panel_rows = []
    split_counts = {"train": 0, "validation": 0, "test": 0}
    for i, date in enumerate(dates):
        if not (START <= date <= END) or i < 59 or i + 6 >= len(dates):
            continue
        # Features are known at the decision close t. Entry is the next close
        # (t+1), so its first earned close-to-close return is t+2.
        execution_date, exit_date = dates[i + 1], dates[i + 6]
        if exit_date > END:
            continue
        if date <= "2009-12-31" and exit_date <= "2009-12-31":
            split = "train"
        elif "2010-01-01" <= date <= "2014-12-31" and exit_date <= "2014-12-31":
            split = "validation"
        elif "2015-01-01" <= date <= END and exit_date <= END:
            split = "test"
        else:
            # Purge five-day outcomes crossing a train/validation/test boundary.
            continue
        cross_mom_5 = [compounded([industry[dates[j]][name] for j in range(i - 4, i + 1)]) for name in INDUSTRIES]
        cross_mean = statistics.fmean(cross_mom_5)
        cross_std = statistics.pstdev(cross_mom_5)
        rf_5d = compounded([factors[dates[j]]["RF"] for j in range(i + 2, i + 7)])
        for name in INDUSTRIES:
            row = {
                "decision_date": date,
                "execution_date": execution_date,
                "exit_date": exit_date,
                "split": split,
                "industry": name,
            }
            for window in (5, 20, 60):
                trailing = [industry[dates[j]][name] for j in range(i - window + 1, i + 1)]
                row[f"momentum_{window}"] = compounded(trailing)
                row[f"volatility_{window}"] = statistics.stdev(trailing)
            row["cross_momentum_5_mean"] = cross_mean
            row["cross_momentum_5_std"] = cross_std
            row["target_return_5d"] = compounded([industry[dates[j]][name] for j in range(i + 2, i + 7)])
            row["risk_free_5d"] = rf_5d
            panel_rows.append(row)
        split_counts[split] += 1

    fields = ["decision_date", "execution_date", "exit_date", "split", "industry"]
    fields += [f"{kind}_{window}" for window in (5, 20, 60) for kind in ("momentum", "volatility")]
    fields += ["cross_momentum_5_mean", "cross_momentum_5_std", "target_return_5d", "risk_free_5d"]
    write_csv(PROCESSED / "modeling_panel.csv", fields, panel_rows)

    audit = {
        "data_vintage": "202609 CRSP database (as stated in both source files)",
        "analysis_period": [selected_dates[0], selected_dates[-1]],
        "daily_dates": len(selected_dates),
        "industries": list(INDUSTRIES),
        "missing_or_invalid_daily_values": 0,
        "duplicate_daily_dates": 0,
        "unmatched_risk_free_dates": 0,
        "return_units": "decimal; original French percentages divided by 100",
        "panel_decision_dates_by_split": split_counts,
        "panel_industry_rows": len(panel_rows),
        "first_panel_decision_date": panel_rows[0]["decision_date"],
        "last_panel_decision_date": panel_rows[-1]["decision_date"],
        "timing": "Features through decision close t; enter at close t+1; five-day return uses t+2 through t+6; exit close t+6.",
        "source_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (industry_zip, factors_zip)},
    }
    (REPORTS / "data_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
