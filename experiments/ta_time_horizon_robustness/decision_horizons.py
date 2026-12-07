"""Exploratory, matched-calendar horizon backtests by asset universe.

Reconstructs causal h-day risk forecasts with pre-2015 selected Ridge alpha.
At close t a target is chosen from known weights/data; at close t+1 the trade
executes after the day's return. All daily returns, including bridge days, are
credited to the old holdings. The next decision can precede the current trade's
last earned day; this event order prevents seeing that last return in advance.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import cvxpy as cp
import numpy as np

import run_robustness as core

HERE=Path(__file__).resolve().parent


class Optimizer:
    def __init__(self):
        assets=len(core.ASSETS)
        self.scenario=cp.Parameter((core.SCENARIOS,assets))
        self.previous=cp.Parameter(assets)
        self.w=cp.Variable(assets)
        eta=cp.Variable()
        z=cp.Variable(core.SCENARIOS,nonneg=True)
        loss=-(self.scenario@self.w)
        objective=eta+cp.sum(z)/(.05*core.SCENARIOS)+core.COST*cp.norm1(self.w-self.previous)
        self.problem=cp.Problem(cp.Minimize(objective),[
            self.w>=0,self.w<=core.CAP,cp.sum(self.w)==1,z>=loss-eta])

    def solve(self,scenario,previous):
        self.scenario.value=scenario
        self.previous.value=previous
        self.problem.solve(solver=cp.CLARABEL,warm_start=True)
        if self.problem.status not in (cp.OPTIMAL,cp.OPTIMAL_INACCURATE):
            raise RuntimeError(self.problem.status)
        w=np.maximum(np.asarray(self.w.value).ravel(),0)
        return w/w.sum()


def cvar(loss,alpha=.95):
    n=max(1,math.ceil((1-alpha)*len(loss)))
    return float(np.sort(loss)[-n:].mean())


def run_h(h,p,forecast,first,end):
    dates=p["daily_dates"]
    date_map={str(d):j for j,d in enumerate(dates)}
    forecasts={r["date"]:r for r in forecast}
    first_j=date_map[first]
    end_j=date_map[end]
    decisions=[]
    for j in range(first_j,end_j,h):
        if j+1+h<=end_j:
            d=str(dates[j])
            if d not in forecasts: raise ValueError(f"Missing forecast {h} {d}")
            decisions.append(j)
    # The common endpoint is exactly an execution/exit date for each h.
    if decisions[-1]+1+h!=end_j:raise ValueError(f"Misaligned {h}-day endpoint")
    decision_set=set(decisions)
    optim=Optimizer()
    assets=len(core.ASSETS)
    policies=("equal","nominal_trailing","nominal_ridge","nominal_mlp") if "mlp" in forecasts[first] else ("equal","nominal_trailing","nominal_ridge")
    states={name:{"w":np.full(assets,1/assets),"wealth":1.,"daily":[1.],"turnover":0.,
                  "trades":0,"cost_paid":0.,"pending":None,"decisions":[]} for name in policies}
    for j in range(first_j,end_j+1):
        if j>first_j:
            r=p["daily_returns"][j]
            for s in states.values():
                gross=float(s["w"]@r)
                s["wealth"]*=1+gross
                s["w"]=s["w"]*(1+r)/(1+gross)
                if s["pending"] is not None:
                    target=s["pending"]
                    traded=float(np.abs(target-s["w"]).sum())
                    paid=core.COST*traded
                    s["wealth"]*=1-paid
                    s["cost_paid"]+=paid
                    s["turnover"]+=traded
                    s["trades"]+=1
                    s["w"]=target
                    s["pending"]=None
                s["daily"].append(s["wealth"])
        if j not in decision_set:continue
        d=str(dates[j]); row=forecasts[d]
        # Only completed labels as of decision close, using the most recent
        # 500 historical whole-industry vectors from the five-year lookback.
        start=core.years_before(d,5)
        eligible=np.where((p["dates"]>=start)&(p["exit"]<=d))[0]
        eligible=eligible[-core.SCENARIOS:]
        if len(eligible)<core.SCENARIOS:raise ValueError(f"Insufficient past scenarios at {d}")
        past=p["realized"][eligible]
        residual=(past-past.mean(axis=0))/np.maximum(p["baseline"][eligible],1e-4)
        # Keep the empirical dependence: each row is a simultaneous vector.
        mu=row["mu"]
        for name,s in states.items():
            if name=="equal":target=np.full(assets,1/assets)
            else:
                risk=row["base"] if name=="nominal_trailing" else row["mlp"] if name=="nominal_mlp" else row["ridge"]
                scenario=mu+residual*np.maximum(risk,1e-4)
                target=optim.solve(scenario,s["w"])
            s["pending"]=target
            s["decisions"].append(d)
        if len(states["equal"]["decisions"])%100==0:
            print(f"h={h} decisions {len(states['equal']['decisions'])}/{len(decisions)}",flush=True)
    years=(end_j-first_j)/252
    result={};daily_rows=[]
    for name,s in states.items():
        if s["pending"] is not None:raise ValueError("Unexecuted final target")
        wealth=np.array(s["daily"])
        daily_net=wealth[1:]/wealth[:-1]-1
        rf=p["rf"][first_j+1:end_j+1]
        excess=daily_net-rf
        # Start at the common first execution close, then use non-overlapping
        # 20-day wealth changes; the initial bridge day is excluded here.
        twenty=wealth[21::20]/wealth[1:-20:20]-1
        result[name]={"decisions":len(s["decisions"]),"trades":s["trades"],
            "start":first,"end":end,"terminal_wealth":float(wealth[-1]),
            "cagr":float(wealth[-1]**(1/years)-1),
            "annualized_excess_sharpe":float(np.sqrt(252)*excess.mean()/excess.std(ddof=1)),
            "max_drawdown":float(np.min(wealth/np.maximum.accumulate(wealth)-1)),
            "cvar_95_20day_net_loss":cvar(-twenty),
            "annual_l1_turnover":float(s["turnover"]/years),
            "annual_cost_fraction":float(s["cost_paid"]/years)}
        for k,j in enumerate(range(first_j,end_j+1)):
            daily_rows.append({"horizon":h,"policy":name,"date":str(dates[j]),"wealth":wealth[k]})
    return result,daily_rows


def main():
    global HERE
    arg=argparse.ArgumentParser()
    arg.add_argument("--universe",choices=("industry10","industry17","industry10_plus3","industry17_plus3"),default="industry10")
    args=arg.parse_args()
    core.configure(args.universe)
    HERE=core.HERE
    selection=json.loads((HERE/"selection.json").read_text())
    dates,returns,rf,vix=core.read_input(False)
    first=str(dates[np.searchsorted(dates,"2015-01-01")])
    first_j=int(np.searchsorted(dates,first))
    max_end=int(np.searchsorted(dates,"2026-09-30"))
    # LCM(1,2,5,10,15,20,30)=60, so every holding rule ends on this close.
    end_j=first_j+1+60*((max_end-first_j-1)//60)
    end=str(dates[end_j])
    print("Common calendar",first,end,flush=True)
    result={"design":{"universe":core.UNIVERSE,"assets":list(core.ASSETS),"start":first,"end":end,"scenario_count":core.SCENARIOS,
                       "cost_per_l1":core.COST,"single_asset_cap":core.CAP,
                       "cvar_alpha":.95,"status":"exploratory"},"horizons":{}}
    all_daily=[]
    for h in core.HORIZONS:
        p=core.panel(dates,returns,rf,vix,h)
        alpha=selection["horizons"][str(h)]["alpha"]
        forecast,_=core.monthly_forecasts(p,first,end,5,alpha)
        forecast=[x for x in forecast if x["exit"]<=end]
        r,d=run_h(h,p,forecast,first,end)
        result["horizons"][str(h)]=r;all_daily.extend(d)
        (HERE/"decision_horizon_results.json").write_text(json.dumps(result,indent=2)+"\n")
        print("done horizon",h,r,flush=True)
    with (HERE/"decision_horizon_daily_wealth.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["horizon","policy","date","wealth"])
        w.writeheader();w.writerows(all_daily)


if __name__=="__main__":main()
