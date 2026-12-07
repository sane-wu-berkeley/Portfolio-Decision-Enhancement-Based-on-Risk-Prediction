"""Summarize matched 10-industry cap decision paths; no models are rerun."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
CASES=("cap20","cap30","no_cap")
POLICIES=("equal","nominal_trailing","nominal_ridge","dro_ridge",
          "nominal_gradient_boosting","nominal_mlp","nominal_lasso","nominal_pca")
ASSETS=("NoDur","Durbl","Manuf","Enrgy","HiTec","Telcm","Shops","Hlth","Utils","Other")
N_BOOT=5000
SEED=20261205
BLOCK=12


def read_csv(path):
    with path.open(newline="") as stream:return list(csv.DictReader(stream))


def write_csv(path,rows):
    with path.open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def wealth(returns):return np.exp(np.log1p(returns).sum(axis=-1))


def cvar(returns):
    tail=math.ceil(.05*returns.shape[-1])
    losses=-returns
    return np.partition(losses,-tail,axis=-1)[...,-tail:].mean(axis=-1)


def interval(point,draws):
    lo,hi=np.quantile(draws,[.025,.975])
    return {"estimate":float(point),"lower_95":float(lo),"upper_95":float(hi),
            "excludes_zero":bool(lo>0 or hi<0)}


def indices(n):
    rng=np.random.default_rng(SEED)
    count=math.ceil(n/BLOCK)
    anchors=rng.integers(0,n,size=(N_BOOT,count))
    return ((anchors[:,:,None]+np.arange(BLOCK))%n).reshape(N_BOOT,-1)[:,:n]


def format_interval(x,scale=1,suffix=""):
    return f"{x['estimate']*scale:+.3f}{suffix} [{x['lower_95']*scale:+.3f}{suffix}, {x['upper_95']*scale:+.3f}{suffix}]"


def main():
    paths={};summaries={};costs={};concentration=[];dates_ref=None
    for case in CASES:
        folder=HERE/case
        params=json.loads((folder/"params.json").read_text())
        saved=json.loads((folder/"decision_results.json").read_text())
        summaries[case]=saved
        costs[case]=json.loads((folder/"cost_sensitivity_results.json").read_text())
        raw=read_csv(folder/"combined_2015_2026_decisions.csv")
        dates=sorted({row["decision_date"] for row in raw})
        if dates_ref is not None and dates!=dates_ref:raise ValueError("Unmatched decision dates")
        dates_ref=dates
        by_policy={p:{} for p in POLICIES}
        for row in raw:
            if row["policy"] not in by_policy:raise ValueError("Unexpected policy")
            by_policy[row["policy"]][row["decision_date"]]=row
        if any(set(x)!=set(dates) for x in by_policy.values()):raise ValueError("Incomplete policy dates")
        paths[case]={}
        for policy,rows in by_policy.items():
            returns=np.array([float(rows[d]["net_five_day_return"]) for d in dates])
            turnover=np.array([float(rows[d]["turnover_l1"]) for d in dates])
            paths[case][policy]={"returns":returns,"turnover":turnover}
            expected=saved["combined_2015_2026"]["metrics"][policy]["terminal_wealth"]
            if not np.isclose(wealth(returns),expected,atol=1e-8,rtol=0):
                raise ValueError(f"Saved wealth does not match returns: {case} {policy}")
            for day in dates:
                w=np.array([float(rows[day]["weight_"+a]) for a in ASSETS])
                if w.min() < -1e-7 or abs(w.sum()-1)>1e-7:
                    raise ValueError("Invalid long-only weight vector")
                if params["asset_cap"] is not None and w.max()>params["asset_cap"]+1e-6:
                    raise ValueError("Industry cap exceeded")
                hhi=float(np.sum(w*w))
                concentration.append({"case":case,"policy":policy,"decision_date":day,
                    "active_industries_gt_1pct":int((w>.01).sum()),
                    "max_single_industry_weight":float(w.max()),"hhi":hhi,
                    "effective_number_assets":1/hhi,"top3_weight_sum":float(np.sort(w)[-3:].sum())})
    if len(dates_ref)!=590:raise ValueError("Unexpected decision count")
    # Equal weights must be identical across all constraints.
    for case in CASES[1:]:
        if not np.array_equal(paths[case]["equal"]["returns"],paths[CASES[0]]["equal"]["returns"]):
            raise ValueError("Equal-weight control changed")
    idx=indices(len(dates_ref))
    comparisons={}
    for first,second in (("cap30","cap20"),("no_cap","cap20"),("no_cap","cap30")):
        key=f"{first}_minus_{second}"
        comparisons[key]={}
        for policy in POLICIES:
            a=paths[first][policy];b=paths[second][policy]
            change=a["turnover"]-b["turnover"]
            comparisons[key][policy]={
                "wealth_difference":interval(wealth(a["returns"])-wealth(b["returns"]),
                                             wealth(a["returns"][idx])-wealth(b["returns"][idx])),
                "cvar_difference":interval(cvar(a["returns"])-cvar(b["returns"]),
                                           cvar(a["returns"][idx])-cvar(b["returns"][idx])),
                "turnover_difference":interval(change.mean(),change[idx].mean(axis=1))}
    summary={"method":{"matched_universe":"10 Kenneth French industries",
                       "forecast_source":"experiments/clean_re_run, unchanged",
                       "bootstrap":"paired circular moving block, percentile 95%",
                       "replicates":N_BOOT,"seed":SEED,"block_length_decisions":BLOCK,
                       "cost_grid_bp":[0,5,10,25],
                       "radius_note":"Original 15%-cap validation radius held fixed; no retuning"},
             "comparisons":comparisons,"concentration":{},"point_metrics":{},"cost_sensitivity":{}}
    for case in CASES:
        summary["point_metrics"][case]=summaries[case]
        summary["cost_sensitivity"][case]=costs[case]
        summary["concentration"][case]={}
        for policy in POLICIES:
            subset=[r for r in concentration if r["case"]==case and r["policy"]==policy]
            maxw=np.array([r["max_single_industry_weight"] for r in subset])
            active=np.array([r["active_industries_gt_1pct"] for r in subset])
            hhi=np.array([r["hhi"] for r in subset])
            summary["concentration"][case][policy]={
                "mean_active":float(active.mean()),"mean_max_weight":float(maxw.mean()),
                "mean_hhi":float(hhi.mean()),"mean_effective_assets":float(np.mean(1/hhi)),
                "share_max_over_30pct":float(np.mean(maxw>.3)),
                "share_max_over_50pct":float(np.mean(maxw>.5)),
                "share_fewer_than_3_active":float(np.mean(active<3))}
    (HERE/"RESULTS.json").write_text(json.dumps(summary,indent=2)+"\n")
    write_csv(HERE/"concentration_metrics.csv",concentration)
    lines=["# 10-industry cap sensitivity: 20%, 30%, and no cap", "",
           "The 2015–September 2026 portfolio test uses the same saved 10-industry forecasts, assets, dates, return scenarios, model settings, CVaR confidence, and assumed costs. Only the **single-industry upper weight bound** changes. All policies stay long-only and fully invested. K-means cluster constraints are excluded from all three settings. The DRO radius was selected under the original 15% cap and is held fixed; this is an exploratory sensitivity, not a new validation-selected policy.", "",
           "## Combined results at 10 bp", "",
           "Wealth begins at 1. CVaR is the observed worst-5% five-day net loss; turnover is mean L1 weight change.", "",
           "| Policy | 20% wealth | 30% wealth | No-cap wealth | 20% CVaR | 30% CVaR | No-cap CVaR |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for policy in POLICIES:
        vals=[summaries[case]["combined_2015_2026"]["metrics"][policy] for case in CASES]
        lines.append(f"| {policy} | {vals[0]['terminal_wealth']:.3f} | {vals[1]['terminal_wealth']:.3f} | {vals[2]['terminal_wealth']:.3f} | "
                     f"{vals[0]['cvar_95_net_loss']*100:.3f}% | {vals[1]['cvar_95_net_loss']*100:.3f}% | {vals[2]['cvar_95_net_loss']*100:.3f}% |")
    lines += ["", "## Separate calendar slices at 10 bp", "",
              "Each slice restarts wealth at 1; the 2026 check ends in September. Its 37 decisions make CVaR especially variable.", "",
              "| Period | Policy | 20% wealth | 30% wealth | No-cap wealth | 20% CVaR | 30% CVaR | No-cap CVaR |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for period in ("historical_2015_2025","short_2026"):
        for policy in ("equal","nominal_trailing","nominal_ridge","dro_ridge"):
            vals=[summaries[case][period]["metrics"][policy] for case in CASES]
            lines.append(f"| {period} | {policy} | {vals[0]['terminal_wealth']:.3f} | "
                         f"{vals[1]['terminal_wealth']:.3f} | {vals[2]['terminal_wealth']:.3f} | "
                         f"{vals[0]['cvar_95_net_loss']*100:.3f}% | "
                         f"{vals[1]['cvar_95_net_loss']*100:.3f}% | "
                         f"{vals[2]['cvar_95_net_loss']*100:.3f}% |")
    lines += ["", "## Paired cap differences at 10 bp", "",
              "5,000 paired circular moving-block draws of 12 decisions; 95% percentile intervals. Positive wealth favors the first setting. Negative CVaR means lower tail loss.", "",
              "| Policy and comparison | Wealth difference [95% interval] | CVaR difference, pp [95% interval] | Turnover difference [95% interval] |",
              "|---|---:|---:|---:|"]
    for first,second in (("cap30","cap20"),("no_cap","cap20"),("no_cap","cap30")):
        for policy in POLICIES:
            item=comparisons[f"{first}_minus_{second}"][policy]
            lines.append(f"| {policy}: {first} - {second} | {format_interval(item['wealth_difference'])} | "
                         f"{format_interval(item['cvar_difference'],100,' pp')} | {format_interval(item['turnover_difference'])} |")
    lines += ["", "## Cost sensitivity: terminal wealth", "",
              "The optimizers are solved anew at each assumed proportional cost while all other settings stay fixed.", "",
              "| Cost | 20% nominal Ridge | 30% nominal Ridge | No-cap nominal Ridge | 20% DRO Ridge | 30% DRO Ridge | No-cap DRO Ridge |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for bp in (0,5,10,25):
        vals={case:next(item for item in costs[case] if round(item["cost"]*10000)==bp)["metrics"] for case in CASES}
        lines.append(f"| {bp} bp | {vals['cap20']['nominal_ridge']['terminal_wealth']:.3f} | "
                     f"{vals['cap30']['nominal_ridge']['terminal_wealth']:.3f} | "
                     f"{vals['no_cap']['nominal_ridge']['terminal_wealth']:.3f} | "
                     f"{vals['cap20']['dro_ridge']['terminal_wealth']:.3f} | "
                     f"{vals['cap30']['dro_ridge']['terminal_wealth']:.3f} | "
                     f"{vals['no_cap']['dro_ridge']['terminal_wealth']:.3f} |")
    lines += ["", "## Concentration at 10 bp", "",
              "Active industries have target weight strictly above 1%. The maximum-weight frequency is measured over 590 matched rebalance dates. Full per-date metrics are in `concentration_metrics.csv`.", "",
              "| Policy | Cap | Mean active | Mean largest weight | Mean effective assets | Max >50% |",
              "|---|---:|---:|---:|---:|---:|"]
    for policy in ("nominal_trailing","nominal_ridge","dro_ridge","equal"):
        for case in CASES:
            x=summary["concentration"][case][policy]
            lines.append(f"| {policy} | {case} | {x['mean_active']:.2f} | {x['mean_max_weight']*100:.2f}% | "
                         f"{x['mean_effective_assets']:.2f} | {x['share_max_over_50pct']*100:.2f}% |")
    lines += ["", "## Reproduction and limits", "",
              "`run_cap_sensitivity.py` reads frozen clean-rerun forecast and return CSVs, checks the old 15%-cap result, and writes the three matched decision sets. `analyze_caps.py` reads those decision files for paired intervals and concentration. The 2026 data end September 2026. French industry portfolios are research constructs and transaction costs are assumed. The 20%, 30%, and no-cap settings were proposed after the original results were inspected; the intervals do not undo that inspection.", ""]
    (HERE/"CAP_COMPARISON.md").write_text("\n".join(lines))
    print(json.dumps({case:{p:round(summaries[case]["combined_2015_2026"]["metrics"][p]["terminal_wealth"],4)
                            for p in ("equal","nominal_ridge","dro_ridge")} for case in CASES},indent=2))


if __name__=="__main__":main()
