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
PROJECT = HERE.parents[1]
FULL_RETURNS = PROJECT / "experiments/risk_forecast_final/data/industry_returns_through_2026_09.csv"
FULL_VIX = PROJECT / "experiments/risk_forecast_final/data/VIXCLS_through_2026_09.csv"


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
             period: str, cost: float, primary: bool = False) -> dict:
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
    states = {p:{"w":np.full(10,.1),"net":[],"rf":[],"turnover":[],
                 "daily_wealth":[1.0]} for p in policies}
    optimizer = mod.Optimizer(cost=cost)
    group_optimizer = mod.Optimizer(cost=cost, group_k=params["kmeans_k"]) if primary else None
    daily_dates = panel["daily_dates"]
    loc = {d:i for i,d in enumerate(daily_dates)}
    completed = []; bankpos = 0
    output_rows = []; relaxed = 0; max_cap = .4
    for number, day in enumerate(decisions):
        while bankpos < len(bank) and bank[bankpos][0] <= day:
            completed.append(bank[bankpos][2]); bankpos += 1
        if bankpos and bank[bankpos-1][0] > day:
            raise ValueError("Future residual entered scenario bank")
        shock = np.asarray(completed[-params["scenario_count"]:])
        if shock.shape != (params["scenario_count"], 10):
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
            effective_cap=group_cap(labels,params["asset_cap"])
            if effective_cap>.400001:relaxed+=1
            max_cap=max(max_cap,effective_cap)
        execution=group[mod.INDUSTRIES[0]]["execution_date"]
        exit_date=group[mod.INDUSTRIES[0]]["exit_date"]
        i0=loc[execution];i1=loc[exit_date]
        if i1-i0!=5:raise ValueError("Wrong holding window")
        earned=np.arange(i0+1,i1+1)
        block_rf=float(np.prod(1+panel["rf"][earned])-1)
        for policy,s in states.items():
            if policy=="equal":
                target=np.full(10,.1)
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
            if primary:
                output_rows.append({"period":period,"decision_date":day,"execution_date":execution,
                    "exit_date":exit_date,"policy":policy,"net_five_day_return":s["net"][-1],
                    "turnover_l1":turnover,"group_cap_used":effective_cap if policy.startswith("group") else "",
                    **{f"weight_{a}":float(target[i]) for i,a in enumerate(mod.INDUSTRIES)}})
        if number%100==0 or number==len(decisions)-1:
            print(f"{period} cost={cost}: {number+1}/{len(decisions)}",flush=True)
    results={p:score(s,params["cvar_alpha"],mod) for p,s in states.items()}
    if primary:
        mod.save_csv(HERE/f"{period}_decisions.csv",output_rows)
    return {"period":period,"first_decision":decisions[0],"last_exit":exit_date,
            "decision_count":len(decisions),"cost":cost,"metrics":results,
            "group_cap_relaxations":relaxed if primary else None,
            "max_group_cap_used":max_cap if primary else None}


def prior_comparison(mod, clean_rows: list[dict], clean_results: dict) -> dict:
    """Read earlier outputs only after all new choices and test results exist."""
    pilot=PROJECT/"experiments/risk_forecast_pilot"
    final=PROJECT/"experiments/risk_forecast_final"
    old=[]
    for path in (pilot/"test_forecasts.csv",final/"holdout_forecasts.csv"):
        with path.open(newline="") as stream:
            old.extend(list(csv.DictReader(stream)))
    old_by_key={(r["decision_date"],r["industry"]):r for r in old}
    new_by_key={(r["decision_date"],r["industry"]):r for r in clean_rows}
    common=sorted(set(old_by_key)&set(new_by_key))
    model_scores={}
    for p in ("historical_2015_2025","short_2026","combined_2015_2026"):
        keys=[k for k in common if (k[0]<"2026-01-01" if p=="historical_2015_2025" else
                                    k[0]>="2026-01-01" if p=="short_2026" else True)]
        model_scores[p]={"common_industry_rows":len(keys),"new_extra_rows":sum(
            (r["decision_date"],r["industry"]) not in old_by_key for r in clean_rows if
            (r["decision_date"]<"2026-01-01" if p=="historical_2015_2025" else
             r["decision_date"]>="2026-01-01" if p=="short_2026" else True))}
        for model in ("trailing_5d","ridge","gradient_boosting","mlp"):
            y=np.array([float(old_by_key[k]["actual_volatility"]) for k in keys])
            if not all(math.isclose(float(new_by_key[k]["actual_volatility"]),z,abs_tol=1e-12)
                       for k,z in zip(keys,y)):
                raise ValueError("Old/new volatility targets differ on common dates")
            old_p=np.array([float(old_by_key[k][model]) for k in keys])
            new_p=np.array([float(new_by_key[k][model]) for k in keys])
            model_scores[p][model]={"old_mae_common":float(np.mean(abs(y-old_p))),
                "new_mae_common":float(np.mean(abs(y-new_p))),
                "exact_prediction_match_fraction":float(np.mean(np.isclose(old_p,new_p,rtol=0,atol=1e-12)))}
    policies={}
    old_map={"historical_2015_2025":final/"test_decision_results.json",
             "short_2026":final/"holdout_decision_results.json"}
    policy_map={"equal":"equal","nominal_trailing":"cap_nominal_trailing",
                "nominal_ridge":"cap_nominal_ridge",
                "dro_ridge":f"cap_dro_ridge_{.00025:g}"}
    for period,path in old_map.items():
        prior=json.loads(path.read_text())
        policies[period]={"old_decisions":prior["decision_count"],
                          "new_decisions":clean_results[period]["decision_count"],
                          "matched_start":prior["first_decision"]==clean_results[period]["first_decision"],
                          "policies":{}}
        for new_name,old_name in policy_map.items():
            if old_name not in prior["metrics"]:continue
            a=prior["metrics"][old_name];b=clean_results[period]["metrics"][new_name]
            policies[period]["policies"][new_name]={"old_wealth":a["final_wealth"],
                "new_wealth":b["terminal_wealth"],"old_cvar":a["cvar_net_5d_loss"],
                "new_cvar":b["cvar_95_net_loss"],"old_turnover":a["mean_l1_turnover"],
                "new_turnover":b["mean_l1_turnover"]}
    return {"forecast_common_date_comparison":model_scores,
            "prior_policy_comparison":policies,
            "warning":"Earlier 2015-2025 outputs were inspected before this rerun; code isolation cannot restore statistical independence."}


