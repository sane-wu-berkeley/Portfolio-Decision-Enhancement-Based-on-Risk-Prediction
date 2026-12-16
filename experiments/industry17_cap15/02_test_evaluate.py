"""Apply pre-2015 frozen choices to the continuous 2015-Sep 2026 block.

This script loads frozen_params.json before it opens the full historical file.
It never tunes parameters using the holdout outcomes. It also reports two
calendar slices to make comparisons with the earlier project transparent.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
import warnings
from pathlib import Path

import cvxpy as cp
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
FULL_RETURNS = HERE / "data/industry17_returns_through_2026_09.csv"
FULL_VIX = HERE / "data/VIXCLS_through_2026_09.csv"
REFERENCE_TEN_FORECAST = HERE / "data/reference_10industry_forecast_results.json"
REFERENCE_TEN_DECISION = HERE / "data/reference_10industry_decision_results.json"


def load_selection_module():
    spec = importlib.util.spec_from_file_location("clean_selection", HERE / "01_fit_and_select.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def group_cap(labels: np.ndarray, single_cap: float, requested: float = 0.40) -> float:
    counts = np.bincount(labels)
    if sum(min(requested, single_cap * n) for n in counts) >= 1 - 1e-12:
        return requested
    low, high = requested, 1.0
    for _ in range(50):
        mid = (low + high) / 2
        if sum(min(mid, single_cap * n) for n in counts) >= 1:
            high = mid
        else:
            low = mid
    return high + 1e-7


def score(state: dict, alpha: float, mod) -> dict:
    net = np.array(state["net"])
    rf = np.array(state["rf"])
    wealth = np.array(state["daily_wealth"])
    excess = net - rf
    tail = mod.empirical_cvar(net.tolist(), alpha)
    return {"decisions": len(net), "terminal_wealth": float(wealth[-1]),
        "mean_net_5d_return": float(net.mean()),
        "cvar_95_net_loss": tail,
        "mean_l1_turnover": float(np.mean(state["turnover"])),
        "daily_max_drawdown": float(np.min(wealth / np.maximum.accumulate(wealth) - 1)),
        "excess_sharpe_annualized": float(np.sqrt(252/5)*excess.mean()/excess.std(ddof=1)),
        "mean_minus_half_cvar": float(net.mean() - 0.5 * tail)}


def backtest(panel: dict, all_rows: list[dict], params: dict, mod,
             period: str, cost: float, primary: bool = False,
             save_path: Path | None = None) -> dict:
    grouped = mod.read_grouped(all_rows)
    if period == "combined_2015_2026":
        candidates = sorted(d for d in grouped if d >= "2015-01-01")
    elif period == "historical_2015_2025":
        candidates = sorted(d for d in grouped if "2015-01-01" <= d < "2026-01-01"
                            and grouped[d][mod.INDUSTRIES[0]]["exit_date"] <= "2025-12-31")
    elif period == "short_2026":
        candidates = sorted(d for d in grouped if d >= "2026-01-01")
    else:
        raise ValueError(period)
    bank = []
    for day, group in grouped.items():
        shock = (mod.vec(group, "actual_return_5d") - mod.vec(group, "return_mean")) / \
                np.maximum(mod.vec(group, "trailing_5d"), 1e-6)
        bank.append((group[mod.INDUSTRIES[0]]["exit_date"], day, shock))
    bank.sort(key=lambda z: (z[0], z[1]))
    first = next(d for d in candidates if sum(z[0] <= d for z in bank) >= params["scenario_count"])
    decisions = [d for d in candidates if d >= first][::5]
    for a,b in zip(decisions,decisions[1:]):
        if grouped[a][mod.INDUSTRIES[0]]["exit_date"] != grouped[b][mod.INDUSTRIES[0]]["execution_date"]:
            raise ValueError(f"Noncontiguous holdings {a} {b}")
    policies = ["equal", "nominal_trailing", "nominal_ridge", "dro_ridge"]
    if primary:
        policies += ["nominal_gradient_boosting", "nominal_mlp", "nominal_lasso",
                     "nominal_pca", "group_nominal", "group_dro"]
    states = {p:{"w":np.full(mod.N_ASSETS,1/mod.N_ASSETS),"net":[],"rf":[],"turnover":[],
                 "daily_wealth":[1.0]} for p in policies}
    optimizer = mod.Optimizer(cost=cost)
    group_optimizer = mod.Optimizer(cost=cost, group_k=params["kmeans_k"]) if primary else None
    daily_dates = panel["daily_dates"]
    loc = {d:i for i,d in enumerate(daily_dates)}
    completed = []; bankpos = 0
    output_rows = []; relaxed = 0; max_cap = params["cluster_cap_requested"]
    for number, day in enumerate(decisions):
        while bankpos < len(bank) and bank[bankpos][0] <= day:
            completed.append(bank[bankpos][2]); bankpos += 1
        if bankpos and bank[bankpos-1][0] > day:
            raise ValueError("Future residual entered scenario bank")
        shock = np.asarray(completed[-params["scenario_count"]:])
        if shock.shape != (params["scenario_count"], mod.N_ASSETS):
            raise ValueError("Insufficient completed scenarios")
        group = grouped[day]
        mu = mod.vec(group, "return_mean")
        risk = {m:mod.vec(group,m) for m in
                ("trailing_5d","ridge","gradient_boosting","mlp","lasso",
                 "pca2","pca3")}
        scenarios = {m:mu + shock*v for m,v in risk.items()}
        t=loc[day]
        labels=None; effective_cap=None
        if primary:
            x=StandardScaler().fit_transform(mod.industry_features(panel["daily_returns"][t-251:t+1]))
            labels=KMeans(n_clusters=params["kmeans_k"],n_init=20,random_state=42).fit_predict(x)
            effective_cap=group_cap(labels,params["asset_cap"],params["cluster_cap_requested"])
            if effective_cap>params["cluster_cap_requested"]+1e-6:relaxed+=1
            max_cap=max(max_cap,effective_cap)
        execution=group[mod.INDUSTRIES[0]]["execution_date"]
        exit_date=group[mod.INDUSTRIES[0]]["exit_date"]
        i0=loc[execution];i1=loc[exit_date]
        if i1-i0!=5:raise ValueError("Wrong holding window")
        earned=np.arange(i0+1,i1+1)
        block_rf=float(np.prod(1+panel["rf"][earned])-1)
        for policy,s in states.items():
            if policy=="equal":
                target=np.full(mod.N_ASSETS,1/mod.N_ASSETS)
            else:
                model=("trailing_5d" if policy=="nominal_trailing" else
                       "gradient_boosting" if policy=="nominal_gradient_boosting" else
                       "mlp" if policy=="nominal_mlp" else
                       "lasso" if policy=="nominal_lasso" else
                       f"pca{params['pca_components']}" if policy=="nominal_pca" else
                       "ridge")
                radius=params["dro_radius"] if policy.startswith("dro") or policy=="group_dro" else 0.0
                opt=group_optimizer if policy.startswith("group") else optimizer
                target=opt.solve(scenarios[model],s["w"],radius,
                                 labels if policy.startswith("group") else None,
                                 effective_cap if policy.startswith("group") else None)
            turnover=float(np.abs(target-s["w"]).sum())
            before=s["daily_wealth"][-1]
            wealth=before*(1-cost*turnover)
            s["daily_wealth"].append(wealth)
            w=target.copy()
            for j in earned:
                gross=float(w@panel["daily_returns"][j])
                wealth*=1+gross
                s["daily_wealth"].append(wealth)
                w=w*(1+panel["daily_returns"][j])/(1+gross)
            s["w"]=w
            s["net"].append(wealth/before-1)
            s["rf"].append(block_rf)
            s["turnover"].append(turnover)
            if primary or save_path is not None:
                output_rows.append({"period":period,"decision_date":day,"execution_date":execution,
                    "exit_date":exit_date,"policy":policy,"net_five_day_return":s["net"][-1],
                    "turnover_l1":turnover,"group_cap_used":effective_cap if policy.startswith("group") else "",
                    **{f"weight_{a}":float(target[i]) for i,a in enumerate(mod.INDUSTRIES)}})
        if number%100==0 or number==len(decisions)-1:
            print(f"{period} cost={cost}: {number+1}/{len(decisions)}",flush=True)
    results={p:score(s,params["cvar_alpha"],mod) for p,s in states.items()}
    if primary:
        mod.save_csv(HERE/f"{period}_decisions.csv",output_rows)
    elif save_path is not None:
        mod.save_csv(save_path,output_rows)
    return {"period":period,"first_decision":decisions[0],"last_exit":exit_date,
            "decision_count":len(decisions),"cost":cost,"metrics":results,
            "group_cap_relaxations":relaxed if primary else None,
            "max_group_cap_used":max_cap if primary else None}


def compare_to_ten(forecast: dict, decision: dict) -> dict:
    ten_forecast=json.loads(REFERENCE_TEN_FORECAST.read_text())["periods"]
    ten_decision=json.loads(REFERENCE_TEN_DECISION.read_text())
    out={"warning":"Different industry partitions and targets; side-by-side values are descriptive, not paired treatment effects.",
         "forecast":{},"decision":{}}
    for period in forecast:
        out["forecast"][period]={m:{"industry10_mae":ten_forecast[period][m]["mae"],
                                    "industry17_mae":forecast[period][m]["mae"],
                                    "industry10_qlike":ten_forecast[period][m]["qlike"],
                                    "industry17_qlike":forecast[period][m]["qlike"]}
                                 for m in ("trailing_5d","ridge","gradient_boosting","mlp","lasso","pca2","pca3")}
        out["decision"][period]={p:{"industry10_wealth":ten_decision[period]["metrics"][p]["terminal_wealth"],
                                    "industry17_wealth":decision[period]["metrics"][p]["terminal_wealth"],
                                    "industry10_cvar":ten_decision[period]["metrics"][p]["cvar_95_net_loss"],
                                    "industry17_cvar":decision[period]["metrics"][p]["cvar_95_net_loss"]}
                                 for p in ("equal","nominal_trailing","nominal_ridge","dro_ridge")}
    return out


def write_report(params:dict,forecast:dict,decision:dict,costs:list,compare:dict)->None:
    def pct(x):return f"{100*x:.3f}%"
    p="combined_2015_2026"
    lines=["# 17-industry experiment with 15% per-industry cap", "",
           "**Status:** matched cap sensitivity against the 17-industry 20%-cap run. "
           "Every model choice, forecast, date, cost assumption, and DRO radius remains fixed; only the per-industry portfolio cap changes. "
           "The 2015-2026 results are exploratory; 2026 ends September 30.", "",
           "## Data and isolation", "",
           "Official Kenneth French 17-industry value-weighted daily returns and the matching 202609 daily risk-free archive provide 6,726 dates from 2000-01-03 to 2026-09-30. "
           "The VIX snapshot and 2000-2014 selection CSVs are local to this experiment. "
           "No declared missing codes occur in the study range. The 2000-2014 selection results and audit rows were copied from the 20%-cap experiment; "
           "this run adds its own 141 monthly test refit and evaluation rows to `LEAKAGE_AUDIT.log`.", "",
           "## Frozen choices", "",
           f"Ridge alpha {params['ridge_alpha']}; LASSO alpha {params['lasso_alpha']}; PCA components {params['pca_components']}; "
           f"K-means K {params['kmeans_k']}; DRO radius {params['dro_radius']}; "
           f"per-industry weight cap {params['asset_cap']:.0%}; requested cluster cap {params['cluster_cap_requested']:.0%}. "
           "LASSO and K were selected on training data; Ridge, PCA, and radius were selected on 2010-2014 validation in the 20%-cap experiment. "
           "No setting was reselected for 15%; the DRO radius therefore remains the value validated under the 20% cap. Nonlinear settings are inherited from the earlier pilot.", "",
           "## Forecast results", "",
           "MAE is a percentage of daily five-day RMS volatility; QLIKE is unitless. Lower is better.", "",
           "| Model | 2015-2026 MAE | QLIKE | 2015-2025 MAE | 2026 MAE |",
           "|---|---:|---:|---:|---:|"]
    for m in ("trailing_5d","ridge","gradient_boosting","mlp","lasso",f"pca{params['pca_components']}"):
        c=forecast[p][m];h=forecast["historical_2015_2025"][m];y=forecast["short_2026"][m]
        lines.append(f"| {m} | {pct(c['mae'])} | {c['qlike']:.3f} | {pct(h['mae'])} | {pct(y['mae'])} |")
    lines.extend(["", "## Portfolio results at 10 bp", "",
                  "Terminal wealth starts at 1. CVaR is worst-5% five-day net loss; turnover is mean L1 weight change. "
                  "The combined path does not reset at 2026.", "",
                  "| Policy | Combined wealth | CVaR | Turnover | 2015-2025 wealth | 2026 wealth |",
                  "|---|---:|---:|---:|---:|---:|"])
    for policy in ("equal","nominal_trailing","nominal_ridge","dro_ridge","nominal_gradient_boosting",
                   "nominal_mlp","nominal_lasso","nominal_pca","group_nominal","group_dro"):
        c=decision[p]["metrics"][policy];h=decision["historical_2015_2025"]["metrics"][policy]
        y=decision["short_2026"]["metrics"][policy]
        lines.append(f"| {policy} | {c['terminal_wealth']:.3f} | {pct(c['cvar_95_net_loss'])} | "
                     f"{c['mean_l1_turnover']:.3f} | {h['terminal_wealth']:.3f} | {y['terminal_wealth']:.3f} |")
    lines.extend(["", "## Cost sensitivity", "",
                  "Nominal and DRO policies are reoptimized at each assumed proportional cost.", "",
                  "| Cost | Equal wealth | Nominal Ridge wealth | DRO Ridge wealth | Nominal CVaR | DRO CVaR |",
                  "|---|---:|---:|---:|---:|---:|"])
    for item in costs:
        m=item["metrics"]
        lines.append(f"| {item['cost']*10000:.0f} bp | {m['equal']['terminal_wealth']:.3f} | "
                     f"{m['nominal_ridge']['terminal_wealth']:.3f} | {m['dro_ridge']['terminal_wealth']:.3f} | "
                     f"{pct(m['nominal_ridge']['cvar_95_net_loss'])} | {pct(m['dro_ridge']['cvar_95_net_loss'])} |")
    current=decision[p]
    group_description=("The fixed 40% K-means cluster cap was feasible in every combined decision."
                       if current['group_cap_relaxations']==0 else
                       "The requested 40% K-means cluster cap required relaxation and is therefore a variable-cap policy.")
    lines.extend(["", "## Group-cap feasibility", "",
                  f"{group_description} Relaxations: {current['group_cap_relaxations']}/{current['decision_count']}; "
                  f"maximum effective cap: {current['max_group_cap_used']:.1%}. "
                  "The 15% per-industry cap remained fixed. Group-policy performance remains exploratory.", "",
                  "## Comparison with 10 industries", "",
                  "The two files are alternative partitions of underlying stocks. MAE targets and portfolio opportunity sets differ; "
                  "the per-industry cap is 15% in both the 10-industry run and here, though the underlying assets differ. "
                  "These values describe each full setup and do not isolate a causal effect of adding industries or changing the cap.", "",
                  "| Quantity | 10 industries | 17 industries |", "|---|---:|---:|"])
    for model in ("trailing_5d","ridge","lasso"):
        item=compare["forecast"][p][model]
        lines.append(f"| {model} MAE | {pct(item['industry10_mae'])} | {pct(item['industry17_mae'])} |")
    for policy in ("equal","nominal_ridge","dro_ridge"):
        item=compare["decision"][p][policy]
        lines.append(f"| {policy} wealth | {item['industry10_wealth']:.3f} | {item['industry17_wealth']:.3f} |")
    lines.extend(["", "## Limits and reproduction", "",
                  "These industry portfolios are research constructs, not directly executable securities; costs are assumed. "
                  "Forecast comparisons and decisions should be interpreted separately. "
                  "The source data, validation forecasts, and selected model settings were copied from the 20%-cap experiment. "
                  "Run `02_test_evaluate.py` and `03_uncertainty_analysis.py` using the project virtual environment; "
                  "`01_fit_and_select.py` is an imported model module and deliberately refuses reselection. "
                  "The 10-industry comparison reads local reference snapshots in `data/`. "
                  "Exact results, source hashes, selection grids, and monthly date ranges are stored alongside these scripts.", ""])
    (HERE/"SEVENTEEN_INDUSTRY_REPORT.md").write_text("\n".join(lines))


def main() -> None:
    # Freeze choices first; only then load data containing 2015-2026 outcomes.
    frozen_path=HERE/"frozen_params.json"
    expected_hash=(HERE/"frozen_params.sha256").read_text().strip()
    if hashlib.sha256(frozen_path.read_bytes()).hexdigest()!=expected_hash:
        raise ValueError("Frozen parameter file changed after selection")
    params=json.loads(frozen_path.read_text())
    if params["selection_input_max_date"]!="2014-12-31":
        raise ValueError("Invalid selection cutoff")
    for name,expected in params["selection_inputs_sha256"].items():
        actual=hashlib.sha256((HERE/"data"/name).read_bytes()).hexdigest()
        if actual!=expected:raise ValueError("Restricted selection source changed")
    mod=load_selection_module()
    full_daily=mod.read_daily(FULL_RETURNS)
    full_vix=mod.read_vix(FULL_VIX)
    panel=mod.build_panel(full_daily,full_vix)
    if panel["daily_dates"][-1]!="2026-09-30":
        raise ValueError("Unexpected full-data end date")
    months=sorted(set(d[:7] for d in panel["decision_dates"] if d>="2015-01-01"))
    rows=[];pca_var=[]
    for number,month in enumerate(months):
        train,eval_mask,audit=mod.monthly_masks(panel,month)
        mod.write_audit(audit,"FROZEN_TEST_FIT_AND_EVAL")
        pred=mod.forecast_month(panel,train,eval_mask,params["ridge_alpha"],params["lasso_alpha"])
        mod.append_forecasts(panel,eval_mask,pred,rows,"2026-10-01")
        pca_var.append(pred["pca_explained"].tolist())
        if number%12==0 or number+1==len(months):
            print(f"Test monthly refits {number+1}/{len(months)}: {month}",flush=True)
    mod.save_csv(HERE/"test_forecasts.csv",rows)
    names=("trailing_5d","ridge","gradient_boosting","mlp","lasso","pca2","pca3")
    subsets={"combined_2015_2026":rows,
        "historical_2015_2025":[r for r in rows if r["decision_date"]<"2026-01-01"],
        "short_2026":[r for r in rows if r["decision_date"]>="2026-01-01"]}
    forecast={part:{n:mod.scores(data,n) for n in names} for part,data in subsets.items()}
    (HERE/"test_forecast_results.json").write_text(json.dumps({"periods":forecast,
        "monthly_refits":len(months),"pca_mean_variance_ratio":np.mean(pca_var,axis=0).tolist()},indent=2)+"\n")
    selection_rows=[]
    with (HERE/"validation_forecasts.csv").open(newline="") as stream:
        selection_rows=list(csv.DictReader(stream))
    # Decisions use only already-completed scenario outcomes, never future ones.
    all_rows=selection_rows+rows
    decision={}
    for period in ("combined_2015_2026","historical_2015_2025","short_2026"):
        decision[period]=backtest(panel,all_rows,params,mod,period,params["base_cost"],primary=True)
    (HERE/"test_decision_results.json").write_text(json.dumps(decision,indent=2)+"\n")
    costs=[]
    for cost in (0,.0005,.001,.0025):
        result=backtest(panel,all_rows,params,mod,"combined_2015_2026",cost,primary=False)
        costs.append(result)
    (HERE/"cost_sensitivity_results.json").write_text(json.dumps(costs,indent=2)+"\n")
    comparison=compare_to_ten(forecast,decision)
    (HERE/"comparison_to_10industry.json").write_text(json.dumps(comparison,indent=2)+"\n")
    write_report(params,forecast,decision,costs,comparison)
    print(json.dumps({"frozen":params,"forecast_mae":{p:{n:v["mae"] for n,v in d.items()}
        for p,d in forecast.items()},"decision_counts":{p:v["decision_count"] for p,v in decision.items()}},indent=2))


if __name__=="__main__":main()
