"""Time-aligned complexity study. Run validation, then test, as separate stages.

Usage:
  .venv/bin/python src/complexity_robustness_study.py validation
  .venv/bin/python src/complexity_robustness_study.py test

The validation stage selects settings and writes an immutable-choice record.
The test stage reads that record; it never changes original project outputs.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import sys
import warnings
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

from nonlinear_validation import model_predictions
from ridge_validation import FEATURES
from rolling_mean_baseline import five_calendar_years_earlier


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "complexity_robustness"
PANEL = ROOT / "data" / "processed" / "modeling_panel.csv"
CHOICES = OUT / "validation_choices.json"
RIDGE_GRID = (1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0)
FOREST_GRID = {
    "original_d5_l20": {"n_estimators": 40, "max_depth": 5, "min_samples_leaf": 20},
    "d4_l30": {"n_estimators": 40, "max_depth": 4, "min_samples_leaf": 30},
    "d3_l50": {"n_estimators": 40, "max_depth": 3, "min_samples_leaf": 50},
}
PATIENCE = 10
MAX_EPOCHS = 100
MIN_DELTA = 1e-5
BASELINE_FILES = [
    ROOT / "config" / "frozen_models.json",
    ROOT / "reports" / "test_forecast_metrics.json",
    *[ROOT / "data" / "processed" / f"{kind}_test_predictions.csv"
      for kind in ("rolling_mean", "ridge", "random_forest", "mlp")],
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_panel() -> tuple[dict[str, list[dict]], dict[str, dict[str, list[dict]]]]:
    with PANEL.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    history: dict[str, list[dict]] = defaultdict(list)
    months: dict[str, dict[str, list[dict]]] = {"validation": defaultdict(list), "test": defaultdict(list)}
    for row in rows:
        history[row["industry"]].append(row)
        if row["split"] in months:
            months[row["split"]][row["decision_date"][:7]].append(row)
    return history, months


def arrays(rows: list[dict], features: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray]:
    x = np.asarray([[float(row[f]) for f in features] for row in rows], dtype=float)
    y = np.asarray([float(row["target_return_5d"]) for row in rows], dtype=float)
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Nonfinite input")
    return x, y


def ridge_fit(x: np.ndarray, y: np.ndarray, x_future: np.ndarray, alpha: float
              ) -> tuple[np.ndarray, np.ndarray]:
    mean = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale <= 1e-12] = 1.0
    z = (x - mean) / scale
    z_future = (x_future - mean) / scale
    y_mean = float(y.mean())
    gram = z.T @ z / len(y)
    cross = z.T @ (y - y_mean) / len(y)
    beta = np.linalg.solve(gram + alpha * np.eye(x.shape[1]), cross)
    return y_mean + z_future @ beta, y_mean + z @ beta


def mlp_early_stop(x: np.ndarray, y: np.ndarray, x_future: np.ndarray
                   ) -> tuple[np.ndarray, np.ndarray, int, int]:
    """Chronological inner holdout; retrain on all completed labels for chosen epochs."""
    n = len(y)
    cut = int(n * 0.8)
    # Eligible rows are ordered by decision date. Purge the last core labels
    # whose exit crosses the first monitoring decision.
    monitor_start = cut
    # Five-day labels end six trading dates after the decision. Conservative
    # purge of six records leaves a clean temporal gap in this full panel.
    core_end = cut - 6
    if core_end < 100 or monitor_start >= n:
        raise ValueError("Insufficient rows for chronological monitoring")
    core_x, monitor_x = x[:core_end], x[monitor_start:]
    core_y, monitor_y = y[:core_end], y[monitor_start:]
    scaler = StandardScaler().fit(core_x)
    core_scaled = scaler.transform(core_x)
    monitor_scaled = scaler.transform(monitor_x)
    target_mean = float(core_y.mean())
    target_scale = float(core_y.std())
    if target_scale <= 1e-12:
        raise ValueError("Constant target")
    core_target = (core_y - target_mean) / target_scale
    monitor_target = (monitor_y - target_mean) / target_scale
    model = MLPRegressor(hidden_layer_sizes=(8,), activation="tanh", solver="adam",
                         alpha=100.0, learning_rate_init=0.001, batch_size=64,
                         shuffle=False, random_state=42)
    best_loss = math.inf
    best_epoch = 0
    stale = 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        for epoch in range(1, MAX_EPOCHS + 1):
            model.partial_fit(core_scaled, core_target)
            loss = float(np.mean((model.predict(monitor_scaled) - monitor_target) ** 2))
            if loss < best_loss - MIN_DELTA:
                best_loss, best_epoch, stale = loss, epoch, 0
            else:
                stale += 1
            if stale >= PATIENCE:
                break
    full_scaler = StandardScaler().fit(x)
    full_x = full_scaler.transform(x)
    full_future = full_scaler.transform(x_future)
    full_mean, full_scale = float(y.mean()), float(y.std())
    full_model = MLPRegressor(hidden_layer_sizes=(8,), activation="tanh", solver="adam",
                              alpha=100.0, learning_rate_init=0.001, batch_size=64,
                              shuffle=False, random_state=42)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        for _ in range(best_epoch):
            full_model.partial_fit(full_x, (y - full_mean) / full_scale)
    future = full_model.predict(full_future) * full_scale + full_mean
    train = full_model.predict(full_x) * full_scale + full_mean
    return future, train, best_epoch, epoch


def mlp_fixed_adam(x: np.ndarray, y: np.ndarray, x_future: np.ndarray
                   ) -> tuple[np.ndarray, np.ndarray]:
    scaler = StandardScaler().fit(x)
    train_x, future_x = scaler.transform(x), scaler.transform(x_future)
    mean, scale = float(y.mean()), float(y.std())
    model = MLPRegressor(hidden_layer_sizes=(8,), activation="tanh", solver="adam",
                         alpha=100.0, learning_rate_init=0.001, batch_size=64,
                         shuffle=False, random_state=42)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        for _ in range(MAX_EPOCHS):
            model.partial_fit(train_x, (y - mean) / scale)
    return model.predict(future_x) * scale + mean, model.predict(train_x) * scale + mean


def screen_features(history: dict[str, list[dict]]) -> dict:
    """Rank using only 2000-2009 rows; remove the lowest two of eight."""
    all_importances = []
    train_scores = []
    for industry, rows in sorted(history.items()):
        eligible = [row for row in rows if row["split"] == "train"]
        x, y = arrays(eligible, FEATURES)
        model = RandomForestRegressor(n_estimators=80, max_depth=4,
                                      min_samples_leaf=40, random_state=42, n_jobs=1)
        model.fit(x, y)
        all_importances.append(model.feature_importances_)
        train_scores.append(float(np.mean(np.abs(model.predict(x) - y))))
    importance = np.mean(np.vstack(all_importances), axis=0)
    rank = sorted(zip(FEATURES, importance), key=lambda item: (item[1], item[0]))
    dropped = [name for name, _ in rank[:2]]
    kept = [name for name in FEATURES if name not in dropped]
    return {"ranking_ascending": [{"feature": f, "importance": float(v)} for f, v in rank],
            "dropped": dropped, "kept": kept, "training_only": True,
            "screen_forest_mean_train_mae": float(np.mean(train_scores))}


def score(rows: list[dict]) -> dict:
    error = np.asarray([row["predicted"] - row["actual"] for row in rows])
    return {"n": len(error), "mae": float(np.mean(np.abs(error))),
            "rmse": float(np.sqrt(np.mean(error ** 2)))}


def load_baseline(split: str) -> dict[tuple[str, str], dict]:
    path = ROOT / "data" / "processed" / f"rolling_mean_{split}_predictions.csv"
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    indexed = {(row["decision_date"], row["industry"]): row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError("Duplicate baseline keys")
    return indexed


def bootstrap(rows: list[dict], baseline: dict[tuple[str, str], dict]) -> dict:
    dates = sorted({row["decision_date"] for row in rows})
    by_date: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        b = baseline[(row["decision_date"], row["industry"])]
        if abs(float(b["actual_return_5d"]) - row["actual"]) > 1e-12:
            raise ValueError("Baseline and candidate targets differ")
        by_date[row["decision_date"]].append(
            abs(float(b["predicted_return_5d"]) - row["actual"])
            - abs(row["predicted"] - row["actual"])
        )
    daily = np.asarray([np.mean(by_date[day]) for day in dates])
    if any(len(by_date[day]) != 10 for day in dates):
        raise ValueError("Incomplete date in bootstrap")
    n, length = len(daily), 20
    rng = random.Random(242)
    draws = []
    for _ in range(1000):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n - length + 1)
            sample.extend(daily[start:start + length])
        draws.append(float(np.mean(sample[:n])))
    draws.sort()
    return {"mae_improvement_vs_rolling_mean": float(np.mean(daily)),
            "descriptive_95pct_interval": [draws[25], draws[974]],
            "method": "1000 paired moving-block draws, 20 decision dates per block; positive is better"}


def run(split: str, screen: dict) -> dict:
    history, months_by_split = read_panel()
    baseline = load_baseline(split)
    reduced = tuple(screen["kept"])
    output: dict[str, list[dict]] = defaultdict(list)
    train_errors: dict[str, list[float]] = defaultdict(list)
    epochs: list[int] = []
    stopping_epochs: list[int] = []
    for month, month_rows in sorted(months_by_split[split].items()):
        refit_date = min(row["decision_date"] for row in month_rows)
        window_start = five_calendar_years_earlier(date.fromisoformat(refit_date)).isoformat()
        current_by_industry: dict[str, list[dict]] = defaultdict(list)
        for row in month_rows:
            current_by_industry[row["industry"]].append(row)
        for industry, current in sorted(current_by_industry.items()):
            eligible = [row for row in history[industry]
                        if window_start <= row["decision_date"] < refit_date
                        and row["exit_date"] <= refit_date
                        and row["split"] in (("train", "validation") if split == "validation"
                                              else ("train", "validation", "test"))]
            if len(eligible) < 1000:
                raise ValueError(f"Short history at {refit_date} {industry}")
            x, y = arrays(eligible, FEATURES)
            xf, yf = arrays(current, FEATURES)
            xr, _ = arrays(eligible, reduced)
            xrf, _ = arrays(current, reduced)
            if any(row["exit_date"] > refit_date for row in eligible):
                raise ValueError("Incomplete training label")

            def save(name: str, future: np.ndarray, train: np.ndarray) -> None:
                if len(future) != len(current) or not np.isfinite(future).all():
                    raise ValueError(f"Bad predictions for {name}")
                for row, value, actual in zip(current, future, yf):
                    output[name].append({"decision_date": row["decision_date"],
                                         "execution_date": row["execution_date"],
                                         "exit_date": row["exit_date"],
                                         "industry": industry, "predicted": float(value),
                                         "actual": float(actual)})
                train_errors[name].extend((train - y).tolist())

            for alpha in RIDGE_GRID:
                future, train = ridge_fit(x, y, xf, alpha)
                save(f"ridge_alpha_{alpha:g}", future, train)
            for name, spec in FOREST_GRID.items():
                model = RandomForestRegressor(**spec, random_state=42, n_jobs=1)
                model.fit(x, y)
                save(f"forest_{name}", model.predict(xf), model.predict(x))
            cut = int(len(eligible) * 0.8)
            if eligible[cut - 7]["exit_date"] > eligible[cut]["decision_date"]:
                raise ValueError("Inner MLP monitor overlaps core training labels")
            future, train, best_epoch, stop_epoch = mlp_early_stop(x, y, xf)
            save("mlp_adam_early_stop", future, train)
            epochs.append(best_epoch)
            stopping_epochs.append(stop_epoch)
            future, train = mlp_fixed_adam(x, y, xf)
            save("mlp_adam_fixed_100", future, train)
            # Screening removes two features from the original model families;
            # the feature-free rolling mean is checked against its saved file.
            future, train = ridge_fit(xr, y, xrf, 1.0)
            save("reduced_ridge_alpha_1", future, train)
            spec = FOREST_GRID["original_d5_l20"]
            model = RandomForestRegressor(**spec, random_state=42, n_jobs=1)
            model.fit(xr, y)
            save("reduced_forest_d5_l20", model.predict(xrf), model.predict(xr))
            all_values, _ = model_predictions("mlp", {"hidden_layer_sizes": (8,), "alpha": 100.0},
                                               xr, y, np.vstack((xrf, xr)))
            future, train = all_values[:len(xrf)], all_values[len(xrf):]
            save("reduced_mlp_lbfgs_alpha_100", future, train)
        print(f"{split}: {month}", flush=True)

    baseline_rows = [{"decision_date": row["decision_date"], "industry": row["industry"],
                      "actual": float(row["actual_return_5d"]),
                      "predicted": float(row["predicted_return_5d"])}
                     for row in baseline.values()]
    output["rolling_mean_unchanged"] = baseline_rows
    output["reduced_rolling_mean_unchanged"] = baseline_rows
    expected_keys = set(baseline)
    results = {}
    for name, rows in sorted(output.items()):
        keys = {(row["decision_date"], row["industry"]) for row in rows}
        if len(rows) != len(baseline) or keys != expected_keys:
            raise ValueError(f"Different dates or industries for {name}")
        result = score(rows)
        if name in train_errors:
            result["mean_in_window_train_mae"] = float(np.mean(np.abs(train_errors[name])))
        result["paired_vs_rolling_mean"] = bootstrap(rows, baseline)
        results[name] = result
    return {"split": split, "results": results,
            "early_stopping": {"patience": PATIENCE, "max_epochs": MAX_EPOCHS,
                               "monitor_fraction": 0.2, "purged_core_rows": 6,
                               "chosen_epoch_min": min(epochs),
                               "chosen_epoch_median": float(np.median(epochs)),
                               "chosen_epoch_max": max(epochs),
                               "mean_stop_epoch": float(np.mean(stopping_epochs)),
                               "chosen_epochs_all": epochs}}


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in ("validation", "test"):
        raise SystemExit("Usage: complexity_robustness_study.py validation|test")
    stage = sys.argv[1]
    OUT.mkdir(parents=True, exist_ok=True)
    original_hashes_before = {str(path.relative_to(ROOT)): digest(path) for path in BASELINE_FILES}
    if stage == "validation":
        history, _ = read_panel()
        screen = screen_features(history)
        (OUT / "feature_screen.json").write_text(json.dumps(screen, indent=2) + "\n")
        result = run(stage, screen)
        (OUT / "validation_results.json").write_text(json.dumps(result, indent=2) + "\n")
        scores = result["results"]
        ridge = min(RIDGE_GRID, key=lambda a: (scores[f"ridge_alpha_{a:g}"]["mae"],
                                               scores[f"ridge_alpha_{a:g}"]["rmse"], a))
        forest = min(FOREST_GRID, key=lambda name: (scores[f"forest_{name}"]["mae"],
                                                    scores[f"forest_{name}"]["rmse"], name))
        choices = {"selected_on": "2010-2014 validation only", "ridge_alpha": ridge,
                   "forest_spec_name": forest, "forest_spec": FOREST_GRID[forest],
                   "feature_screen": screen, "mlp_rule": {
                       "solver": "adam", "hidden_layer_sizes": [8], "alpha": 100.0,
                       "patience": PATIENCE, "max_epochs": MAX_EPOCHS,
                       "monitor_loss": "MSE on chronological last 20 percent of completed training-window labels",
                       "min_delta": MIN_DELTA, "retrain_full_window_for_best_epoch": True},
                   "original_files_sha256": original_hashes_before}
        CHOICES.write_text(json.dumps(choices, indent=2) + "\n")
        print("Frozen validation selections:", json.dumps({"ridge_alpha": ridge,
              "forest_spec_name": forest, "dropped_features": screen["dropped"]}))
    else:
        if not CHOICES.exists():
            raise ValueError("Run validation before test")
        choices = json.loads(CHOICES.read_text())
        if choices["original_files_sha256"] != original_hashes_before:
            raise ValueError("Original frozen files changed since validation stage")
        result = run(stage, choices["feature_screen"])
        (OUT / "exploratory_test_results.json").write_text(json.dumps(result, indent=2) + "\n")
    original_hashes_after = {str(path.relative_to(ROOT)): digest(path) for path in BASELINE_FILES}
    if original_hashes_after != original_hashes_before:
        raise ValueError("Original files changed during robustness study")
    print(f"{stage} complete; original frozen files unchanged")


if __name__ == "__main__":
    main()
