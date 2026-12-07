"""Score SNR forecasts and matched 15% cap policy paths with paired intervals."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from policy_engine import POLICIES
from snr_methods import ALL_RISK_INPUTS

HERE=Path(__file__).resolve().parent
METHODS=("smooth_ridge","pca_ridge","sparse_ridge","combination","scaled_ridge")
FORECAST_MODELS=ALL_RISK_INPUTS
PERIODS=("validation","combined_2015_2026","historical_2015_2025","short_2026")
N_BOOT=5000


def read(path):
    with path.open(newline="") as stream:return list(csv.DictReader(stream))


def wealth(x):return np.exp(np.log1p(x).sum(axis=-1))


def cvar(x):
    n=max(1,math.ceil(.05*x.shape[-1]))
    return np.partition(-x,-n,axis=-1)[...,-n:].mean(axis=-1)


def interval(point,samples):
    low,high=np.quantile(samples,[.025,.975])
    return {"estimate":float(point),"lower_95":float(low),"upper_95":float(high),
            "excludes_zero":bool(low>0 or high<0)}


def draws(n,block,seed):
    rng=np.random.default_rng(seed)
    anchors=rng.integers(0,n,size=(N_BOOT,math.ceil(n/block)))
    return ((anchors[:,:,None]+np.arange(block))%n).reshape(N_BOOT,-1)[:,:n]


def forecast_stats(rows,seed):
    dates=sorted({r["decision_date"] for r in rows})
    by={d:[] for d in dates}
    for row in rows:by[row["decision_date"]].append(row)
    if any(len(group)!=20 for group in by.values()):raise ValueError("Incomplete forecast date")
    y=np.array([float(r["actual_volatility"]) for r in rows])
    metrics={};daily={}
    for method in FORECAST_MODELS:
        p=np.maximum(np.array([float(r[method]) for r in rows]),1e-6)
        metrics[method]={"n":len(rows),"mae":float(np.mean(abs(y-p))),
            "rmse":float(np.sqrt(np.mean((y-p)**2))),
            "qlike":float(np.mean(np.log(p*p)+y*y/(p*p)))}
        daily[method]={"mae":np.array([np.mean([abs(float(r["actual_volatility"])-float(r[method]))
                              for r in by[d]]) for d in dates]),
                       "qlike":np.array([np.mean([math.log(max(float(r[method]),1e-6)**2)+
                           float(r["actual_volatility"])**2/max(float(r[method]),1e-6)**2
                           for r in by[d]]) for d in dates])}
    idx=draws(len(dates),min(60,len(dates)),seed)
    intervals={}
    for method in FORECAST_MODELS:
        if method=="trailing_5d":continue
        intervals[method]={}
        for reference in ("ridge","trailing_5d"):
            if method==reference:continue
            for metric in ("mae","qlike"):
                delta=daily[method][metric]-daily[reference][metric]
                intervals[method][metric+"_minus_"+reference]=interval(delta.mean(),delta[idx].mean(axis=1))
    return {"daily_origins":len(dates),"metrics":metrics,"paired_intervals":intervals}


def policy_paths(raw,assets):
    dates=sorted({r["decision_date"] for r in raw})
    by={p:{} for p in POLICIES}
    for row in raw:
        if row["policy"] not in by:raise ValueError("Unexpected policy")
        by[row["policy"]][row["decision_date"]]=row
    if any(set(group)!=set(dates) for group in by.values()):raise ValueError("Missing policy date")
    paths={}
    for policy,group in by.items():
        paths[policy]={"net":np.array([float(group[d]["net_five_day_return"]) for d in dates]),
                       "turnover":np.array([float(group[d]["turnover_l1"]) for d in dates])}
        for d in dates:
            w=np.array([float(group[d]["weight_"+a]) for a in assets])
            if w.min() < -1e-7 or abs(w.sum()-1)>1e-7 or w.max()>.150001:
                raise ValueError(f"Invalid 15% weight vector: {policy} {d}")
    return dates,paths


def policy_pair(paths,first,second,idx):
    a,b=paths[first],paths[second]
    ar,br=a["net"],b["net"]
    dt=a["turnover"]-b["turnover"]
    return {"wealth_difference":interval(wealth(ar)-wealth(br),wealth(ar[idx])-wealth(br[idx])),
            "cvar_difference":interval(cvar(ar)-cvar(br),cvar(ar[idx])-cvar(br[idx])),
            "mean_turnover_difference":interval(dt.mean(),dt[idx].mean(axis=1))}


def format_interval(value,scale=1,suffix=""):
    return f"{value['estimate']*scale:+.3f}{suffix} [{value['lower_95']*scale:+.3f}{suffix}, {value['upper_95']*scale:+.3f}{suffix}]"


def main():
    params=json.loads((HERE/"frozen_snr_params.json").read_text())
    selected=json.loads((HERE/"validation_policy_selection.json").read_text())["selected_capped_policy"]
    validation=read(HERE/"snr_validation_forecasts.csv")
    test=read(HERE/"snr_test_forecasts.csv")
    sets={"validation":validation,"combined_2015_2026":test,
          "historical_2015_2025":[r for r in test if r["decision_date"]<"2026-01-01"],
          "short_2026":[r for r in test if r["decision_date"]>="2026-01-01"]}
    forecast={period:forecast_stats(rows,20261214+len(rows)) for period,rows in sets.items()}
    decisions=json.loads((HERE/"decision_results.json").read_text())
    costs=json.loads((HERE/"cost_sensitivity_results.json").read_text())
    paths={};paired={}
    for period in PERIODS[1:]:
        dates,policy=policy_paths(read(HERE/f"{period}_decisions.csv"),params["assets"])
        if len(dates)!=decisions[period]["decision_count"]:raise ValueError("Decision count changed")
        for name,series in policy.items():
            expected=decisions[period]["metrics"][name]["terminal_wealth"]
            if not np.isclose(wealth(series["net"]),expected,rtol=0,atol=1e-8):
                raise ValueError(f"Wealth mismatch {period} {name}")
        paths[period]=policy
        idx=draws(len(dates),min(12,len(dates)),20261217+len(dates))
        paired[period]={"nominal_vs_ridge":{},"nominal_vs_dro":{},
                        "equal_vs_validation_selected":policy_pair(policy,"equal",selected,idx)}
        for method in ALL_RISK_INPUTS:
            nominal,dro="nominal_"+method,"dro_"+method
            if method!="ridge":
                paired[period]["nominal_vs_ridge"][method]=policy_pair(policy,nominal,"nominal_ridge",idx)
            paired[period]["nominal_vs_dro"][method]=policy_pair(policy,nominal,dro,idx)
    cost_pairs={}
    for entry in costs:
        bp=round(entry["cost"]*10000)
        path=HERE/("combined_2015_2026_decisions.csv" if bp==10 else f"combined_cost_{bp:02d}bp_decisions.csv")
        dates,policy=policy_paths(read(path),params["assets"])
        idx=draws(len(dates),12,20261221+bp)
        for name,series in policy.items():
            if not np.isclose(wealth(series["net"]),entry["metrics"][name]["terminal_wealth"],atol=1e-8,rtol=0):
                raise ValueError(f"Cost path mismatch {bp} {name}")
        cost_pairs[str(bp)]={m:policy_pair(policy,"nominal_"+m,"dro_"+m,idx)
                             for m in ALL_RISK_INPUTS}
    output={"exploratory":True,"cap":.15,"selected_validation_policy":selected,
            "frozen_radius":params["dro_radius"],
            "method":{"forecast":"5,000 paired circular moving-block draws; 60 daily origins per block",
                      "decision":"5,000 paired circular moving-block draws; 12 decisions per block",
                      "interval":"95% percentile, conditional on saved paths; no multiple-comparison adjustment"},
            "forecast":forecast,"decision":decisions,"paired_decision_intervals":paired,
            "cost_sensitivity":costs,"paired_cost_intervals":cost_pairs,
            "sparse_feature_support_validation":json.loads((HERE/"validation_selection.json").read_text())["feature_support_months"],
            "sparse_feature_support_test":json.loads((HERE/"test_refit_audit.json").read_text())["feature_support_months"]}
    (HERE/"RESULTS.json").write_text(json.dumps(output,indent=2)+"\n")

    lines=["# SNR enhancement test: 17 industries + 3 assets", "",
      "**Exploratory results.** The 15% cap applies to all 20 assets. The underlying data, 2000–2009 training, 2010–2014 validation, 2015–September 2026 test, 10 bp base cost, 95% CVaR, 500 scenarios, monthly completed-label refits, and execution timing follow the frozen cross-asset protocol. Later periods were already inspected in the broader project. Treasury returns are yield approximations and gold has a source splice.", "",
      f"The baseline Ridge alpha ({params['ridge_alpha']}) and PCA component count ({params['pca_components']}) were inherited from pre-2015 validation. LASSO alpha ({params['lasso_alpha']}) was reproduced by four expanding training-only folds. The 15%-cap DRO radius **{params['dro_radius']}** was selected on baseline Ridge validation decisions and held fixed for all methods. The forecast combination is an untuned average of Ridge, LASSO, PCA-Ridge, and MLP. Validation selected **{selected}** by mean return minus half CVaR before the new test evaluation.", "",
      "## Forecast results", "",
      "All models are evaluated against the **original unsmoothed** next-five-day RMS target. Lower MAE and QLIKE are better. Paired intervals compare daily-origin average losses against baseline Ridge.", "",
      "| Forecast input | Validation MAE | Test MAE | Test QLIKE | Test MAE minus Ridge, pp [95%] | Test QLIKE minus Ridge [95%] |",
      "|---|---:|---:|---:|---:|---:|"]
    for method in ALL_RISK_INPUTS:
        val=forecast["validation"]["metrics"][method]
        testm=forecast["combined_2015_2026"]["metrics"][method]
        if method=="ridge":mae=qlike="reference"
        elif method=="trailing_5d":
            x=forecast["combined_2015_2026"]["paired_intervals"]["ridge"]
            def reverse(value):
                return {"estimate":-value["estimate"],
                        "lower_95":-value["upper_95"],"upper_95":-value["lower_95"]}
            mae=format_interval(reverse(x["mae_minus_trailing_5d"]),100)
            qlike=format_interval(reverse(x["qlike_minus_trailing_5d"]))
        else:
            x=forecast["combined_2015_2026"]["paired_intervals"][method]
            mae=format_interval(x["mae_minus_ridge"],100)
            qlike=format_interval(x["qlike_minus_ridge"])
        lines.append(f"| {method} | {100*val['mae']:.3f}% | {100*testm['mae']:.3f}% | {testm['qlike']:.3f} | {mae} | {qlike} |")
    lines += ["", "## Portfolio outcomes at 10 bp", "",
              "Wealth starts at one; CVaR is the observed worst-5% five-day net loss. Every saved target weight is nonnegative, sums to one, and respects the 15% cap.", "",
              "| Policy | Wealth | CVaR | Mean L1 turnover | Excess Sharpe | Max drawdown |",
              "|---|---:|---:|---:|---:|---:|"]
    for policy in POLICIES:
        m=decisions["combined_2015_2026"]["metrics"][policy]
        lines.append(f"| {policy} | {m['terminal_wealth']:.3f} | {100*m['cvar_95_net_loss']:.3f}% | {m['mean_l1_turnover']:.3f} | {m['excess_sharpe_annualized']:.3f} | {100*m['daily_max_drawdown']:.2f}% |")
    lines += ["", "## Paired decision intervals at 10 bp", "",
              "Positive wealth favors the first policy. These are unadjusted 95% intervals conditional on fitted policy paths.", "",
              "| Comparison | Wealth difference [95%] | CVaR difference, pp [95%] |",
              "|---|---:|---:|"]
    pp=paired["combined_2015_2026"]
    for method in METHODS:
        pair=pp["nominal_vs_ridge"][method]
        lines.append(f"| nominal {method} - nominal Ridge | {format_interval(pair['wealth_difference'])} | {format_interval(pair['cvar_difference'],100)} |")
    for method in ALL_RISK_INPUTS:
        pair=pp["nominal_vs_dro"][method]
        lines.append(f"| nominal - DRO, {method} | {format_interval(pair['wealth_difference'])} | {format_interval(pair['cvar_difference'],100)} |")
    pair=pp["equal_vs_validation_selected"]
    lines.append(f"| equal - validation-selected {selected} | {format_interval(pair['wealth_difference'])} | {format_interval(pair['cvar_difference'],100)} |")
    lines += ["", "## Interpretation", ""]
    improved=[m for m in METHODS if forecast["combined_2015_2026"]["paired_intervals"][m]["mae_minus_ridge"]["upper_95"]<0]
    improved_qlike=[m for m in METHODS if forecast["combined_2015_2026"]["paired_intervals"][m]["qlike_minus_ridge"]["upper_95"]<0]
    improved_decision=[m for m in METHODS if pp["nominal_vs_ridge"][m]["wealth_difference"]["lower_95"]>0]
    lines.append("Against Ridge, the unadjusted paired MAE interval excludes zero in favor of " +
                 (", ".join(improved) if improved else "none of the five SNR methods") + ". " +
                 "The QLIKE interval favors " +
                 (", ".join(improved_qlike) if improved_qlike else "none of the five SNR methods") + ". " +
                 "The paired nominal-portfolio wealth interval excludes zero in favor of " +
                 (", ".join(improved_decision) if improved_decision else "none of the five SNR methods") +
                 ". At 10 bp, the nominal-minus-DRO Ridge wealth interval is below zero, favoring DRO within this saved-path comparison, while its CVaR interval crosses zero. Equal weights have higher observed wealth than the validation-selected capped policy, but the wealth interval crosses zero and equal weights have higher CVaR. These tests are exploratory and multiple methods were compared; an interval excluding zero is not a confirmatory guarantee.")
    lines += ["", "## Reproduction and limits", "",
              "`validation_selection.json` records LASSO CV, monthly sparse support, and the 15%-cap radius search. `test_refit_audit.json` records every monthly training/exit cutoff. `BASELINE_REPRODUCTION.json` checks the unchanged main equal-weight and nominal Ridge paths. `RESULTS.json` includes validation, 2015–2025, 2026, 0/5/10/25 bp outcomes and all paired intervals. The combined test includes one late-2025 decision whose five-day outcome exits in 2026, so period decision counts do not add exactly. Training-label smoothing averages only v[t-4] through v[t] whose exits were complete at each refit; it does not smooth test outcomes. Cash1Y/Bond10Y are approximations, gold has a source change, and transaction costs are assumed. No live profitability or causal conclusion follows.", ""]
    (HERE/"SUMMARY.md").write_text("\n".join(lines))
    cost_lines=["# SNR decision cost sensitivity", "",
                "All entries use the fixed 15% cap and same saved forecasts. Nominal/DRO optimizers were re-solved at each assumed cost; `RESULTS.json` contains exact metrics and paired intervals.", "",
                "| Cost | Forecast input | Nominal wealth | DRO wealth | Nominal CVaR | DRO CVaR | Nominal-minus-DRO wealth [95%] |",
                "|---:|---|---:|---:|---:|---:|---:|"]
    for entry in costs:
        bp=round(entry["cost"]*10000)
        for method in ALL_RISK_INPUTS:
            a=entry["metrics"]["nominal_"+method];b=entry["metrics"]["dro_"+method]
            pair=cost_pairs[str(bp)][method]
            cost_lines.append(f"| {bp} bp | {method} | {a['terminal_wealth']:.3f} | {b['terminal_wealth']:.3f} | {100*a['cvar_95_net_loss']:.3f}% | {100*b['cvar_95_net_loss']:.3f}% | {format_interval(pair['wealth_difference'])} |")
    cost_lines += ["", "All test comparisons are exploratory. Different assumed costs can change optimized weights as well as deducted trading expenses.", ""]
    (HERE/"COST_SENSITIVITY.md").write_text("\n".join(cost_lines))
    print(json.dumps({"test_rows":len(test),"test_decisions":decisions["combined_2015_2026"]["decision_count"],
                      "mae_improvements_vs_ridge":improved,"qlike_improvements_vs_ridge":improved_qlike,
                      "wealth_improvements_vs_ridge":improved_decision},indent=2))


if __name__=="__main__":main()
