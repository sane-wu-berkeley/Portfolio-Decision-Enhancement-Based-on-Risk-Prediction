"""Validate small random-forest and neural-network regressors on 2010-2014.

Run: .venv/bin/python src/nonlinear_validation.py
All monthly fits use only targets completed by the refit close. This script
does not fit or score the 2015-2025 test period.
"""

from __future__ import annotations

import csv
import json
import math
import warnings
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np
import sklearn
from sklearn.ensemble import RandomForestRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

from ridge_validation import FEATURES
from rolling_mean_baseline import five_calendar_years_earlier, scores


ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data" / "processed" / "modeling_panel.csv"
BASELINE = ROOT / "data" / "processed" / "rolling_mean_validation_predictions.csv"
RIDGE = ROOT / "data" / "processed" / "ridge_validation_predictions.csv"
REPORT = ROOT / "reports" / "nonlinear_validation_metrics.json"
MODEL_SPECS = {
    "random_forest": {
        "shallow": {"n_estimators": 40, "max_depth": 5, "min_samples_leaf": 20},
        "moderate": {"n_estimators": 40, "max_depth": 8, "min_samples_leaf": 10},
    },
    "mlp": {
        "regularized": {"hidden_layer_sizes": (8,), "alpha": 10.0},
        "more_regularized": {"hidden_layer_sizes": (8,), "alpha": 100.0},
    },
}


def load_rows(path: Path) -> list[dict]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def model_predictions(kind: str, spec: dict, x_train: np.ndarray, y_train: np.ndarray,
                      x_current: np.ndarray) -> tuple[np.ndarray, bool]:
    if kind == "random_forest":
        model = RandomForestRegressor(**spec, random_state=42, n_jobs=1)
        model.fit(x_train, y_train)
        predictions = model.predict(x_current)
        converged = True
    elif kind == "mlp":
        # Both feature and target scaling are learned on this training window.
        # The inverse transform returns forecasts to decimal-return units.
        scaler = StandardScaler().fit(x_train)
        scaled_train = scaler.transform(x_train)
        scaled_current = scaler.transform(x_current)
        y_mean = float(y_train.mean())
        y_scale = float(y_train.std())
        if y_scale <= 1e-12:
            raise ValueError("Training targets have near-zero variation")
        model = MLPRegressor(
            **spec, solver="lbfgs", activation="tanh", max_iter=800,
            max_fun=800, tol=1e-4, random_state=42, early_stopping=False,
        )
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter("always", ConvergenceWarning)
            model.fit(scaled_train, (y_train - y_mean) / y_scale)
        converged = not any(issubclass(item.category, ConvergenceWarning) for item in captured)
        predictions = model.predict(scaled_current) * y_scale + y_mean
    else:
        raise ValueError(f"Unknown model: {kind}")
    if not np.isfinite(predictions).all():
        raise ValueError(f"Nonfinite {kind} prediction")
    return predictions, converged


