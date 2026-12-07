"""Matched nominal-CVaR decision test with the fixed backpropagation MLP."""
from __future__ import annotations

import argparse
import csv
import json

import numpy as np

import run_robustness as core
import decision_horizons as decisions


def read_mlp(path):
    grouped={}
    with path.open(newline="") as f:
        for r in csv.DictReader(f):
            if r["study"]!="horizon":continue
            key=(int(r["horizon"]),r["date"])
            grouped.setdefault(key,{})[r["asset"]]=float(r["mlp_rms"])
    out={}
    for key,group in grouped.items():
        if set(group)!=set(core.ASSETS):raise ValueError(f"Incomplete MLP vector {key}")
        out[key]=np.array([group[a] for a in core.ASSETS])
    return out


def main():
    arg=argparse.ArgumentParser()
    arg.add_argument("--universe",choices=("industry10","industry17","industry10_plus3","industry17_plus3"),required=True)
    args=arg.parse_args();core.configure(args.universe)
    out=core.HERE/"mlp_backprop"
    frozen=json.loads((core.HERE/"selection.json").read_text())
    mlp=read_mlp(out/"evaluation_forecasts.csv")
    dates,returns,rf,vix=core.read_input(False)
    first=str(dates[np.searchsorted(dates,"2015-01-01")])
    first_j=int(np.searchsorted(dates,first))
    max_end=int(np.searchsorted(dates,"2026-09-30"))
    end_j=first_j+1+60*((max_end-first_j-1)//60)
    end=str(dates[end_j])
    result={"universe":core.UNIVERSE,"start":first,"end":end,"cost_per_l1":core.COST,
            "cap":core.CAP,"cvar_alpha":.95,"scenarios":core.SCENARIOS,
            "status":"exploratory","horizons":{}}
    wealth=[]
    for h in core.HORIZONS:
        p=core.panel(dates,returns,rf,vix,h)
        alpha=frozen["horizons"][str(h)]["alpha"]
        forecasts,_=core.monthly_forecasts(p,first,end,5,alpha)
        forecasts=[x for x in forecasts if x["exit"]<=end]
        for row in forecasts:
            row["mlp"]=mlp[(h,row["date"])]
        metrics,daily=decisions.run_h(h,p,forecasts,first,end)
        result["horizons"][str(h)]=metrics
        wealth.extend(daily)
        (out/"decision_results.json").write_text(json.dumps(result,indent=2)+"\n")
        print("completed",core.UNIVERSE,h,"MLP wealth",metrics["nominal_mlp"]["terminal_wealth"],flush=True)
    with (out/"decision_daily_wealth.csv").open("w",newline="") as f:
        wr=csv.DictWriter(f,fieldnames=("horizon","policy","date","wealth"))
        wr.writeheader();wr.writerows(wealth)


if __name__=="__main__":main()
