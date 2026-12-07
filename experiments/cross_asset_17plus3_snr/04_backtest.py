"""Fixed 15% SNR forecast-input by nominal/DRO portfolio backtests."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from pathlib import Path

from policy_engine import POLICIES, run_period

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/"cross_asset_17plus3"
DATA=HERE/"data"
PERIODS=("combined_2015_2026","historical_2015_2025","short_2026")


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
        raise ValueError("SNR choices changed")
    params=json.loads(frozen.read_text())
    if params["asset_cap"]!=.15 or params["cvar_alpha"]!=.95 or params["scenario_count"]!=500:
        raise ValueError("Base protocol changed")
    selected=json.loads((HERE/"validation_policy_selection.json").read_text())
    if selected["selected_capped_policy"] not in POLICIES:
        raise ValueError("Missing validation-selected policy")
    test_audit=json.loads((HERE/"test_refit_audit.json").read_text())
    if test_audit["baseline_test_forecasts_sha256"]!=sha(HERE/"test_forecasts.csv"):
        raise ValueError("Frozen baseline forecast file changed")
    mod=load_core();mod.ASSET_CAP=.15
    panel=mod.build_panel(mod.read_daily(DATA/"mixed_returns_through_2026_09.csv"),
                          mod.read_vix(DATA/"VIXCLS_through_2026_09.csv"))
    forecasts=read(HERE/"snr_validation_forecasts.csv")+read(HERE/"snr_test_forecasts.csv")
    # Reproduce the existing 15%-cap main result using its unchanged Ridge
    # input and identical scenario construction before evaluating variants.
    sanity=run_period(panel,forecasts,params,mod,"combined_2015_2026",.001,
                      policy_names=("equal","nominal_ridge"))
    original=json.loads((PARENT/"cap15/decision_results.json").read_text())["combined_2015_2026"]
    differences={policy:{key:sanity["metrics"][policy][key]-original["metrics"][policy][key]
                         for key in ("terminal_wealth","cvar_95_net_loss","mean_l1_turnover")}
                 for policy in ("equal","nominal_ridge")}
    if any(abs(differences[policy]["terminal_wealth"])>1e-5 for policy in differences):
        raise ValueError(f"Baseline reproduction failed: {differences}")
    (HERE/"BASELINE_REPRODUCTION.json").write_text(json.dumps(differences,indent=2)+"\n")
    results={}
    for period in PERIODS:
        results[period]=run_period(panel,forecasts,params,mod,period,.001,
            save_path=HERE/f"{period}_decisions.csv")
    (HERE/"decision_results.json").write_text(json.dumps(results,indent=2)+"\n")
    sensitivity=[]
    for cost in (0,.0005,.001,.0025):
        if cost==.001:
            sensitivity.append(results["combined_2015_2026"])
        else:
            sensitivity.append(run_period(panel,forecasts,params,mod,
                "combined_2015_2026",cost,
                save_path=HERE/f"combined_cost_{round(cost*10000):02d}bp_decisions.csv"))
    (HERE/"cost_sensitivity_results.json").write_text(json.dumps(sensitivity,indent=2)+"\n")
    print(json.dumps({"selected_validation_policy":selected["selected_capped_policy"],
        "dro_radius":params["dro_radius"],"baseline_reproduction":differences,
        "test_decisions":{p:r["decision_count"] for p,r in results.items()}},indent=2))


if __name__=="__main__":main()
