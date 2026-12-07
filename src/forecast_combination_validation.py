"""Exploratory fixed forecast blends on saved validation predictions only.

The four constituent models were already chosen using the full validation
period, so these blend scores are descriptive and cannot establish a fresh
out-of-sample gain. No 2015-2025 test files are read or changed.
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


def load(name: str) -> dict[tuple[str, ...], dict[str, str]]:
    path = ROOT / "data" / "processed" / f"{name}_validation_predictions.csv"
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    indexed = {tuple(row[field] for field in KEY): row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"Duplicate prediction key in {path}")
    return indexed


def score(rows: list[tuple[float, float]]) -> dict[str, float | int]:
    n = len(rows)
    if not n:
        raise ValueError("Empty score set")
    errors = [predicted - actual for predicted, actual in rows]
    return {
        "n": n,
        "mae": math.fsum(abs(error) for error in errors) / n,
        "rmse": math.sqrt(math.fsum(error * error for error in errors) / n),
    }


def main() -> None:
    data = {name: load(name) for name in MODELS}
    keys = sorted(data["rolling_mean"])
    for name, indexed in data.items():
        if set(indexed) != set(keys):
            raise ValueError(f"Unmatched validation keys for {name}")

    weights = {
        "rolling_mean": (1, 0, 0, 0),
        "ridge": (0, 1, 0, 0),
        "random_forest": (0, 0, 1, 0),
        "mlp": (0, 0, 0, 1),
        "half_mean_half_ridge": (0.5, 0.5, 0, 0),
        "half_mean_half_mlp": (0.5, 0, 0, 0.5),
        "equal_four": (0.25, 0.25, 0.25, 0.25),
        "three_quarters_mean_one_quarter_others": (0.75, 1 / 12, 1 / 12, 1 / 12),
    }
    observations = {name: [] for name in weights}
    periods = {name: {"2010-2012": [], "2013-2014": []} for name in weights}
    date_errors: dict[str, list[tuple[float, float]]] = {}
    paired_date_improvements: dict[str, dict[str, list[float]]] = {}
    for key in keys:
        actuals = [float(data[name][key]["actual_return_5d"]) for name in MODELS]
        if max(actuals) - min(actuals) > 1e-12:
            raise ValueError(f"Actual target differs for {key}")
        actual = actuals[0]
        forecasts = [float(data[name][key]["predicted_return_5d"]) for name in MODELS]
        if not all(math.isfinite(value) for value in forecasts + [actual]):
            raise ValueError(f"Nonfinite observation for {key}")
        period = "2010-2012" if key[0] < "2013" else "2013-2014"
        for name, coefficients in weights.items():
            predicted = math.fsum(w * p for w, p in zip(coefficients, forecasts))
            pair = (predicted, actual)
            observations[name].append(pair)
            periods[name][period].append(pair)
            if name != "rolling_mean":
                paired_date_improvements.setdefault(name, {}).setdefault(key[0], []).append(
                    abs(forecasts[0] - actual) - abs(predicted - actual)
                )
        disagreement = math.sqrt(math.fsum((p - sum(forecasts) / 4) ** 2 for p in forecasts))
        date_errors.setdefault(key[0], []).append((disagreement, abs(forecasts[0] - actual)))

    date_level = sorted((date, sum(x for x, _ in vals) / len(vals),
                         sum(y for _, y in vals) / len(vals))
                        for date, vals in date_errors.items())
    ranked = sorted(date_level, key=lambda row: row[1])
    fourth = len(ranked) // 4
    rng = random.Random(242)
    block_length = 20
    bootstrap_intervals = {}
    for name, by_date in paired_date_improvements.items():
        daily = [sum(by_date[date]) / len(by_date[date]) for date, _, _ in date_level]
        n = len(daily)
        draws = []
        for _ in range(2000):
            sampled = []
            while len(sampled) < n:
                start = rng.randrange(n - block_length + 1)
                sampled.extend(daily[start:start + block_length])
            draws.append(sum(sampled[:n]) / n)
        draws.sort()
        bootstrap_intervals[name] = {
            "mae_improvement_over_rolling_mean": sum(daily) / n,
            "descriptive_95pct_interval": [draws[50], draws[1949]],
        }
    report = {
        "scope": "Exploratory saved validation predictions only; no new independent holdout.",
        "important_limitation": "The constituent model configurations were selected using all 2010-2014 validation outcomes. Blend comparisons on these same dates are descriptive, even though each constituent prediction used only earlier completed labels at its forecast date.",
        "blend_weights_in_model_order": {name: list(value) for name, value in weights.items()},
        "model_order": list(MODELS),
        "scores": {name: score(rows) for name, rows in observations.items()},
        "scores_by_period": {name: {period: score(rows) for period, rows in groups.items()}
                             for name, groups in periods.items()},
        "paired_date_block_bootstrap": {
            "method": "2000 paired moving-block draws of 20 consecutive validation decision dates; daily mean absolute-error improvement over rolling mean, positive is better.",
            "caution": "Descriptive intervals; model settings were selected on this validation period and intervals do not account for model or blend search.",
            "results": bootstrap_intervals,
        },
        "disagreement_diagnostic": {
            "definition": "Daily average across industries of L2 dispersion of four predictions; accuracy is daily average rolling-mean absolute error.",
            "dates": len(date_level),
            "lowest_quartile_mean_rolling_mae": sum(row[2] for row in ranked[:fourth]) / fourth,
            "highest_quartile_mean_rolling_mae": sum(row[2] for row in ranked[-fourth:]) / fourth,
            "note": "Descriptive association only. Disagreement is not a calibrated uncertainty radius or a measure of true forecast error.",
        },
        "test_period_read": False,
    }
    destination = ROOT / "reports" / "forecast_combination_validation.json"
    destination.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
