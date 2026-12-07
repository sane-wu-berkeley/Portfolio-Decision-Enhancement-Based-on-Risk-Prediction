"""Validation-selected cross-industry shrinkage of saved rolling-mean forecasts.

The saved industry mean forecasts are calculated from completed historical
labels only. Their cross-industry mean is therefore also available at each
decision date. This script never changes the original forecast or test files.
"""

from __future__ import annotations

import csv
import json
import math
import random
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ALPHAS = (0.0, 0.25, 0.5, 0.75, 1.0)


def load(split: str) -> list[dict[str, str]]:
    path = ROOT / "data" / "processed" / f"rolling_mean_{split}_predictions.csv"
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"No rows in {path}")
    return rows


def evaluate(rows: list[dict[str, str]], alpha: float) -> tuple[dict, dict[str, list[float]]]:
    by_date: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_date[row["decision_date"]].append(row)
    errors: list[float] = []
    date_improvements: dict[str, list[float]] = {}
    for day, group in sorted(by_date.items()):
        if len(group) != 10 or len({row["industry"] for row in group}) != 10:
            raise ValueError(f"Expected ten industries on {day}")
        pooled = math.fsum(float(row["predicted_return_5d"]) for row in group) / 10
        for row in group:
            own = float(row["predicted_return_5d"])
            actual = float(row["actual_return_5d"])
            predicted = alpha * own + (1 - alpha) * pooled
            errors.append(predicted - actual)
            date_improvements.setdefault(day, []).append(abs(own - actual) - abs(predicted - actual))
    n = len(errors)
    return ({"n": n, "mae": math.fsum(abs(e) for e in errors) / n,
             "rmse": math.sqrt(math.fsum(e * e for e in errors) / n)}, date_improvements)


def interval(by_date: dict[str, list[float]]) -> list[float]:
    daily = [math.fsum(values) / len(values) for _, values in sorted(by_date.items())]
    n, length = len(daily), 20
    rng = random.Random(242)
    draws = []
    for _ in range(2000):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n - length + 1)
            sample.extend(daily[start:start + length])
        draws.append(math.fsum(sample[:n]) / n)
    draws.sort()
    return [draws[50], draws[1949]]


def main() -> None:
    validation = load("validation")
    validation_scores = {alpha: evaluate(validation, alpha)[0] for alpha in ALPHAS}
    selected = min(ALPHAS, key=lambda a: (validation_scores[a]["mae"],
                                          validation_scores[a]["rmse"], -a))
    test = load("test")
    test_scores, test_dates = evaluate(test, selected)
    baseline_scores, _ = evaluate(test, 1.0)
    report = {
        "model": "Cross-industry pooled historical mean shrinkage",
        "formula": "alpha * five-year completed-label industry mean + (1-alpha) * same-date average of all ten industry means",
        "selection_rule": "Choose alpha by pooled validation MAE, then RMSE, then stronger industry-specific weight on exact ties",
        "validation_candidates": {str(alpha): value for alpha, value in validation_scores.items()},
        "selected_alpha": selected,
        "test_baseline": baseline_scores,
        "test_selected": test_scores,
        "test_mae_improvement_over_baseline": baseline_scores["mae"] - test_scores["mae"],
        "test_paired_20_date_block_95pct_interval": interval(test_dates),
        "test_status": "Exploratory because the 2015-2025 period was inspected in prior project work; original test files and settings unchanged.",
    }
    path = ROOT / "reports" / "pooled_mean_shrinkage.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
