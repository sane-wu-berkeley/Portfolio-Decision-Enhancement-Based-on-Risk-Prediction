"""Matched 15%-cap mean-CVaR/DRO backtest on saved risk forecasts."""
from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np

from snr_methods import ALL_RISK_INPUTS

POLICIES = ("equal",) + tuple(f"nominal_{m}" for m in ALL_RISK_INPUTS) + \
    tuple(f"dro_{m}" for m in ALL_RISK_INPUTS)


def score(state: dict, alpha: float) -> dict:
    net = np.asarray(state["net"])
    rf = np.asarray(state["rf"])
    wealth = np.asarray(state["daily_wealth"])
    tail = max(1, math.ceil((1-alpha)*len(net)))
    cvar = float(np.sort(-net)[-tail:].mean())
    excess = net-rf
    return {"decisions":len(net), "terminal_wealth":float(wealth[-1]),
            "mean_net_5d_return":float(net.mean()),
            "cvar_95_net_loss":cvar,
            "mean_l1_turnover":float(np.mean(state["turnover"])),
            "daily_max_drawdown":float(np.min(wealth/np.maximum.accumulate(wealth)-1)),
            "excess_sharpe_annualized":float(np.sqrt(252/5)*excess.mean()/excess.std(ddof=1)),
            "mean_minus_half_cvar":float(net.mean()-.5*cvar)}


def save_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)


def run_period(panel: dict, forecast_rows: list[dict], params: dict, mod,
               period: str, cost: float, save_path: Path | None = None,
               policy_names=POLICIES) -> dict:
    if params["asset_cap"] != .15 or mod.ASSET_CAP != .15:
        raise ValueError("This experiment requires fixed 15% cap")
    if params["scenario_count"] != mod.SCENARIO_COUNT or params["cvar_alpha"] != mod.CVaR_ALPHA:
        raise ValueError("Scenario or CVaR setting changed")
    groups = mod.read_grouped(forecast_rows)
    first_asset = mod.INDUSTRIES[0]
    if period == "validation":
        candidates = sorted(d for d in groups if "2012-01-01" <= d < "2015-01-01"
                            and groups[d][first_asset]["exit_date"] < "2015-01-01")
    elif period == "combined_2015_2026":
        candidates = sorted(d for d in groups if d >= "2015-01-01")
    elif period == "historical_2015_2025":
        candidates = sorted(d for d in groups if "2015-01-01" <= d < "2026-01-01"
                            and groups[d][first_asset]["exit_date"] <= "2025-12-31")
    elif period == "short_2026":
        candidates = sorted(d for d in groups if d >= "2026-01-01")
    else:
        raise ValueError(period)
    bank = []
    for day, group in groups.items():
        shock = (mod.vec(group, "actual_return_5d")-mod.vec(group, "return_mean"))/\
            np.maximum(mod.vec(group, "trailing_5d"), 1e-6)
        bank.append((group[first_asset]["exit_date"], day, shock))
    bank.sort(key=lambda x:(x[0], x[1]))
    first = next(day for day in candidates if sum(item[0] <= day for item in bank) >= params["scenario_count"])
    decisions = [day for day in candidates if day >= first][::5]
    for a,b in zip(decisions,decisions[1:]):
        if groups[a][first_asset]["exit_date"] != groups[b][first_asset]["execution_date"]:
            raise ValueError(f"Noncontiguous holdings {a} {b}")
    daily_dates = panel["daily_dates"]
    position = {day:i for i,day in enumerate(daily_dates)}
    returns = panel["daily_returns"]
    rf = panel["rf"]
    states = {policy:{"w":np.full(mod.N_ASSETS,1/mod.N_ASSETS),"net":[],"rf":[],
                       "turnover":[],"daily_wealth":[1.0]} for policy in policy_names}
    optimizer = mod.Optimizer(cost=cost)
    completed = []
    bank_index = 0
    output = []
    for number, day in enumerate(decisions, 1):
        while bank_index < len(bank) and bank[bank_index][0] <= day:
            completed.append(bank[bank_index][2]);bank_index += 1
        shock = np.asarray(completed[-params["scenario_count"]:])
        if shock.shape != (params["scenario_count"],mod.N_ASSETS):
            raise ValueError("Incomplete scenario bank")
        group = groups[day]
        mu = mod.vec(group, "return_mean")
        scenario = {model:mu+shock*mod.vec(group,model) for model in ALL_RISK_INPUTS}
        execution, exit_date = group[first_asset]["execution_date"],group[first_asset]["exit_date"]
        i0,i1=position[execution],position[exit_date]
        if i1-i0 != 5:
            raise ValueError("Unexpected five-day holding window")
        earned = range(i0+1,i1+1)
        rf_block = float(np.prod(1+rf[list(earned)])-1)
        for policy, state in states.items():
            if policy == "equal":
                target = np.full(mod.N_ASSETS,1/mod.N_ASSETS)
            else:
                method = policy.split("_",1)[1]
                radius = 0.0 if policy.startswith("nominal_") else params["dro_radius"]
                target = optimizer.solve(scenario[method],state["w"],radius)
            turnover = float(np.abs(target-state["w"]).sum())
            before = state["daily_wealth"][-1]
            wealth = before*(1-cost*turnover)
            state["daily_wealth"].append(wealth)
            w=target.copy()
            for j in earned:
                gross = float(w@returns[j])
                wealth *= 1+gross
                state["daily_wealth"].append(wealth)
                w = w*(1+returns[j])/(1+gross)
            state["w"]=w
            state["net"].append(wealth/before-1)
            state["rf"].append(rf_block)
            state["turnover"].append(turnover)
            if save_path is not None:
                output.append({"period":period,"cost":cost,"decision_date":day,
                    "execution_date":execution,"exit_date":exit_date,"policy":policy,
                    "net_five_day_return":state["net"][-1],"turnover_l1":turnover,
                    **{f"weight_{asset}":float(target[i]) for i,asset in enumerate(mod.INDUSTRIES)}})
        if number % 100 == 0 or number == len(decisions):
            print(f"{period} cost={cost}: {number}/{len(decisions)}", flush=True)
    if save_path is not None:
        save_csv(save_path,output)
    return {"period":period,"cost":cost,"first_decision":decisions[0],
            "last_exit":exit_date,"decision_count":len(decisions),
            "metrics":{policy:score(state,params["cvar_alpha"]) for policy,state in states.items()}}
