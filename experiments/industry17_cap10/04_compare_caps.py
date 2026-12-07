"""Matched 17-industry comparison of 10%, 15%, 20%, 30%, and no industry cap."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
CASES={"10%":HERE,"15%":ROOT/"industry17_cap15","20%":ROOT/"industry17_cap20",
       "30%":ROOT/"industry17_cap30","none":ROOT/"industry17_no_cap"}
POLICIES=("equal","nominal_trailing","nominal_ridge","dro_ridge",
          "nominal_gradient_boosting","nominal_mlp","nominal_lasso","nominal_pca")


def load_boot():
    spec=importlib.util.spec_from_file_location("cap15_boot",HERE/"03_uncertainty_analysis.py")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def load_csv(path):
    with path.open(newline="") as stream:return list(csv.DictReader(stream))


def paths(folder):
    raw=load_csv(folder/"combined_2015_2026_decisions.csv")
    dates=sorted({x["decision_date"] for x in raw})
    grouped={p:{} for p in POLICIES}
    for row in raw:
        if row["policy"] in grouped:grouped[row["policy"]][row["decision_date"]]=row
    if any(set(group)!=set(dates) for group in grouped.values()):raise ValueError("Unmatched decision dates")
    out={}
    for policy,group in grouped.items():
        out[policy]={"returns":np.array([float(group[d]["net_five_day_return"]) for d in dates]),
                     "turnover":np.array([float(group[d]["turnover_l1"]) for d in dates])}
    return dates,out


def fmt(x,scale=1,suffix=""):
    return f"{x['estimate']*scale:+.3f}{suffix} [{x['lower_95']*scale:+.3f}{suffix}, {x['upper_95']*scale:+.3f}{suffix}]"


def main():
    boot=load_boot()
    hashes={case:hashlib.sha256((folder/"test_forecasts.csv").read_bytes()).hexdigest()
            for case,folder in CASES.items()}
    if len(set(hashes.values()))!=1:raise ValueError("Forecasts are not identical")
    saved={};all_paths={};dates=None;costs={}
    for case,folder in CASES.items():
        current,path=paths(folder)
        if dates is not None and current!=dates:raise ValueError("Decision dates differ")
        dates=current
        all_paths[case]=path
        saved[case]=json.loads((folder/"test_decision_results.json").read_text())["combined_2015_2026"]
        costs[case]=json.loads((folder/"cost_sensitivity_results.json").read_text())
        for policy in POLICIES:
            expected=saved[case]["metrics"][policy]["terminal_wealth"]
            if not np.isclose(boot.wealth(path[policy]["returns"]),expected,atol=1e-8,rtol=0):
                raise ValueError(f"Saved wealth does not match policy path: {case} {policy}")
    idx=boot.draw_indices(len(dates),12,np.arange(len(dates)),20261206)
    comparisons={}
    for second in ("15%","20%","30%","none"):
        result={}
        for policy in POLICIES:
            a=all_paths["10%"][policy];b=all_paths[second][policy]
            pair=boot.policy_pair(a["returns"],b["returns"],idx)
            delta=a["turnover"]-b["turnover"]
            pair["turnover_difference"]=boot.interval(delta.mean(),delta[idx].mean(axis=1))
            result[policy]=pair
        comparisons["10%_minus_"+second]=result
    out={"method":{"comparison":"10% minus comparator on identical 17-industry forecasts",
                   "forecast_sha256":next(iter(hashes.values())),"decisions":len(dates),
                   "bootstrap_draws":5000,"block_length_decisions":12,"seed":20261206,
                   "radius_note":"DRO radius validated under 20% cap and held fixed"},
         "comparisons":comparisons,
         "point_metrics":{case:saved[case] for case in CASES},
         "cost_sensitivity":{case:costs[case] for case in CASES}}
    (HERE/"cap10_comparison_intervals.json").write_text(json.dumps(out,indent=2)+"\n")
    lines=["# Matched 17-industry cap comparison: 10%, 15%, 20%, 30%, and no cap", "",
           "All five settings use the same saved forecasts, assets, dates, model choices, CVaR setting, assumed costs, and DRO radius. Only the per-industry upper bound changes for the eight common policies. The no-cap portfolios remain long-only and fully invested. The separate 40% K-means cluster constraint is reported only for capped runs. The radius was selected under 20% and was not reselected for 10%.", "",
           "## Combined 2015–2026 outcomes at 10 bp", "",
           "| Policy | 10% wealth | 15% wealth | 20% wealth | 30% wealth | No-cap wealth | 10% CVaR | 15% CVaR | 20% CVaR | 30% CVaR | No-cap CVaR |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for policy in POLICIES:
        m=[saved[case]["metrics"][policy] for case in CASES]
        lines.append(f"| {policy} | "+" | ".join(f"{x['terminal_wealth']:.3f}" for x in m)+" | "+" | ".join(f"{100*x['cvar_95_net_loss']:.3f}%" for x in m)+" |")
    lines += ["", "## Paired 10%-minus-comparator intervals at 10 bp", "",
              "5,000 circular moving-block draws of 12 decisions; 95% percentile intervals. Positive wealth favors 10%; negative CVaR means lower tail loss with 10%.", "",
              "| Policy and comparator | Wealth difference [95% interval] | CVaR difference, pp [95% interval] | Turnover difference [95% interval] |",
              "|---|---:|---:|---:|"]
    for other in ("15%","20%","30%","none"):
        for policy in POLICIES:
            x=comparisons["10%_minus_"+other][policy]
            lines.append(f"| {policy}: 10% - {other} | {fmt(x['wealth_difference'])} | {fmt(x['cvar_difference'],100,' pp')} | {fmt(x['turnover_difference'])} |")
    lines += ["", "## Cost sensitivity: terminal wealth", "",
              "| Cost | 10% nominal Ridge | 15% nominal Ridge | 20% nominal Ridge | 30% nominal Ridge | No-cap nominal Ridge | 10% DRO Ridge | 15% DRO Ridge | 20% DRO Ridge | 30% DRO Ridge | No-cap DRO Ridge |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for bp in (0,5,10,25):
        row={case:next(x for x in costs[case] if round(x["cost"]*10000)==bp)["metrics"] for case in CASES}
        values=[row[case][policy]["terminal_wealth"] for policy in ("nominal_ridge","dro_ridge") for case in CASES]
        lines.append(f"| {bp} bp | "+" | ".join(f"{value:.3f}" for value in values)+" |")
    lines += ["", "## Cluster-cap feasibility for the capped group policies", "",
              "The requested 40% K-means cluster cap is separate from the single-industry cap. Any relaxation means the group policy is variable-cap, while the stated per-industry limit stays fixed.", "",
              "| Industry cap | Relaxed decisions | Maximum effective cluster cap | Group nominal wealth | Group DRO wealth |",
              "|---|---:|---:|---:|---:|"]
    for cap in ("10%","15%","20%","30%"):
        row=saved[cap];m=row["metrics"]
        lines.append(f"| {cap} | {row['group_cap_relaxations']}/{row['decision_count']} | {row['max_group_cap_used']*100:.1f}% | {m['group_nominal']['terminal_wealth']:.3f} | {m['group_dro']['terminal_wealth']:.3f} |")
    lines += ["", "The 10% setting was requested after viewing the other cap results, so these comparisons are exploratory. The 2026 data end September 2026. French industry portfolios are research constructs and costs are assumed.", ""]
    (HERE/"CAP_COMPARISON.md").write_text("\n".join(lines))
    print(json.dumps({other:comparisons["10%_minus_"+other]["nominal_ridge"] for other in ("15%","20%","30%","none")},indent=2))


if __name__=="__main__":main()
