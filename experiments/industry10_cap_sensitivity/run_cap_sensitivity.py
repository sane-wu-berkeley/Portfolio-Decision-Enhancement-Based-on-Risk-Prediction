"""Matched 10-industry portfolio cap sensitivity on frozen clean-rerun forecasts.

No prediction model is fitted and no parameter is selected here. Only the
long-only portfolio optimizer's single-industry upper bound changes.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import cvxpy as cp
import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
SOURCE = PROJECT / "experiments/clean_re_run"
RETURNS = PROJECT / "experiments/risk_forecast_final/data/industry_returns_through_2026_09.csv"
CAPS = {"cap20": 0.20, "cap30": 0.30, "no_cap": None}
PERIODS = ("combined_2015_2026", "historical_2015_2025", "short_2026")
MODELS = ("trailing_5d", "ridge", "gradient_boosting", "mlp", "lasso", "pca3")
POLICIES = ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge",
            "nominal_gradient_boosting", "nominal_mlp", "nominal_lasso", "nominal_pca")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def grouped_forecasts(rows: list[dict], assets: tuple[str, ...]) -> dict:
    out = {}
    for row in rows:
        out.setdefault(row["decision_date"], {})[row["industry"]] = row
    if any(set(value) != set(assets) for value in out.values()):
        raise ValueError("Incomplete forecast date")
    return out


def vector(group: dict, assets: tuple[str, ...], field: str) -> np.ndarray:
    return np.array([float(group[a][field]) for a in assets])


def empirical_cvar(net: np.ndarray, alpha: float) -> float:
    tail = max(1, math.ceil((1-alpha)*len(net)))
    return float(np.sort(-net)[-tail:].mean())


class Optimizer:
    def __init__(self, n: int, scenario_count: int, alpha: float,
                 cap: float | None, cost: float):
        self.scenario = cp.Parameter((scenario_count, n))
        self.previous = cp.Parameter(n)
        self.radius = cp.Parameter(nonneg=True)
        self.w = cp.Variable(n)
        eta = cp.Variable()
        loss = -(self.scenario @ self.w)
        cvar = eta + cp.sum(cp.pos(loss-eta))/((1-alpha)*scenario_count)
        objective = cvar + self.radius/(1-alpha)*cp.norm2(self.w)
        objective += cost*cp.norm1(self.w-self.previous)
        constraints = [self.w >= 0, cp.sum(self.w) == 1]
        if cap is not None:
            constraints.append(self.w <= cap)
        self.problem = cp.Problem(cp.Minimize(objective), constraints)

    def solve(self, scenario: np.ndarray, previous: np.ndarray, radius: float) -> np.ndarray:
        self.scenario.value = scenario
        self.previous.value = previous
        self.radius.value = radius
        self.problem.solve(solver=cp.CLARABEL, warm_start=True)
        if self.problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            raise RuntimeError(f"Portfolio solve failed: {self.problem.status}")
        weights = np.maximum(np.asarray(self.w.value).reshape(-1), 0)
        return weights / weights.sum()


def score(state: dict, alpha: float) -> dict:
    net = np.array(state["net"])
    rf = np.array(state["rf"])
    wealth = np.array(state["daily_wealth"])
    tail = empirical_cvar(net, alpha)
    excess = net-rf
    return {"decisions":len(net), "terminal_wealth":float(wealth[-1]),
            "mean_net_5d_return":float(net.mean()),
            "cvar_95_net_loss":tail,
            "mean_l1_turnover":float(np.mean(state["turnover"])),
            "daily_max_drawdown":float(np.min(wealth/np.maximum.accumulate(wealth)-1)),
            "excess_sharpe_annualized":float(np.sqrt(252/5)*excess.mean()/excess.std(ddof=1)),
            "mean_minus_half_cvar":float(net.mean()-.5*tail)}


def run_period(daily_rows: list[dict], forecasts: dict, params: dict,
               assets: tuple[str, ...], period: str, cap: float | None,
               cost: float, save_path: Path | None = None,
               policies: tuple[str, ...] = POLICIES) -> dict:
    dates = [row["date"] for row in daily_rows]
    loc = {day:i for i,day in enumerate(dates)}
    returns = np.array([[float(row[a]) for a in assets] for row in daily_rows])
    rf_daily = np.array([float(row["RF"]) for row in daily_rows])
    if period == "combined_2015_2026":
        candidates = sorted(d for d in forecasts if d >= "2015-01-01")
    elif period == "historical_2015_2025":
        candidates = sorted(d for d in forecasts if "2015-01-01" <= d < "2026-01-01"
                            and forecasts[d][assets[0]]["exit_date"] <= "2025-12-31")
    elif period == "short_2026":
        candidates = sorted(d for d in forecasts if d >= "2026-01-01")
    else:
        raise ValueError(period)
    bank = []
    for day, group in forecasts.items():
        shock = (vector(group, assets, "actual_return_5d") - vector(group, assets, "return_mean")) / \
                np.maximum(vector(group, assets, "trailing_5d"), 1e-6)
        bank.append((group[assets[0]]["exit_date"], day, shock))
    bank.sort(key=lambda item:(item[0],item[1]))
    first = next(day for day in candidates if sum(item[0] <= day for item in bank) >= params["scenario_count"])
    decisions = [day for day in candidates if day >= first][::5]
    for a,b in zip(decisions,decisions[1:]):
        if forecasts[a][assets[0]]["exit_date"] != forecasts[b][assets[0]]["execution_date"]:
            raise ValueError("Noncontiguous holdings")
    states = {policy:{"w":np.full(len(assets),1/len(assets)),"net":[],"rf":[],
                      "turnover":[],"daily_wealth":[1.0]} for policy in policies}
    opt = Optimizer(len(assets), params["scenario_count"], params["cvar_alpha"], cap, cost)
    completed=[];bankpos=0;output=[]
    for number,day in enumerate(decisions):
        while bankpos<len(bank) and bank[bankpos][0]<=day:
            completed.append(bank[bankpos][2]);bankpos+=1
        shocks=np.array(completed[-params["scenario_count"]:])
        if shocks.shape!=(params["scenario_count"],len(assets)) or (bankpos and bank[bankpos-1][0]>day):
            raise ValueError("Scenario bank has unavailable outcomes")
        group=forecasts[day]
        mu=vector(group,assets,"return_mean")
        scenarios={model:mu+shocks*vector(group,assets,model) for model in MODELS}
        execution=group[assets[0]]["execution_date"]
        exit_date=group[assets[0]]["exit_date"]
        i0,i1=loc[execution],loc[exit_date]
        if i1-i0!=5:
            raise ValueError("Wrong holding window")
        earned=np.arange(i0+1,i1+1)
        rf=float(np.prod(1+rf_daily[earned])-1)
        for policy,state in states.items():
            if policy=="equal":
                target=np.full(len(assets),1/len(assets))
            else:
                model=("trailing_5d" if policy=="nominal_trailing" else
                       "gradient_boosting" if policy=="nominal_gradient_boosting" else
                       "mlp" if policy=="nominal_mlp" else
                       "lasso" if policy=="nominal_lasso" else
                       f"pca{params['pca_components']}" if policy=="nominal_pca" else "ridge")
                radius=params["dro_radius"] if policy=="dro_ridge" else 0.0
                target=opt.solve(scenarios[model],state["w"],radius)
            turnover=float(np.abs(target-state["w"]).sum())
            before=state["daily_wealth"][-1]
            wealth=before*(1-cost*turnover)
            state["daily_wealth"].append(wealth)
            weights=target.copy()
            for j in earned:
                gross=float(weights@returns[j])
                wealth*=1+gross
                state["daily_wealth"].append(wealth)
                weights=weights*(1+returns[j])/(1+gross)
            state["w"]=weights
            state["net"].append(wealth/before-1)
            state["rf"].append(rf)
            state["turnover"].append(turnover)
            if save_path is not None:
                output.append({"period":period,"decision_date":day,"execution_date":execution,
                               "exit_date":exit_date,"policy":policy,
                               "net_five_day_return":state["net"][-1],"turnover_l1":turnover,
                               **{f"weight_{a}":float(target[i]) for i,a in enumerate(assets)}})
        if number%100==0 or number==len(decisions)-1:
            print(f"{period} cap={cap} cost={cost}: {number+1}/{len(decisions)}",flush=True)
    if save_path is not None:
        write_csv(save_path,output)
    return {"period":period,"cap":cap,"cost":cost,"first_decision":decisions[0],
            "last_exit":exit_date,"decision_count":len(decisions),
            "metrics":{policy:score(state,params["cvar_alpha"]) for policy,state in states.items()}}


def main() -> None:
    original=json.loads((SOURCE/"frozen_params.json").read_text())
    reference=json.loads((SOURCE/"test_decision_results.json").read_text())
    assets=("NoDur","Durbl","Manuf","Enrgy","HiTec","Telcm","Shops","Hlth","Utils","Other")
    sources={"frozen_params.json":digest(SOURCE/"frozen_params.json"),
             "validation_forecasts.csv":digest(SOURCE/"validation_forecasts.csv"),
             "test_forecasts.csv":digest(SOURCE/"test_forecasts.csv"),
             "industry_returns_through_2026_09.csv":digest(RETURNS)}
    (HERE/"INPUT_MANIFEST.json").write_text(json.dumps({"source_hashes":sources,
        "model_selection":"reused frozen 10-industry clean rerun",
        "radius_note":"DRO radius selected under the original 15% industry cap; held fixed for all sensitivity settings",
        "policies":POLICIES,"caps":CAPS,"no_cluster_constraint":True},indent=2)+"\n")
    daily_rows=read_csv(RETURNS)
    if daily_rows[0]["date"]!="2000-01-03" or daily_rows[-1]["date"]!="2026-09-30":
        raise ValueError("Unexpected daily data coverage")
    all_rows=read_csv(SOURCE/"validation_forecasts.csv")+read_csv(SOURCE/"test_forecasts.csv")
    forecasts=grouped_forecasts(all_rows,assets)
    # Verify the decision implementation against the original 15%-cap run.
    smoke=run_period(daily_rows,forecasts,original,assets,"combined_2015_2026",.15,.001)
    differences={}
    for policy in ("equal","nominal_trailing","nominal_ridge","dro_ridge"):
        old=reference["combined_2015_2026"]["metrics"][policy]
        new=smoke["metrics"][policy]
        differences[policy]={key:new[key]-old[key] for key in
                             ("terminal_wealth","cvar_95_net_loss","mean_l1_turnover")}
        if abs(differences[policy]["terminal_wealth"])>1e-6:
            raise ValueError(f"15%-cap reproduction failed: {policy}: {differences[policy]}")
    (HERE/"BASELINE_REPRODUCTION.json").write_text(json.dumps(differences,indent=2)+"\n")
    for name,cap in CAPS.items():
        folder=HERE/name
        folder.mkdir(exist_ok=True)
        params={**original,"asset_cap":cap,
                "cap_sensitivity_note":"Portfolio-only sensitivity; all fitted forecasts and selected settings held fixed."}
        (folder/"params.json").write_text(json.dumps(params,indent=2)+"\n")
        decisions={}
        for period in PERIODS:
            decisions[period]=run_period(daily_rows,forecasts,params,assets,period,cap,.001,
                                         folder/f"{period}_decisions.csv")
        (folder/"decision_results.json").write_text(json.dumps(decisions,indent=2)+"\n")
        costs=[]
        for cost in (0,.0005,.001,.0025):
            costs.append(run_period(daily_rows,forecasts,params,assets,"combined_2015_2026",cap,cost))
        (folder/"cost_sensitivity_results.json").write_text(json.dumps(costs,indent=2)+"\n")
    for name,path in (("frozen_params.json",SOURCE/"frozen_params.json"),
                      ("validation_forecasts.csv",SOURCE/"validation_forecasts.csv"),
                      ("test_forecasts.csv",SOURCE/"test_forecasts.csv"),
                      ("industry_returns_through_2026_09.csv",RETURNS)):
        if digest(path)!=sources[name]:
            raise ValueError("Source changed during sensitivity run")
    print("Completed matched 10-industry cap sensitivity",flush=True)


if __name__=="__main__":
    main()
