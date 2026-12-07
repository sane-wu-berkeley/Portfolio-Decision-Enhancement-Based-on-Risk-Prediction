"""Produce frozen-model, rolling 2015-2025 test forecasts for ten industries.

Run: .venv/bin/python src/test_forecasts.py
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np

from nonlinear_validation import FEATURES, model_predictions, write_rows
from ridge_validation import training_moments, solve_linear_system
from rolling_mean_baseline import five_calendar_years_earlier, scores


ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data" / "processed" / "modeling_panel.csv"
CONFIG = ROOT / "config" / "frozen_models.json"
REPORT = ROOT / "reports" / "test_forecast_metrics.json"
KINDS = ("rolling_mean", "ridge", "random_forest", "mlp")


def main() -> None:
    config = json.loads(CONFIG.read_text())
    if not config["frozen_before_test_scoring"] or tuple(config["features"]) != FEATURES:
        raise ValueError("Frozen model settings or features do not match the validated pipeline")
    with PANEL.open(newline="") as handle:
        panel = list(csv.DictReader(handle))
    by_industry: dict[str, list[dict]] = defaultdict(list)
    test_by_month: dict[str, list[dict]] = defaultdict(list)
    for row in panel:
        by_industry[row["industry"]].append(row)
        if row["split"] == "test":
            test_by_month[row["decision_date"][:7]].append(row)
    if not test_by_month:
        raise ValueError("No test rows in the modeling panel")

    predictions = {kind: [] for kind in KINDS}
    refit_log = []
    mlp_warnings = 0
    for month, month_rows in sorted(test_by_month.items()):
        refit_date = min(row["decision_date"] for row in month_rows)
        window_start = five_calendar_years_earlier(date.fromisoformat(refit_date)).isoformat()
        current_by_industry: dict[str, list[dict]] = defaultdict(list)
        for row in month_rows:
            current_by_industry[row["industry"]].append(row)
        counts = []
        for industry, current_rows in sorted(current_by_industry.items()):
            eligible = [
                row for row in by_industry[industry]
                if window_start <= row["decision_date"] < refit_date
                and row["exit_date"] <= refit_date
                and row["split"] in ("train", "validation", "test")
            ]
            if not eligible:
                raise ValueError(f"No completed labels for {industry} at {refit_date}")
            assert all(row["exit_date"] <= refit_date for row in eligible)
            counts.append(len(eligible))
            x_train = np.array([[float(row[feature]) for feature in FEATURES] for row in eligible], dtype=float)
            y_train = np.array([float(row["target_return_5d"]) for row in eligible], dtype=float)
            x_current = np.array([[float(row[feature]) for feature in FEATURES] for row in current_rows], dtype=float)
            if not np.isfinite(x_train).all() or not np.isfinite(y_train).all() or not np.isfinite(x_current).all():
                raise ValueError(f"Nonfinite input for {industry} at {refit_date}")
            mean_prediction = float(y_train.mean())

            feature_means, feature_scales, intercept, gram, cross = training_moments(eligible)
            alpha = float(config["ridge"]["alpha"])
            matrix = [row[:] for row in gram]
            for j in range(len(FEATURES)):
                matrix[j][j] += alpha
            coefficients = solve_linear_system(matrix, cross)
            ridge_values = [
                intercept + sum(coefficients[j] * (float(row[feature]) - feature_means[j]) / feature_scales[j]
                                for j, feature in enumerate(FEATURES))
                for row in current_rows
            ]
            rf_spec = {key: config["random_forest"][key]
                       for key in ("n_estimators", "max_depth", "min_samples_leaf")}
            rf_values, _ = model_predictions("random_forest", rf_spec, x_train, y_train, x_current)
            mlp_spec = {"hidden_layer_sizes": tuple(config["mlp"]["hidden_layer_sizes"]),
                        "alpha": config["mlp"]["alpha"]}
            mlp_values, converged = model_predictions("mlp", mlp_spec, x_train, y_train, x_current)
            if not converged:
                mlp_warnings += 1
            values_by_kind = {
                "rolling_mean": [mean_prediction] * len(current_rows),
                "ridge": ridge_values,
                "random_forest": rf_values,
                "mlp": mlp_values,
            }
            for kind, values in values_by_kind.items():
                for row, value in zip(current_rows, values):
                    if not math.isfinite(float(value)):
                        raise ValueError(f"Nonfinite {kind} forecast")
                    predictions[kind].append({
                        "decision_date": row["decision_date"],
                        "execution_date": row["execution_date"],
                        "exit_date": row["exit_date"],
                        "industry": industry,
                        "model": kind,
                        "refit_date": refit_date,
                        "training_window_start": window_start,
                        "completed_labels_used": len(eligible),
                        "predicted_return_5d": float(value),
                        "actual_return_5d": row["target_return_5d"],
                    })
        if len(counts) != 10 or len(set(counts)) != 1:
            raise ValueError(f"Incomplete industry panel at {refit_date}: {counts}")
        refit_log.append({"month": month, "refit_date": refit_date,
                          "window_start": window_start, "completed_labels_per_industry": counts[0]})
        print(f"Completed test forecasts for {month}", flush=True)

    expected = None
    report = {
        "period": "2015-2025",
        "model_settings_file": str(CONFIG.relative_to(ROOT)),
        "monthly_refits": len(refit_log),
        "first_refit": refit_log[0],
        "last_refit": refit_log[-1],
        "mlp_convergence_warnings": mlp_warnings,
        "models": {},
    }
    for kind, rows in predictions.items():
        rows.sort(key=lambda row: (row["decision_date"], row["industry"]))
        keys = [(row["decision_date"], row["industry"], row["execution_date"], row["exit_date"]) for row in rows]
        if len(keys) != len(set(keys)):
            raise ValueError(f"Duplicate {kind} forecast keys")
        if expected is None:
            expected = keys
        elif keys != expected:
            raise ValueError(f"{kind} forecast dates differ from other models")
        write_rows(ROOT / "data" / "processed" / f"{kind}_test_predictions.csv", rows)
        by_industry_predictions: dict[str, list[dict]] = defaultdict(list)
        for row in rows:
            by_industry_predictions[row["industry"]].append(row)
        report["models"][kind] = {
            "overall": scores(rows),
            "by_industry": {name: scores(items) for name, items in sorted(by_industry_predictions.items())},
        }
    report["test_decision_dates"] = len({key[0] for key in expected})
    report["test_prediction_rows_per_model"] = len(expected)
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"test_decision_dates": report["test_decision_dates"],
                      "test_prediction_rows_per_model": report["test_prediction_rows_per_model"],
                      "mlp_convergence_warnings": mlp_warnings,
                      "overall": {name: value["overall"] for name, value in report["models"].items()}}, indent=2))


if __name__ == "__main__":
    main()