def main() -> None:
    panel = load_rows(PANEL)
    baseline = load_rows(BASELINE)
    ridge = load_rows(RIDGE)
    if not panel or not baseline or not ridge:
        raise ValueError("Prepare data, rolling mean, and ridge validation first")
    expected_keys = {
        (row["decision_date"], row["industry"], row["execution_date"], row["exit_date"])
        for row in baseline
    }
    if expected_keys != {
        (row["decision_date"], row["industry"], row["execution_date"], row["exit_date"])
        for row in ridge
    }:
        raise ValueError("Ridge and baseline validation keys differ")

    by_industry: dict[str, list[dict]] = defaultdict(list)
    validation_by_month: dict[str, list[dict]] = defaultdict(list)
    for row in panel:
        by_industry[row["industry"]].append(row)
        if row["split"] == "validation":
            validation_by_month[row["decision_date"][:7]].append(row)

    predictions: dict[str, dict[str, list[dict]]] = {
        kind: {name: [] for name in specs} for kind, specs in MODEL_SPECS.items()
    }
    convergence_warnings = {name: 0 for name in MODEL_SPECS["mlp"]}
    fit_counts = {kind: {name: 0 for name in specs} for kind, specs in MODEL_SPECS.items()}
    refit_log: list[dict] = []
    for month, month_rows in sorted(validation_by_month.items()):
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
                and row["split"] in ("train", "validation")
            ]
            if not eligible:
                raise ValueError(f"No completed labels for {industry} at {refit_date}")
            assert all(row["exit_date"] <= refit_date and row["split"] != "test" for row in eligible)
            counts.append(len(eligible))
            x_train = np.array([[float(row[feature]) for feature in FEATURES] for row in eligible], dtype=float)
            y_train = np.array([float(row["target_return_5d"]) for row in eligible], dtype=float)
            x_current = np.array([[float(row[feature]) for feature in FEATURES] for row in current_rows], dtype=float)
            if not np.isfinite(x_train).all() or not np.isfinite(y_train).all() or not np.isfinite(x_current).all():
                raise ValueError(f"Nonfinite feature or target for {industry} at {refit_date}")
            for kind, specs in MODEL_SPECS.items():
                for name, spec in specs.items():
                    values, converged = model_predictions(kind, spec, x_train, y_train, x_current)
                    fit_counts[kind][name] += 1
                    if kind == "mlp" and not converged:
                        convergence_warnings[name] += 1
                    for row, value in zip(current_rows, values):
                        predictions[kind][name].append({
                            "decision_date": row["decision_date"],
                            "execution_date": row["execution_date"],
                            "exit_date": row["exit_date"],
                            "industry": industry,
                            "model": kind,
                            "configuration": name,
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
        print(f"Completed {month}: {counts[0]} training labels per industry", flush=True)

    report = {
        "validation_period": ["2010-01-04", "2014-12-22"],
        "features": list(FEATURES),
        "monthly_refits": len(refit_log),
        "training_window": "Previous five calendar years of decision dates, completed outcomes only at each refit close",
        "random_forest_scaling": "None; forest inputs and targets remain in source decimal units",
        "mlp_scaling": "StandardScaler for features and mean/SD scaling for targets, fitted only on each eligible training window; predictions inverse-transformed to decimal returns",
        "mlp_fit": "One hidden layer of eight tanh units, lbfgs solver, 800-iteration/function-call cap, fixed seed, no internal random validation split",
        "selection_rule": "Lowest pooled 2010-2014 validation MAE within each model family; tie breaks by RMSE then configuration name",
        "model_candidates": MODEL_SPECS,
        "fit_counts": fit_counts,
        "mlp_convergence_warnings": convergence_warnings,
        "selected": {},
        "candidate_overall_metrics": {},
        "baseline_same_rows": scores(baseline),
        "ridge_same_rows": scores(ridge),
        "first_refit": refit_log[0],
        "last_refit": refit_log[-1],
        "test_period_used": False,
        "library_versions": {"numpy": np.__version__, "scikit_learn": sklearn.__version__},
    }
    for kind, options in predictions.items():
        candidate_scores = {name: scores(rows) for name, rows in options.items()}
        selected_name = min(options, key=lambda name: (
            candidate_scores[name]["mae"], candidate_scores[name]["rmse"], name
        ))
        chosen = options[selected_name]
        chosen.sort(key=lambda row: (row["decision_date"], row["industry"]))
        keys = {(row["decision_date"], row["industry"], row["execution_date"], row["exit_date"]) for row in chosen}
        if len(chosen) != len(baseline) or keys != expected_keys:
            raise ValueError(f"{kind} validation keys differ from the baseline")
        by_industry_predictions: dict[str, list[dict]] = defaultdict(list)
        for row in chosen:
            by_industry_predictions[row["industry"]].append(row)
        write_rows(ROOT / "data" / "processed" / f"{kind}_validation_predictions.csv", chosen)
        report["candidate_overall_metrics"][kind] = candidate_scores
        report["selected"][kind] = {
            "configuration": selected_name,
            "overall": candidate_scores[selected_name],
            "by_industry": {industry: scores(rows) for industry, rows in sorted(by_industry_predictions.items())},
        }
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"selected": {
        kind: {"configuration": result["configuration"], "overall": result["overall"]}
        for kind, result in report["selected"].items()
    }, "warnings": convergence_warnings, "test_period_used": False}, indent=2))


if __name__ == "__main__":
    main()
