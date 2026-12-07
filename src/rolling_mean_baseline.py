"""Create monthly-refit rolling-mean forecasts for the 2010-2014 validation period.

Run: python3 src/rolling_mean_baseline.py
Uses only the Python standard library. No feature scaling is needed for this baseline.
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data" / "processed" / "modeling_panel.csv"
PREDICTIONS = ROOT / "data" / "processed" / "rolling_mean_validation_predictions.csv"
METRICS = ROOT / "reports" / "rolling_mean_validation_metrics.json"


def five_calendar_years_earlier(day: date) -> date:
    """Use a calendar-year window, clamping February 29 to February 28."""
    try:
        return day.replace(year=day.year - 5)
    except ValueError:
        return day.replace(year=day.year - 5, day=28)


def scores(rows: list[dict]) -> dict:
    errors = [float(row["actual_return_5d"]) - float(row["predicted_return_5d"]) for row in rows]
    n = len(errors)
    if n == 0:
        raise ValueError("Cannot score an empty set of predictions")
    return {
        "n": n,
        "mae": sum(abs(error) for error in errors) / n,
        "rmse": math.sqrt(sum(error * error for error in errors) / n),
        "mean_error_actual_minus_prediction": sum(errors) / n,
    }


def main() -> None:
    with PANEL.open(newline="") as handle:
        panel = list(csv.DictReader(handle))
    if not panel:
        raise ValueError("The modeling panel is empty")

    by_industry: dict[str, list[dict]] = defaultdict(list)
    validation_by_month: dict[str, list[dict]] = defaultdict(list)
    for row in panel:
        by_industry[row["industry"]].append(row)
        if row["split"] == "validation":
            validation_by_month[row["decision_date"][:7]].append(row)

    if not validation_by_month:
        raise ValueError("No validation rows were found")

    predictions: list[dict] = []
    refit_log: list[dict] = []
    for month, month_rows in sorted(validation_by_month.items()):
        # Refit at the first available decision close of the calendar month.
        refit_date = min(row["decision_date"] for row in month_rows)
        window_start = five_calendar_years_earlier(date.fromisoformat(refit_date)).isoformat()
        mean_by_industry: dict[str, float] = {}
        count_by_industry: dict[str, int] = {}
        for industry, history in by_industry.items():
            eligible = [
                row for row in history
                if window_start <= row["decision_date"] < refit_date
                and row["exit_date"] <= refit_date
                and row["split"] in ("train", "validation")
            ]
            if not eligible:
                raise ValueError(f"No completed training labels for {industry} at {refit_date}")
            # These assertions make the timing rule explicit and fail if later
            # code changes accidentally admit an unfinished or test outcome.
            assert all(row["exit_date"] <= refit_date for row in eligible)
            assert all(row["split"] != "test" for row in eligible)
            mean_by_industry[industry] = sum(float(row["target_return_5d"]) for row in eligible) / len(eligible)
            count_by_industry[industry] = len(eligible)
        if len(set(count_by_industry.values())) != 1:
            raise ValueError(f"Incomplete industry panel at {refit_date}: {count_by_industry}")
        refit_log.append({
            "month": month,
            "refit_date": refit_date,
            "window_start": window_start,
            "completed_labels_per_industry": next(iter(count_by_industry.values())),
        })
        for row in month_rows:
            industry = row["industry"]
            predictions.append({
                "decision_date": row["decision_date"],
                "execution_date": row["execution_date"],
                "exit_date": row["exit_date"],
                "industry": industry,
                "model": "rolling_mean_5_calendar_years_monthly_refit",
                "refit_date": refit_date,
                "training_window_start": window_start,
                "completed_labels_used": count_by_industry[industry],
                "predicted_return_5d": mean_by_industry[industry],
                "actual_return_5d": row["target_return_5d"],
            })
    predictions.sort(key=lambda row: (row["decision_date"], row["industry"]))

    fields = list(predictions[0])
    PREDICTIONS.parent.mkdir(parents=True, exist_ok=True)
    with PREDICTIONS.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(predictions)

    by_industry_predictions: dict[str, list[dict]] = defaultdict(list)
    for row in predictions:
        by_industry_predictions[row["industry"]].append(row)
    report = {
        "model": "five-calendar-year historical mean, refitted monthly",
        "validation_period": [min(row["decision_date"] for row in predictions), max(row["decision_date"] for row in predictions)],
        "prediction_timing": "At the first decision close of each month, use only labels with exit_date <= refit_date; freeze that mean through the month.",
        "return_units": "decimal",
        "monthly_refits": len(refit_log),
        "completed_labels_per_industry_range": [
            min(row["completed_labels_per_industry"] for row in refit_log),
            max(row["completed_labels_per_industry"] for row in refit_log),
        ],
        "overall": scores(predictions),
        "by_industry": {industry: scores(rows) for industry, rows in sorted(by_industry_predictions.items())},
        "first_refit": refit_log[0],
        "last_refit": refit_log[-1],
    }
    METRICS.parent.mkdir(parents=True, exist_ok=True)
    METRICS.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
