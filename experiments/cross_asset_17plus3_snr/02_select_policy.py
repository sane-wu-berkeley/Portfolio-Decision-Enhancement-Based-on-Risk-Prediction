"""Select comparison policy on 2010–2014 validation decisions only."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from pathlib import Path

from policy_engine import POLICIES, run_period

HERE = Path(__file__).resolve().parent


def load_core():
    spec=importlib.util.spec_from_file_location("snr_model_core",HERE/"model_core.py")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def read(path):
    with path.open(newline="") as stream:return list(csv.DictReader(stream))


def main():
    frozen=HERE/"frozen_snr_params.json"
    if hashlib.sha256(frozen.read_bytes()).hexdigest()!=(HERE/"frozen_snr_params.sha256").read_text().strip():
        raise ValueError("Frozen choices changed")
    params=json.loads(frozen.read_text())
    mod=load_core();mod.ASSET_CAP=.15
    panel=mod.build_panel(mod.read_daily(HERE/"data/train_validation_returns.csv","2014-12-31"),
                          mod.read_vix(HERE/"data/train_validation_vix.csv","2014-12-31"))
    val=read(HERE/"snr_validation_forecasts.csv")
    result=run_period(panel,val,params,mod,"validation",params["base_cost"],
                      save_path=HERE/"validation_decisions.csv")
    candidate=[p for p in POLICIES if p!="equal"]
    selected=max(candidate,key=lambda p:(result["metrics"][p]["mean_minus_half_cvar"],-candidate.index(p)))
    output={"selection_period":"2012-2014 validation decisions with 500 completed scenarios",
            "selection_metric":"mean net five-day return minus one-half observed CVaR at 95%",
            "selected_capped_policy":selected,
            "validation_result":result,
            "test_data_accessed":False}
    (HERE/"validation_policy_selection.json").write_text(json.dumps(output,indent=2)+"\n")
    print(json.dumps({"selected":selected,"decisions":result["decision_count"],
                      "validation_utility":result["metrics"][selected]["mean_minus_half_cvar"]},indent=2))


if __name__=="__main__":main()
