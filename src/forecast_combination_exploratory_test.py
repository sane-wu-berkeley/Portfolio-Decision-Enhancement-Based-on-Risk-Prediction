"""Read-only exploratory score of the equal-four blend on saved test forecasts.

The 2015-2025 test period has already been inspected for this project. These
scores are therefore post-hoc evidence, not a new blind holdout result.
"""

from __future__ import annotations

import csv
import json
import math
import random
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODELS = ("rolling_mean", "ridge", "random_forest", "mlp")
KEY = ("decision_date", "execution_date", "exit_date", "industry")


def load(model: str) -> dict[tuple[str, ...], dict[str, str]]:
    path = ROOT / "data" / "processed" / f"{model}_test_predictions.csv"
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    indexed = {tuple(row[field] for field in KEY): row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"Duplicate key in {path}")
    return indexed


def summarize(errors: list[float]) -> dict[str, float | int]:
    return {"n": len(errors), "mae": math.fsum(map(abs, errors)) / len(errors),
            "rmse": math.sqrt(math.fsum(error * error for error in errors) / len(errors))}


def main() -> None:
    files = {name: load(name) for name in MODELS}
    keys = sorted(files["rolling_mean"])
    if any(set(files[name]) != set(keys) for name in MODELS):
        raise ValueError("Model prediction keys do not match")
    baseline, blend = [], []
    by_year: dict[str, dict[str, list[float]]] = {}
    by_date: dict[str, list[float]] = {}
    for key in keys:
        actuals = [float(files[name][key]["actual_return_5d"]) for name in MODELS]
        if max(actuals) - min(actuals) > 1e-12:
            raise ValueError(f"Targets do not match: {key}")
        predictions = [float(files[name][key]["predicted_return_5d"]) for name in MODELS]
        actual = actuals[0]
        b = predictions[0] - actual
        e = math.fsum(predictions) / 4 - actual
        baseline.append(b)
        blend.append(e)
        year = key[0][:4]
        bucket = by_year.setdefault(year, {"rolling_mean": [], "equal_four": []})
        bucket["rolling_mean"].append(b)
        bucket["equal_four"].append(e)
        by_date.setdefault(key[0], []).append(abs(b) - abs(e))
    daily = [math.fsum(values) / len(values) for _, values in sorted(by_date.items())]
    rng = random.Random(242)
    n, length = len(daily), 20
    draws = []
    for _ in range(2000):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n - length + 1)
            sample.extend(daily[start:start + length])
        draws.append(math.fsum(sample[:n]) / n)
    draws.sort()
    report = {
        "scope": "Read-only fixed equal-four-model blend of saved test predictions; post-hoc exploratory evaluation because this test period was previously inspected.",
        "original_test_files_changed": False,
        "rolling_mean": summarize(baseline),
        "equal_four": summarize(blend),
        "mae_improvement_over_rolling_mean": math.fsum(daily) / n,
        "paired_20_date_block_95pct_interval": [draws[50], draws[1949]],
        "by_year": {year: {name: summarize(errors) for name, errors in groups.items()}
                    for year, groups in by_year.items()},
    }
    path = ROOT / "reports" / "forecast_combination_exploratory_test.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
