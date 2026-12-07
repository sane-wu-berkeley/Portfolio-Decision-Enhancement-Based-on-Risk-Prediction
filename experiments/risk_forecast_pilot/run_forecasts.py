"""Monthly walk-forward feasibility run for the revised Team 5 risk proposal.

Only the saved 2000--2025 industry returns and VIX through 2025 are read.
No new data from 2026 are touched. Run ``python run_forecasts.py validation``
and then ``python run_forecasts.py test``. The latter is exploratory because
the old project already inspected 2015--2025.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import warnings
from datetime import date
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RETURNS = ROOT / "data/processed/industry_returns_daily.csv"
VIX = HERE / "data/VIXCLS_through_2025.csv"
INDUSTRIES = ("NoDur", "Durbl", "Manuf", "Enrgy", "HiTec", "Telcm",
              "Shops", "Hlth", "Utils", "Other")
MODEL_NAMES = ("trailing_5d", "ridge", "gradient_boosting", "mlp")


def build_panel() -> tuple[list[dict], dict]:
    with RETURNS.open(newline="") as handle:
        daily = list(csv.DictReader(handle))
    with VIX.open(newline="") as handle:
        vix_raw = {row["observation_date"]: row["VIXCLS"]
                   for row in csv.DictReader(handle)}
    dates = [row["date"] for row in daily]
    industry = np.asarray([[float(row[name]) for name in INDUSTRIES]
                           for row in daily], dtype=float)
    market = industry.mean(axis=1)
    vix = np.full(len(dates), np.nan)
    last = np.nan
    missing = 0
    for t, day in enumerate(dates):
        raw = vix_raw.get(day, ".")
        if raw not in ("", "."):
            last = float(raw)
        else:
            missing += 1
        vix[t] = last
    if not np.isfinite(vix).all():
        raise ValueError("VIX missing before its first observed value")
    records: list[dict] = []
    for t in range(60, len(dates) - 6):
        past_market = market[t - 59:t + 1]
        market_vols = [np.sqrt(np.mean(past_market[-window:] ** 2))
                       for window in (5, 20, 60)]
        vix_change = np.log(vix[t] / vix[t - 5])
        for i, name in enumerate(INDUSTRIES):
            past = industry[t - 59:t + 1, i]
            industry_vols = [np.sqrt(np.mean(past[-window:] ** 2))
                             for window in (5, 20, 60)]
            features = [*np.log(np.maximum(industry_vols, 1e-6)),
                        *np.log(np.maximum(market_vols, 1e-6)),
                        float(np.mean(past[-5:])), float(np.mean(past[-20:])),
                        float(np.mean(np.minimum(past[-20:], 0) ** 2)),
                        float(np.log(vix[t])), float(vix_change)]
            actual = float(np.sqrt(np.mean(industry[t + 2:t + 7, i] ** 2)))
            records.append({"decision_date": dates[t], "execution_date": dates[t + 1],
                            "exit_date": dates[t + 6], "industry": name,
                            "industry_index": i, "features": features,
                            "actual_volatility": actual,
                            "trailing_5d": industry_vols[0]})
    meta = {"source_rows": len(daily), "vix_missing_at_industry_dates_forward_filled": missing,
            "source_vix_sha256": hashlib.sha256(VIX.read_bytes()).hexdigest(),
            "panel_rows": len(records), "first_date": dates[0], "last_date": dates[-1]}
    return records, meta


def date_masks(records: list[dict], period: str) -> tuple[np.ndarray, np.ndarray]:
    start, end = (("2010-01-01", "2015-01-01") if period == "validation"
                  else ("2015-01-01", "2026-01-01"))
    decision = np.asarray([row["decision_date"] for row in records])
    return decision >= start, decision < end


def block_interval(actual: np.ndarray, left: np.ndarray, right: np.ndarray,
                   block: int = 20, seed: int = 42) -> tuple[float, float, float]:
    # One paired value per decision date retains all ten industries together.
    gain_by_date = (np.abs(actual - left) - np.abs(actual - right)).reshape(-1, 10).mean(axis=1)
    n = len(gain_by_date)
    rng = np.random.default_rng(seed)
    samples = []
    for _ in range(2000):
        starts = rng.integers(0, n, size=(n + block - 1) // block)
        index = np.concatenate([np.arange(start, start + block) % n for start in starts])[:n]
        samples.append(float(np.mean(gain_by_date[index])))
    return (float(gain_by_date.mean()), *np.quantile(samples, (0.025, 0.975)).tolist())


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    p = np.maximum(p, 1e-6)
    return {"n": len(y), "mae": float(mean_absolute_error(y, p)),
            "rmse": float(np.sqrt(mean_squared_error(y, p))),
            "qlike": float(np.mean(np.log(p ** 2) + y ** 2 / p ** 2))}


def run(period: str) -> None:
    if period not in ("validation", "test"):
        raise ValueError("Use validation or test")
    rows, meta = build_panel()
    features = np.asarray([row["features"] for row in rows])
    industry = np.asarray([row["industry_index"] for row in rows])
    dates = np.asarray([row["decision_date"] for row in rows])
    exits = np.asarray([row["exit_date"] for row in rows])
    actual = np.asarray([row["actual_volatility"] for row in rows])
    one_hot = np.eye(10)[industry]
    linear_features = np.column_stack((features, one_hot))
    tree_features = np.column_stack((features, industry))
    after_start, before_end = date_masks(rows, period)
    period_end = "2015-01-01" if period == "validation" else "2026-01-01"
    selected = after_start & before_end & (exits < period_end)
    months = sorted(set(day[:7] for day in dates[selected]))
    predictions = {name: np.full(len(rows), np.nan) for name in MODEL_NAMES}
    predictions["trailing_5d"] = np.asarray([row["trailing_5d"] for row in rows])
    training_sizes = []
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=ConvergenceWarning)
        for number, month in enumerate(months):
            start = month + "-01"
            lookback = f"{int(month[:4]) - 5:04d}{month[4:]}-01"
            training = (dates >= lookback) & (exits < start)
            prediction = np.char.startswith(dates.astype(str), month)
            training_sizes.append(int(training.sum()))
            if training.sum() < 5000:
                raise ValueError(f"Insufficient completed training labels at {month}")
            target = np.log(np.maximum(actual[training], 1e-6))

            scaler = StandardScaler().fit(linear_features[training])
            x_train = scaler.transform(linear_features[training])
            x_pred = scaler.transform(linear_features[prediction])
            ridge = Ridge(alpha=100.0).fit(x_train, target)
            predictions["ridge"][prediction] = np.exp(ridge.predict(x_pred))

            boosted = HistGradientBoostingRegressor(
                max_iter=100, max_leaf_nodes=15, min_samples_leaf=80,
                l2_regularization=10.0, categorical_features=[len(features[0])],
                random_state=42).fit(tree_features[training], target)
            predictions["gradient_boosting"][prediction] = np.exp(
                boosted.predict(tree_features[prediction]))

            mlp = MLPRegressor(hidden_layer_sizes=(16,), alpha=10.0, max_iter=120,
                               early_stopping=True, validation_fraction=0.1,
                               n_iter_no_change=8, random_state=42).fit(x_train, target)
            predictions["mlp"][prediction] = np.exp(mlp.predict(x_pred))
            if number % 12 == 0 or number + 1 == len(months):
                print(f"{period}: fitted {number + 1}/{len(months)} months; current {month}",
                      flush=True)

    if not all(np.isfinite(predictions[name][selected]).all() for name in MODEL_NAMES):
        raise ValueError("Missing or nonfinite forecast")
    report = {"period": period, "status": "exploratory" if period == "test" else "validation",
              "data_audit": meta, "decision_timing": "features through t; execute t+1; earned returns t+2 through t+6",
              "model_parameters": {"ridge_alpha": 100.0, "hgb_max_iter": 100,
                                   "hgb_max_leaf_nodes": 15, "mlp_hidden": 16,
                                   "mlp_alpha": 10.0, "mlp_max_iter": 120},
              "monthly_refits": len(months), "training_size_min": min(training_sizes),
              "training_size_max": max(training_sizes),
              "metrics": {name: metrics(actual[selected], predictions[name][selected])
                          for name in MODEL_NAMES}, "paired_mae_improvement": {}}
    for name in MODEL_NAMES[1:]:
        report["paired_mae_improvement"][f"{name}_vs_trailing_5d"] = block_interval(
            actual[selected], predictions["trailing_5d"][selected], predictions[name][selected])
        if name != "ridge":
            report["paired_mae_improvement"][f"{name}_vs_ridge"] = block_interval(
                actual[selected], predictions["ridge"][selected], predictions[name][selected])
    HERE.mkdir(parents=True, exist_ok=True)
    report_path = HERE / f"{period}_metrics.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    pred_path = HERE / f"{period}_forecasts.csv"
    with pred_path.open("w", newline="") as handle:
        fields = ["decision_date", "execution_date", "exit_date", "industry",
                  "actual_volatility", *MODEL_NAMES]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for j in np.where(selected)[0]:
            writer.writerow({**{key: rows[j][key] for key in fields[:5]},
                             **{name: float(predictions[name][j]) for name in MODEL_NAMES}})
    print(json.dumps({"period": period, "metrics": report["metrics"],
                      "paired_mae_improvement": report["paired_mae_improvement"]}, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
