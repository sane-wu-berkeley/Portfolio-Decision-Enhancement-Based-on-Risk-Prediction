"""Fit monthly rolling ridge models and select one penalty on 2010-2014 validation.

Run: python3 src/ridge_validation.py
Uses only the Python standard library. The 2015-2025 test rows are never fitted
or scored here. Ridge's objective is mean squared error + alpha * ||beta||_2^2.
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import date
from pathlib import Path

from rolling_mean_baseline import five_calendar_years_earlier, scores


ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data" / "processed" / "modeling_panel.csv"
BASELINE = ROOT / "data" / "processed" / "rolling_mean_validation_predictions.csv"
PREDICTIONS = ROOT / "data" / "processed" / "ridge_validation_predictions.csv"
METRICS = ROOT / "reports" / "ridge_validation_metrics.json"
FEATURES = (
    "momentum_5", "volatility_5", "momentum_20", "volatility_20",
    "momentum_60", "volatility_60", "cross_momentum_5_mean", "cross_momentum_5_std",
)
ALPHAS = (0.0001, 0.001, 0.01, 0.1, 1.0, 3.0, 10.0, 30.0)


def solve_linear_system(matrix: list[list[float]], vector: list[float]) -> list[float]:
    """Solve a small positive-definite system with partial pivoting."""
    size = len(vector)
    augmented = [row[:] + [value] for row, value in zip(matrix, vector)]
    for column in range(size):
        pivot = max(range(column, size), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) < 1e-14:
            raise ValueError("Ridge system is singular or ill-conditioned")
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        scale = augmented[column][column]
        for k in range(column, size + 1):
            augmented[column][k] /= scale
        for row in range(column + 1, size):
            factor = augmented[row][column]
            for k in range(column, size + 1):
                augmented[row][k] -= factor * augmented[column][k]
    solution = [0.0] * size
    for row in range(size - 1, -1, -1):
        solution[row] = augmented[row][size] - sum(
            augmented[row][column] * solution[column]
            for column in range(row + 1, size)
        )
    return solution


def training_moments(rows: list[dict]) -> tuple[list[float], list[float], float, list[list[float]], list[float]]:
    """Standardize features using training rows only; return ridge normal equations."""
    count = len(rows)
    width = len(FEATURES)
    x = [[float(row[feature]) for feature in FEATURES] for row in rows]
    y = [float(row["target_return_5d"]) for row in rows]
    if not all(math.isfinite(value) for row in x for value in row):
        raise ValueError("A feature is not finite")
    if not all(math.isfinite(value) for value in y):
        raise ValueError("A target is not finite")
    means = [math.fsum(row[j] for row in x) / count for j in range(width)]
    # Population SD is enough for deterministic scaling; a constant feature
    # becomes all zero after centering and receives scale 1.
    scales = [
        math.sqrt(math.fsum((row[j] - means[j]) ** 2 for row in x) / count)
        for j in range(width)
    ]
    scales = [scale if scale > 1e-12 else 1.0 for scale in scales]
    y_mean = math.fsum(y) / count
    gram = [[0.0] * width for _ in range(width)]
    cross = [0.0] * width
    for row, target in zip(x, y):
        z = [(row[j] - means[j]) / scales[j] for j in range(width)]
        centered_target = target - y_mean
        for j in range(width):
            cross[j] += z[j] * centered_target / count
            for k in range(j, width):
                gram[j][k] += z[j] * z[k] / count
    for j in range(width):
        for k in range(j):
            gram[j][k] = gram[k][j]
    return means, scales, y_mean, gram, cross


def predict(row: dict, means: list[float], scales: list[float], intercept: float, coefficients: list[float]) -> float:
    result = intercept + sum(
        coefficients[j] * (float(row[feature]) - means[j]) / scales[j]
        for j, feature in enumerate(FEATURES)
    )
    if not math.isfinite(result):
        raise ValueError("Nonfinite ridge prediction")
    return result


def main() -> None:
    with PANEL.open(newline="") as handle:
        panel = list(csv.DictReader(handle))
    with BASELINE.open(newline="") as handle:
        baseline = list(csv.DictReader(handle))
    if not panel or not baseline:
        raise ValueError("Prepare the modeling panel and rolling-mean baseline first")

    history_by_industry: dict[str, list[dict]] = defaultdict(list)
    validation_by_month: dict[str, list[dict]] = defaultdict(list)
    for row in panel:
        history_by_industry[row["industry"]].append(row)
        if row["split"] == "validation":
            validation_by_month[row["decision_date"][:7]].append(row)

    all_predictions: dict[float, list[dict]] = {alpha: [] for alpha in ALPHAS}
    refit_log: list[dict] = []
    for month, month_rows in sorted(validation_by_month.items()):
        refit_date = min(row["decision_date"] for row in month_rows)
        window_start = five_calendar_years_earlier(date.fromisoformat(refit_date)).isoformat()
        month_by_industry: dict[str, list[dict]] = defaultdict(list)
        for row in month_rows:
            month_by_industry[row["industry"]].append(row)
        counts = []
        for industry, current_rows in sorted(month_by_industry.items()):
            eligible = [
                row for row in history_by_industry[industry]
                if window_start <= row["decision_date"] < refit_date
                and row["exit_date"] <= refit_date
                and row["split"] in ("train", "validation")
            ]
            if not eligible:
                raise ValueError(f"No completed training labels for {industry} at {refit_date}")
            assert all(row["exit_date"] <= refit_date and row["split"] != "test" for row in eligible)
            counts.append(len(eligible))
            means, scales, intercept, gram, cross = training_moments(eligible)
            for alpha in ALPHAS:
                regularized = [row[:] for row in gram]
                for j in range(len(FEATURES)):
                    regularized[j][j] += alpha
                coefficients = solve_linear_system(regularized, cross)
                for row in current_rows:
                    all_predictions[alpha].append({
                        "decision_date": row["decision_date"],
                        "execution_date": row["execution_date"],
                        "exit_date": row["exit_date"],
                        "industry": industry,
                        "model": "ridge_5_calendar_years_monthly_refit",
                        "alpha": alpha,
                        "refit_date": refit_date,
                        "training_window_start": window_start,
                        "completed_labels_used": len(eligible),
                        "predicted_return_5d": predict(row, means, scales, intercept, coefficients),
                        "actual_return_5d": row["target_return_5d"],
                    })
        if len(counts) != 10 or len(set(counts)) != 1:
            raise ValueError(f"Incomplete ten-industry panel at {refit_date}: {counts}")
        refit_log.append({"month": month, "refit_date": refit_date,
                          "window_start": window_start, "completed_labels_per_industry": counts[0]})

    candidate_scores = {alpha: scores(rows) for alpha, rows in all_predictions.items()}
    # Select one common alpha using pooled validation MAE, breaking exact ties
    # with RMSE and then with the smaller alpha.
    selected_alpha = min(ALPHAS, key=lambda alpha: (
        candidate_scores[alpha]["mae"], candidate_scores[alpha]["rmse"], alpha
    ))
    selected = all_predictions[selected_alpha]
    selected.sort(key=lambda row: (row["decision_date"], row["industry"]))
    baseline_keys = {(row["decision_date"], row["industry"], row["execution_date"], row["exit_date"]) for row in baseline}
    ridge_keys = {(row["decision_date"], row["industry"], row["execution_date"], row["exit_date"]) for row in selected}
    if len(selected) != len(baseline) or ridge_keys != baseline_keys:
        raise ValueError("Ridge and baseline validation dates or industries do not match")

    PREDICTIONS.parent.mkdir(parents=True, exist_ok=True)
    with PREDICTIONS.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(selected[0]))
        writer.writeheader()
        writer.writerows(selected)
    selected_by_industry: dict[str, list[dict]] = defaultdict(list)
    for row in selected:
        selected_by_industry[row["industry"]].append(row)
    baseline_score = scores(baseline)
    report = {
        "model": "ridge regression, separate model per industry, refitted monthly",
        "objective": "mean squared error + alpha * sum(standardized-feature coefficients squared); intercept unpenalized",
        "features": list(FEATURES),
        "scaling": "For each industry and refit, center and scale each feature using eligible training rows only; zero-variance columns have scale 1.",
        "selection_rule": "One common alpha selected by pooled validation MAE; tie breaks: RMSE, then smaller alpha.",
        "alpha_candidates": list(ALPHAS),
        "candidate_overall_metrics": {str(alpha): candidate_scores[alpha] for alpha in ALPHAS},
        "selected_alpha": selected_alpha,
        "validation_period": [selected[0]["decision_date"], selected[-1]["decision_date"]],
        "monthly_refits": len(refit_log),
        "completed_labels_per_industry_range": [
            min(row["completed_labels_per_industry"] for row in refit_log),
            max(row["completed_labels_per_industry"] for row in refit_log),
        ],
        "overall": scores(selected),
        "by_industry": {name: scores(rows) for name, rows in sorted(selected_by_industry.items())},
        "rolling_mean_same_rows": baseline_score,
        "mae_difference_vs_rolling_mean": scores(selected)["mae"] - baseline_score["mae"],
        "rmse_difference_vs_rolling_mean": scores(selected)["rmse"] - baseline_score["rmse"],
        "first_refit": refit_log[0],
        "last_refit": refit_log[-1],
        "test_period_used": False,
    }
    METRICS.parent.mkdir(parents=True, exist_ok=True)
    METRICS.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in (
        "selected_alpha", "candidate_overall_metrics", "overall", "rolling_mean_same_rows",
        "mae_difference_vs_rolling_mean", "rmse_difference_vs_rolling_mean",
        "monthly_refits", "test_period_used"
    )}, indent=2))


if __name__ == "__main__":
    main()
