"""Post-hoc robustness: compare frozen ML forecasts with two causal risk baselines."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / "risk_forecast_pilot"
INDUSTRIES = ("NoDur", "Durbl", "Manuf", "Enrgy", "HiTec", "Telcm", "Shops", "Hlth", "Utils", "Other")


def main() -> None:
    with (HERE / "data/industry_returns_through_2026_09.csv").open(newline="") as handle:
        daily = list(csv.DictReader(handle))
    dates = [r["date"] for r in daily]
    returns = np.array([[float(r[i]) for i in INDUSTRIES] for r in daily])
    index = {d: j for j, d in enumerate(dates)}
    # Daily EWMA variance through the current close; 60-day initialization.
    var = np.zeros_like(returns)
    var[59] = np.mean(returns[:60]**2, axis=0)
    for j in range(60, len(dates)):
        var[j] = .94 * var[j-1] + .06 * returns[j]**2
    report = {}
    for part in ("validation", "test", "holdout"):
        path = (HERE if part == "holdout" else PILOT) / f"{part}_forecasts.csv"
        with path.open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        values = {name: [] for name in ("trailing_5d", "ewma_094", "mean_rms_5_20_60", "ridge")}
        actual = []
        diff_by_date = {}
        for row in rows:
            j = index[row["decision_date"]]
            i = INDUSTRIES.index(row["industry"])
            rms = [float(np.sqrt(np.mean(returns[j-h+1:j+1, i]**2))) for h in (5,20,60)]
            pred = {"trailing_5d": rms[0], "ewma_094": float(np.sqrt(var[j,i])),
                    "mean_rms_5_20_60": float(np.mean(rms)), "ridge": float(row["ridge"])}
            y = float(row["actual_volatility"])
            actual.append(y)
            for name in values: values[name].append(pred[name])
            diff_by_date.setdefault(row["decision_date"], []).append(
                (abs(y-pred["mean_rms_5_20_60"])-abs(y-pred["ridge"]),
                 abs(y-pred["ewma_094"])-abs(y-pred["ridge"])))
        y = np.array(actual)
        scores = {name: {"mae": float(np.mean(abs(y-np.array(p)))),
                         "rmse": float(np.sqrt(np.mean((y-np.array(p))**2)))}
                  for name,p in values.items()}
        d = np.array([np.mean(v,axis=0) for v in diff_by_date.values()])
        rng = np.random.default_rng(42)
        boot = np.zeros((2000,2))
        n = len(d)
        for b in range(2000):
            starts = rng.integers(n,size=int(np.ceil(n/20)))
            ix = np.concatenate([(np.arange(20)+s)%n for s in starts])[:n]
            boot[b] = d[ix].mean(axis=0)
        report[part] = {"status":"post-hoc comparator, not a model selection exercise",
                        "scores": scores,
                        "ridge_mae_gain_over_simple_har": [float(d[:,0].mean()),
                            *[float(x) for x in np.quantile(boot[:,0],[.025,.975])]],
                        "ridge_mae_gain_over_ewma": [float(d[:,1].mean()),
                            *[float(x) for x in np.quantile(boot[:,1],[.025,.975])]]}
    (HERE / "strong_baselines_results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main()
