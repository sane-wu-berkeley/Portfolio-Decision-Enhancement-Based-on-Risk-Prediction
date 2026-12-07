"""Post-hoc feature ablation; Ridge architecture and penalty remain fixed."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / "risk_forecast_pilot"
sys.path.insert(0, str(HERE))
import run_holdout_forecasts as source


def main():
    rows, _ = source.build_panel()
    dates = np.array([r["decision_date"] for r in rows])
    exits = np.array([r["exit_date"] for r in rows])
    actual = np.array([r["actual_volatility"] for r in rows])
    features = np.array([r["features"][:-2] for r in rows])
    onehot = np.eye(10)[[r["industry_index"] for r in rows]]
    x = np.column_stack((features, onehot))
    pred = np.full(len(rows), np.nan)
    months = sorted(set(d[:7] for d in dates if d >= "2010-01-01"))
    for month in months:
        start = month+"-01"
        lookback = f"{int(month[:4])-5:04d}{month[4:]}-01"
        training = (dates >= lookback) & (exits < start)
        select = np.char.startswith(dates.astype(str), month)
        if not select.any(): continue
        scaler = StandardScaler().fit(x[training])
        fit = Ridge(alpha=100.0).fit(scaler.transform(x[training]),
                                     np.log(np.maximum(actual[training],1e-6)))
        pred[select] = np.exp(fit.predict(scaler.transform(x[select])))
    result = {}
    for part in ("validation","test","holdout"):
        path = (HERE if part=="holdout" else PILOT)/f"{part}_forecasts.csv"
        with path.open(newline="") as handle:
            other = list(csv.DictReader(handle))
        ix = {(r["decision_date"],r["industry"]):j for j,r in enumerate(rows)}
        loc = np.array([ix[r["decision_date"],r["industry"]] for r in other])
        y = actual[loc]; no_vix = pred[loc]
        with_vix = np.array([float(r["ridge"]) for r in other])
        if not np.isfinite(no_vix).all(): raise ValueError("Missing ablation prediction")
        daily_gain = {}
        for r,a,b,c in zip(other,y,no_vix,with_vix):
            daily_gain.setdefault(r["decision_date"],[]).append(abs(a-b)-abs(a-c))
        gains = np.array([np.mean(v) for v in daily_gain.values()])
        rng = np.random.default_rng(42); n=len(gains); boot=[]
        for _ in range(2000):
            starts=rng.integers(n,size=int(np.ceil(n/20)))
            ix_b=np.concatenate([(np.arange(20)+s)%n for s in starts])[:n]
            boot.append(gains[ix_b].mean())
        result[part] = {"n":len(y),"ridge_without_vix_mae":float(np.mean(abs(y-no_vix))),
                        "ridge_with_vix_mae":float(np.mean(abs(y-with_vix))),
                        "vix_mae_gain_paired_block_ci":[float(gains.mean()),
                            *[float(z) for z in np.quantile(boot,[.025,.975])]]}
    (HERE/"vix_ablation_results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__": main()