def write_report(params:dict,forecast:dict,decision:dict,costs:list,compare:dict,mod)->None:
    def pct(x):return f"{100*x:.3f}%"
    def metrics_line(name,part):
        m=forecast[part][name]
        return f"| {name} | {pct(m['mae'])} | {m['qlike']:.3f} |"
    sections=["# Clean rerun report", "",
      "**Status:** isolated software and timing audit, not a newly unseen statistical test.", "",
      "The selection script read only physically restricted 2000-2014 CSVs and froze parameters before the evaluation script opened the 2015-2026 file. Every monthly fit was restricted to a trailing five-calendar-year window, features no later than two trading days before the refit close, and labels with exits no later than that close. `LEAKAGE_AUDIT.log` records every monthly fit/evaluation date range.", "",
      "This separation can check implementation leakage. It **cannot prove** that 2015-2025 was unpolluted by prior human model selection or data inspection: those outcomes were already examined before this rerun, and the fixed nonlinear settings came from the earlier pilot. The 2026 observations were also inspected by the previous project. All later-period claims remain exploratory.", "",
      "## Frozen selections", "",
      f"Ridge alpha **{params['ridge_alpha']}**, LASSO alpha **{params['lasso_alpha']}**, PCA components **{params['pca_components']}**, K-means K **{params['kmeans_k']}**, and DRO radius **{params['dro_radius']}**. Ridge/PCA/radius used 2010-2014 validation; LASSO/K used 2000-2009 only. Validation radius utility was mean five-day net return minus one-half empirical CVaR. HGB/MLP architecture was held at the earlier pilot settings, rather than retuned.", "",
      "## Forecast results", "",
      "MAE is shown as a percentage of daily five-day RMS risk; lower is better. QLIKE is unitless; lower is better. Available 2026 data end September 30, so the 2026 column is a short check rather than a full year.", "",
      "| Model | Combined 2015-2026 MAE | Combined QLIKE | 2015-2025 MAE | 2026 MAE |", "|---|---:|---:|---:|---:|"]
    for name in ("trailing_5d","ridge","gradient_boosting","mlp","lasso",
                 f"pca{params['pca_components']}"):
        c=forecast["combined_2015_2026"][name]
        h=forecast["historical_2015_2025"][name]
        y=forecast["short_2026"][name]
        sections.append(f"| {name} | {pct(c['mae'])} | {c['qlike']:.3f} | {pct(h['mae'])} | {pct(y['mae'])} |")
    sections.extend(["", "## Portfolio results", "",
      "Terminal wealth starts at 1. CVaR is observed worst-5% five-day net loss; turnover is mean L1 weight change. Costs are assumed 10 bp per unit traded. The primary continuous block does not reset wealth at 2026.", "",
      "| Policy | Combined wealth | Combined CVaR | Combined turnover | 2015-2025 wealth | 2026 wealth |",
      "|---|---:|---:|---:|---:|---:|"])
    for policy in ("equal","nominal_trailing","nominal_ridge","dro_ridge",
                   "nominal_gradient_boosting","nominal_mlp","nominal_lasso",
                   "nominal_pca","group_nominal","group_dro"):
        c=decision["combined_2015_2026"]["metrics"][policy]
        h=decision["historical_2015_2025"]["metrics"][policy]
        y=decision["short_2026"]["metrics"][policy]
        sections.append(f"| {policy} | {c['terminal_wealth']:.3f} | {pct(c['cvar_95_net_loss'])} | {c['mean_l1_turnover']:.3f} | {h['terminal_wealth']:.3f} | {y['terminal_wealth']:.3f} |")
    sections.extend(["", "## Cost sensitivity", "",
      "All rows reoptimize nominal and DRO policies at the stated cost; other parameters are frozen.", "",
      "| Cost | Combined equal wealth | Combined nominal Ridge wealth | Combined DRO Ridge wealth | Combined nominal CVaR | Combined DRO CVaR |",
      "|---|---:|---:|---:|---:|---:|"])
    for item in costs:
        m=item["metrics"]
        sections.append(f"| {item['cost']*10000:.0f} bp | {m['equal']['terminal_wealth']:.3f} | {m['nominal_ridge']['terminal_wealth']:.3f} | {m['dro_ridge']['terminal_wealth']:.3f} | {pct(m['nominal_ridge']['cvar_95_net_loss'])} | {pct(m['dro_ridge']['cvar_95_net_loss'])} |")
    matching=compare["forecast_common_date_comparison"]
    oldpol=compare["prior_policy_comparison"]
    sections.extend(["", "## Comparison with earlier outputs", "",
      "The following forecast comparison uses only dates and industries present in both runs. Exact agreement measures matching predictions, not statistical independence.", "",
      "| Forecast | Earlier common-row MAE | Rerun common-row MAE | Exact prediction agreement |", "|---|---:|---:|---:|"])
    for model in ("trailing_5d","ridge","gradient_boosting","mlp"):
        item=matching["combined_2015_2026"][model]
        sections.append(f"| {model} | {pct(item['old_mae_common'])} | {pct(item['new_mae_common'])} | {item['exact_prediction_match_fraction']:.1%} |")
    sections.extend(["", "The earlier separate portfolio paths can be compared with the rerun's separate paths on the same decision dates. Terminal wealth below is for 2015-2025; both paths restart at 1.", "",
      "| Policy | Earlier wealth | Rerun wealth | Earlier CVaR | Rerun CVaR |", "|---|---:|---:|---:|---:|"])
    for policy in ("equal","nominal_trailing","nominal_ridge","dro_ridge"):
        item=oldpol["historical_2015_2025"]["policies"][policy]
        sections.append(f"| {policy} | {item['old_wealth']:.3f} | {item['new_wealth']:.3f} | {pct(item['old_cvar'])} | {pct(item['new_cvar'])} |")
    sections.extend(["", "The equal-weight forecast and backtest agree exactly, which checks the common data and execution convention. The fitted-model predictions differ. Validation chose Ridge alpha 10 and DRO radius 0.0001 here, versus alpha 100 and radius 0.00025 in the earlier run; refit cutoffs and rolling-window endpoints can also change estimates. The new continuous 2015-2026 wealth path is not comparable to two separately restarted paths. Numerical agreement cannot prove that an already inspected period was never used for human model choices.", "",
      f"The earlier separate backtests had {oldpol['historical_2015_2025']['old_decisions']} decisions in 2015-2025 and {oldpol['short_2026']['old_decisions']} in 2026; the clean separate slices have {oldpol['historical_2015_2025']['new_decisions']} and {oldpol['short_2026']['new_decisions']}. The continuous block is a new evaluation definition and its wealth is not directly comparable to two wealth paths each restarted at 1.", "",
      "## Interpretation and limits", "",
      f"The restricted-file boundary and per-refit assertions support a code-level no-future-information finding. Forecast gains and portfolio outcomes should be judged separately. A positive DRO radius is not automatically useful after the common 15% asset cap. The nominal 40% cluster cap was infeasible and relaxed in {decision['combined_2015_2026']['group_cap_relaxations']} of {decision['combined_2015_2026']['decision_count']} combined decisions; the maximum effective cap was {decision['combined_2015_2026']['max_group_cap_used']:.1%}. Thus group-policy results must not be described as enforcing a fixed 40% cap. Historical French industry portfolios are research constructs, not executable securities; transaction costs are assumed. The combined holdout still contains previously inspected outcomes, so it must not be called a fresh out-of-sample confirmation.", "",
      "## Reproduction", "",
      "Run `01_fit_and_select.py` first, then `02_test_evaluate.py` in this directory with the existing project `.venv`. The selection stage reads only `data/train_validation_returns.csv` and `data/train_validation_vix.csv`; their maximum dates and hashes are in `data/RESTRICTED_INPUT_MANIFEST.json`. The evaluation stage verifies `frozen_params.json` before loading the full file. Forecasts, decisions, selections, prior-output comparisons, and the complete date audit are saved beside these scripts.", ""])
    (HERE/"CLEAN_RE_RUN_REPORT.md").write_text("\n".join(sections))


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
    comparison=prior_comparison(mod,rows,decision)
    (HERE/"comparison_with_original.json").write_text(json.dumps(comparison,indent=2)+"\n")
    write_report(params,forecast,decision,costs,comparison,mod)
    print(json.dumps({"frozen":params,"forecast_mae":{p:{n:v["mae"] for n,v in d.items()}
        for p,d in forecast.items()},"decision_counts":{p:v["decision_count"] for p,v in decision.items()}},indent=2))


if __name__=="__main__":main()
