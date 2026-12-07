"""Monthly 2015–2026 SNR forecasts with pre-2015 frozen choices."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path

import numpy as np

from snr_methods import design, fit_predict, smoothed_labels

HERE=Path(__file__).resolve().parent
DATA=HERE/"data"


def load_core():
    spec=importlib.util.spec_from_file_location("snr_model_core",HERE/"model_core.py")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def read(path):
    with path.open(newline="") as stream:return list(csv.DictReader(stream))


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    frozen=HERE/"frozen_snr_params.json"
    if sha(frozen)!=(HERE/"frozen_snr_params.sha256").read_text().strip():
        raise ValueError("Frozen SNR choices changed")
    params=json.loads(frozen.read_text())
    if params["selection_input_max_date"]!="2014-12-31":
        raise ValueError("Invalid selection cutoff")
    for name, expected in params["restricted_input_sha256"].items():
        if sha(DATA/name)!=expected:raise ValueError("Restricted input changed")
    if sha(HERE/"validation_forecasts.csv")!=params["baseline_validation_forecast_sha256"]:
        raise ValueError("Baseline validation forecasts changed")
    if sha(HERE/"frozen_params.json")!=params["baseline_frozen_params_sha256"]:
        raise ValueError("Baseline frozen choices changed")
    if not (HERE/"validation_policy_selection.json").exists():
        raise ValueError("Validation policy choice must precede test")
    mod=load_core();mod.ASSET_CAP=.15
    daily=mod.read_daily(DATA/"mixed_returns_through_2026_09.csv")
    vix=mod.read_vix(DATA/"VIXCLS_through_2026_09.csv")
    panel=mod.build_panel(daily,vix)
    x,changed=design(panel,mod,vix)
    smooth=smoothed_labels(panel)
    original=read(HERE/"test_forecasts.csv")
    if any(row["decision_date"]<"2015-01-01" for row in original):
        raise ValueError("Baseline test file includes pre-2015 rows")
    months=sorted({str(day)[:7] for day in panel["decision_dates"] if day>="2015-01-01"})
    predictions={};audit=[];support=Counter()
    feature_names=list(mod.FEATURE_NAMES)+["asset_indicator_"+a for a in mod.INDUSTRIES]
    for number,month in enumerate(months,1):
        train,select,timing=mod.monthly_masks(panel,month)
        fitted,details=fit_predict(panel,train,select,x,changed,smooth,
                                   params["ridge_alpha"],params["lasso_alpha"],mod)
        if details["smooth_latest_training_exit"]>timing["refit_T"]:
            raise ValueError("Smoothed label looks beyond refit date")
        if timing["train_feature_max"]>timing["T_minus_2_trading_days"]:
            raise ValueError("Training feature timing violation")
        audit.append({**timing,**details})
        for index in details["selected_feature_indices"]:support[feature_names[index]]+=1
        for local,position in enumerate(np.flatnonzero(select)):
            if panel["exit_dates"][position]>="2026-10-01":continue
            day=str(panel["decision_dates"][position])
            for asset_index,asset in enumerate(mod.INDUSTRIES):
                predictions[(day,asset)]={name:float(value[local,asset_index])
                    for name,value in fitted.items()}
        if number%12==0 or number==len(months):
            print(f"Test monthly refits {number}/{len(months)}",flush=True)
    if len(predictions)!=len(original):
        raise ValueError(f"Test key mismatch {len(predictions)} vs {len(original)}")
    output=[]
    for row in original:
        key=(row["decision_date"],row["industry"])
        combined=(float(row["ridge"])+float(row["lasso"])+
                  float(row[f"pca{params['pca_components']}"])+float(row["mlp"]))/4
        output.append({**row,**predictions[key],
                       "pca_ridge":row[f"pca{params['pca_components']}"],
                       "combination":combined})
    mod.save_csv(HERE/"snr_test_forecasts.csv",output)
    (HERE/"test_refit_audit.json").write_text(json.dumps({"monthly_refits":len(months),
        "forecast_rows":len(output),"monthly_timing_and_support":audit,
        "feature_support_months":dict(support),
        "baseline_test_forecasts_sha256":sha(HERE/"test_forecasts.csv")},indent=2)+"\n")
    print(json.dumps({"test_rows":len(output),"monthly_refits":len(months),
                      "feature_support_months":dict(support)},indent=2))


if __name__=="__main__":main()
