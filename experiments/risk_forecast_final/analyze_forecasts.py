"""Per-year, calibration, event, and paired forecast diagnostics."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / "risk_forecast_pilot"
MODELS = ("trailing_5d", "ridge", "gradient_boosting", "mlp")


def read(part):
    source = (HERE if part == "holdout" else PILOT) / f"{part}_forecasts.csv"
    with source.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    return rows


def score(rows):
    y = np.array([float(r["actual_volatility"]) for r in rows])
    out = {"n": len(rows), "actual_mean": float(y.mean()), "models": {}}
    for model in MODELS:
        p = np.array([float(r[model]) for r in rows])
        out["models"][model] = {
            "mae": float(np.abs(y-p).mean()),
            "rmse": float(np.sqrt(np.mean((y-p)**2))),
            "mean_prediction": float(p.mean()),
            "mean_prediction_over_actual": float(p.mean()/y.mean()),
            "qlike": float(np.mean(np.log(p*p) + y*y/(p*p)))}
    return out


def main():
    train_threshold = None
    # This threshold uses labels from the original training decade only.
    import sys
    sys.path.insert(0, str(PILOT))
    import run_forecasts
    panel, _ = run_forecasts.build_panel()
    training = [r["actual_volatility"] for r in panel if r["exit_date"] <= "2009-12-31"]
    train_threshold = float(np.quantile(training, 0.9))
    result = {"training_top_decile_volatility_threshold": train_threshold,
              "periods": {}, "by_year": {}}
    for part in ("validation", "test", "holdout"):
        rows = read(part)
        result["periods"][part] = score(rows)
        years = sorted(set(row["decision_date"][:4] for row in rows))
        for year in years:
            yr = [row for row in rows if row["decision_date"].startswith(year)]
            result["by_year"][year] = score(yr)
        y = np.array([float(r["actual_volatility"]) for r in rows])
        event = y >= train_threshold
        for model in MODELS:
            p = np.array([float(r[model]) for r in rows])
            flagged = p >= train_threshold
            tp = int(np.sum(flagged & event))
            actual_events = int(event.sum())
            result["periods"][part]["models"][model]["high_volatility_event"] = {
                "actual_events": actual_events, "flagged": int(flagged.sum()),
                "precision": (tp/int(flagged.sum()) if flagged.sum() else None),
                "recall": (tp/actual_events if actual_events else None)}
    (HERE / "forecast_diagnostics.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps({"threshold": train_threshold,
                      "holdout": result["periods"]["holdout"]}, indent=2))


if __name__ == "__main__":
    main()
