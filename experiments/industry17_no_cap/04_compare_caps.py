"""Compare no cap against matched 20% and 30% industry-cap paths."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
CASES={"20%":ROOT/"industry17_cap20","30%":ROOT/"industry17_cap30","none":HERE}
POLICIES=("equal","nominal_trailing","nominal_ridge","dro_ridge",
          "nominal_gradient_boosting","nominal_mlp","nominal_lasso","nominal_pca")


def load_boot():
    spec=importlib.util.spec_from_file_location("no_cap_boot",HERE/"03_uncertainty_analysis.py")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_rows(path:Path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def paths(folder:Path):
    rows=load_rows(folder/"combined_2015_2026_decisions.csv")
    dates=sorted({r["decision_date"] for r in rows})
    by_policy={p:{} for p in POLICIES}
    for row in rows:
        if row["policy"] in by_policy:
            by_policy[row["policy"]][row["decision_date"]]=row
    if any(set(x)!=set(dates) for x in by_policy.values()):
        raise ValueError("Unpaired policy dates")
    result={}
    for name,records in by_policy.items():
        result[name]={"returns":np.array([float(records[d]["net_five_day_return"]) for d in dates]),
                      "turnover":np.array([float(records[d]["turnover_l1"]) for d in dates])}
    return dates,result


def fmt(x,scale=1,suffix=""):
    return f"{x['estimate']*scale:+.3f}{suffix} [{x['lower_95']*scale:+.3f}{suffix}, {x['upper_95']*scale:+.3f}{suffix}]"


def main():
    boot=load_boot()
    forecast_hashes={name:hashlib.sha256((folder/"test_forecasts.csv").read_bytes()).hexdigest()
                     for name,folder in CASES.items()}
    if len(set(forecast_hashes.values()))!=1:
        raise ValueError("Forecast files differ among cap settings")
    all_paths={}
    dates=None
    metrics={}
    for name,folder in CASES.items():
        current,p=paths(folder)
        if dates is not None and current!=dates:
            raise ValueError("Decision dates differ among cap settings")
        dates=current
        all_paths[name]=p
        metrics[name]=json.loads((folder/"test_decision_results.json").read_text())["combined_2015_2026"]["metrics"]
        for policy in POLICIES:
            if not np.isclose(boot.wealth(p[policy]["returns"]),metrics[name][policy]["terminal_wealth"],atol=1e-8,rtol=0):
                raise ValueError(f"Return path does not reproduce wealth: {name} {policy}")
    idx=boot.draw_indices(len(dates),12,np.arange(len(dates)),20261205)
    out={"method":{"comparison":"uncapped minus capped, identical forecasts and decisions",
                   "forecast_sha256":next(iter(forecast_hashes.values())),
                   "decisions":len(dates),"bootstrap_draws":5000,"block_length_decisions":12,
                   "bootstrap_seed":20261205},"comparisons":{},"cost_sensitivity":{},"concentration":{}}
    for cap in ("20%","30%"):
        result={}
        for policy in POLICIES:
            a=all_paths["none"][policy];b=all_paths[cap][policy]
            pair=boot.policy_pair(a["returns"],b["returns"],idx)
            delta=a["turnover"]-b["turnover"]
            pair["turnover_difference"]=boot.interval(delta.mean(),delta[idx].mean(axis=1))
            result[policy]=pair
        out["comparisons"]["none_minus_"+cap]=result
    cost_sets={name:json.loads((folder/"cost_sensitivity_results.json").read_text()) for name,folder in CASES.items()}
    for cost in (0,5,10,25):
        row={}
        for name in CASES:
            item=next(x for x in cost_sets[name] if round(x["cost"]*10000)==cost)
            row[name]={p:{"wealth":item["metrics"][p]["terminal_wealth"],
                          "cvar":item["metrics"][p]["cvar_95_net_loss"]}
                       for p in ("equal","nominal_ridge","dro_ridge")}
        out["cost_sensitivity"][str(cost)]=row
    raw=load_rows(HERE/"combined_2015_2026_decisions.csv")
    for policy in ("nominal_trailing","nominal_ridge","dro_ridge"):
        relevant=[r for r in raw if r["policy"]==policy]
        cols=[k for k in relevant[0] if k.startswith("weight_")]
        maxima=np.array([max(float(r[k]) for k in cols) for r in relevant])
        out["concentration"][policy]={"max_single_industry_weight":float(maxima.max()),
                                        "mean_largest_industry_weight":float(maxima.mean()),
                                        "decisions_largest_weight_over_50pct":int((maxima>.5).sum())}
    (HERE/"cap_comparison_intervals.json").write_text(json.dumps(out,indent=2)+"\n")
    lines=["# Matched 17-industry cap comparison", "",
           "The same forecast file, model settings, dates, costs, and DRO radius are used for 20%, 30%, and no-cap policies. "
           "The no-cap portfolios remain long-only and fully invested. There is no cluster cap in the no-cap run; "
           "group-policy comparisons are omitted. The DRO radius was selected under the 20% cap and was not reselected.", "",
           "## Combined 2015-2026 results at 10 bp", "",
           "| Policy | 20% wealth | 30% wealth | No-cap wealth | 20% CVaR | 30% CVaR | No-cap CVaR |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for policy in POLICIES:
        v=[metrics[n][policy] for n in ("20%","30%","none")]
        lines.append(f"| {policy} | {v[0]['terminal_wealth']:.3f} | {v[1]['terminal_wealth']:.3f} | {v[2]['terminal_wealth']:.3f} | "
                     f"{v[0]['cvar_95_net_loss']*100:.3f}% | {v[1]['cvar_95_net_loss']*100:.3f}% | {v[2]['cvar_95_net_loss']*100:.3f}% |")
    lines += ["", "## Paired no-cap minus capped intervals", "",
              "5,000 circular moving-block draws of 12 decisions, 95% percentile intervals. Positive wealth favors no cap; negative CVaR means lower tail loss with no cap.", "",
              "| Policy and comparator | Wealth difference [95% interval] | CVaR difference, pp [95% interval] | Turnover difference [95% interval] |",
              "|---|---:|---:|---:|"]
    for cap in ("20%","30%"):
        for policy in POLICIES:
            x=out["comparisons"]["none_minus_"+cap][policy]
            lines.append(f"| {policy}: no cap - {cap} | {fmt(x['wealth_difference'])} | {fmt(x['cvar_difference'],100,' pp')} | {fmt(x['turnover_difference'])} |")
    lines += ["", "## Cost sensitivity: terminal wealth", "",
              "| Cost | 20% nominal Ridge | 30% nominal Ridge | No-cap nominal Ridge | 20% DRO Ridge | 30% DRO Ridge | No-cap DRO Ridge |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for cost,row in out["cost_sensitivity"].items():
        lines.append(f"| {cost} bp | {row['20%']['nominal_ridge']['wealth']:.3f} | {row['30%']['nominal_ridge']['wealth']:.3f} | {row['none']['nominal_ridge']['wealth']:.3f} | "
                     f"{row['20%']['dro_ridge']['wealth']:.3f} | {row['30%']['dro_ridge']['wealth']:.3f} | {row['none']['dro_ridge']['wealth']:.3f} |")
    lines += ["", "## Uncapped concentration", "",
              "| Policy | Maximum single-industry weight | Mean largest-industry weight | Decisions above 50% |",
              "|---|---:|---:|---:|"]
    for policy,v in out["concentration"].items():
        lines.append(f"| {policy} | {v['max_single_industry_weight']*100:.1f}% | {v['mean_largest_industry_weight']*100:.1f}% | "
                     f"{v['decisions_largest_weight_over_50pct']}/{len(dates)} |")
    lines += ["", "The no-cap experiment was requested after seeing capped results; comparisons are exploratory. "
              "Bootstrap intervals condition on the fitted policy paths and do not correct for this sequential inspection.", ""]
    (HERE/"CAP_COMPARISON.md").write_text("\n".join(lines))
    print(json.dumps({p:out["comparisons"]["none_minus_20%"][p] for p in ("nominal_ridge","dro_ridge")},indent=2))


if __name__=="__main__":main()
