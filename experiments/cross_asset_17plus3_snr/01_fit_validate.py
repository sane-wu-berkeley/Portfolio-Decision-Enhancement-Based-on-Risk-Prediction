"""Build SNR validation forecasts from physically restricted pre-2015 inputs."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path

import numpy as np

from snr_methods import design, fit_predict, smoothed_labels

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"


def load_core():
    spec = importlib.util.spec_from_file_location("snr_model_core", HERE / "model_core.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manifest = json.loads((DATA / "RESTRICTED_INPUT_MANIFEST.json").read_text())
    for name, entry in manifest.items():
        if entry["max"] > "2014-12-31" or sha(DATA / name) != entry["sha256"]:
            raise ValueError("Restricted source failed cutoff or hash check")
    parent = json.loads((HERE / "frozen_params.json").read_text())
    mod = load_core()
    mod.ASSET_CAP = .15
    daily = mod.read_daily(DATA / "train_validation_returns.csv", "2014-12-31")
    vix = mod.read_vix(DATA / "train_validation_vix.csv", "2014-12-31")
    panel = mod.build_panel(daily, vix)
    x, changed = design(panel, mod, vix)
    smooth = smoothed_labels(panel)
    cv = mod.initial_lasso_cv(panel, x)
    if cv["selected_alpha"] != parent["lasso_alpha"]:
        raise ValueError("Training-only LASSO CV does not reproduce frozen alpha")
    original = read(HERE / "validation_forecasts.csv")
    if any(row["decision_date"] >= "2015-01-01" for row in original):
        raise ValueError("Validation forecast file includes test rows")
    radius = mod.radius_validation(panel, original)
    months = sorted({str(d)[:7] for d in panel["decision_dates"] if "2010-01-01" <= d < "2015-01-01"})
    predictions = {}
    supports = Counter()
    audit = []
    feature_names = list(mod.FEATURE_NAMES) + ["asset_indicator_"+a for a in mod.INDUSTRIES]
    for number, month in enumerate(months, 1):
        train, select, timing = mod.monthly_masks(panel, month)
        fitted, details = fit_predict(panel, train, select, x, changed, smooth,
                                      parent["ridge_alpha"], cv["selected_alpha"], mod)
        if details["smooth_latest_training_exit"] > timing["refit_T"]:
            raise ValueError("Smoothed training label exits after refit")
        for index in details["selected_feature_indices"]:
            supports[feature_names[index]] += 1
        select_positions = np.flatnonzero(select)
        for local, position in enumerate(select_positions):
            if panel["exit_dates"][position] >= "2015-01-01":
                continue
            day = str(panel["decision_dates"][position])
            for asset_index, asset in enumerate(mod.INDUSTRIES):
                predictions[(day, asset)] = {name: float(value[local, asset_index])
                    for name, value in fitted.items()}
        audit.append({**timing, **details})
        if number % 12 == 0:
            print(f"Validation monthly refits {number}/{len(months)}", flush=True)
    if len(predictions) != len(original):
        raise ValueError(f"Validation key mismatch: {len(predictions)} vs {len(original)}")
    output = []
    for row in original:
        key = (row["decision_date"], row["industry"])
        combined = (float(row["ridge"])+float(row["lasso"])+
                    float(row[f"pca{parent['pca_components']}"])+float(row["mlp"]))/4
        output.append({**row, **predictions[key], "pca_ridge": row[f"pca{parent['pca_components']}"],
                       "combination": combined})
    mod.save_csv(HERE / "snr_validation_forecasts.csv", output)
    selected = {"asset_cap": .15, "ridge_alpha": parent["ridge_alpha"],
        "lasso_alpha": cv["selected_alpha"], "pca_components": parent["pca_components"],
        "dro_radius": radius["selected_radius"], "cvar_alpha": .95,
        "base_cost": .001, "scenario_count": 500,
        "asset_count": mod.N_ASSETS, "assets": mod.INDUSTRIES,
        "combination_weights": {model:.25 for model in ("ridge","lasso","pca_ridge","mlp")},
        "label_smoothing": "Training target is mean of v[t-4],...,v[t]; all five exits <= refit T. Evaluation uses original v[t].",
        "scaled_features": "Past 5/20-day mean return divided by matching RMS; log VIX level replaced by 20-day log change; existing 5-day log VIX change retained.",
        "sparse_screen": "LASSO alpha from four expanding time-series folds in 2000-2009; re-fit LASSO within each trailing five-year month, then Ridge on nonzero features.",
        "radius_selection": "15% cap; baseline Ridge validation utility only; same radius for all methods",
        "selection_input_max_date": "2014-12-31",
        "restricted_input_sha256": {name:entry["sha256"] for name,entry in manifest.items()},
        "baseline_validation_forecast_sha256": sha(HERE / "validation_forecasts.csv"),
        "baseline_frozen_params_sha256": sha(HERE / "frozen_params.json")}
    payload = json.dumps(selected, indent=2)+"\n"
    (HERE / "frozen_snr_params.json").write_text(payload)
    (HERE / "frozen_snr_params.sha256").write_text(hashlib.sha256(payload.encode()).hexdigest()+"\n")
    (HERE / "validation_selection.json").write_text(json.dumps({
        "lasso_training_cv": cv, "ridge_and_pca_inherited_from_pre2015_validation": True,
        "radius_15pct_validation": radius,
        "feature_support_months": dict(supports),
        "monthly_support_and_timing": audit,
        "validation_forecast_rows": len(output)}, indent=2)+"\n")
    print(json.dumps({"radius": selected["dro_radius"], "lasso_alpha": selected["lasso_alpha"],
                      "validation_rows": len(output), "support_months": dict(supports)}, indent=2))


if __name__ == "__main__":
    main()
