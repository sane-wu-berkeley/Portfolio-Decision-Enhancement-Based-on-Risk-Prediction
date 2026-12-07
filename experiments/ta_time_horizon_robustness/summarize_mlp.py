"""Paired forecast and decision comparisons for the fixed backpropagation MLP."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict

import numpy as np

import run_robustness as core
from summarize import bootstrap_mean, paired_cvar


def read_errors(path,pred_col,asset_col):
    totals=defaultdict(lambda:defaultdict(lambda:[0.,0.,0,0.,0.]))
    with path.open(newline="") as f:
        for r in csv.DictReader(f):
            study=r["study"]
            if study not in ("horizon","window","block"):continue
            key=(study,r["setting"],int(r["horizon"]))
            y=float(r["actual_rms"]);p=float(r[pred_col]);err=abs(y-p)
            rec=totals[key][r["date"]]
            rec[0]+=err;rec[1]+=(y-p)**2;rec[2]+=1
            if core.ASSETS.index(r[asset_col])<core.EQUITY_COUNT:rec[3]+=err
            else:rec[4]+=err
    return totals


def compare(a,b,key):
    aa=a[key];bb=b[key];dates=sorted(set(aa)&set(bb))
    if set(aa)!=set(bb):raise ValueError(f"Unmatched dates: {key}")
    am=np.array([aa[d][0]/aa[d][2] for d in dates]);bm=np.array([bb[d][0]/bb[d][2] for d in dates])
    if not np.all(np.array([aa[d][2] for d in dates])==np.array([bb[d][2] for d in dates])):
        raise ValueError(f"Different asset counts {key}")
    return {"dates":len(dates),"asset_rows":int(sum(aa[d][2] for d in dates)),
            "ridge_mae":float(am.mean()),"mlp_mae":float(bm.mean()),
            "ridge_rmse":float(np.sqrt(sum(aa[d][1] for d in dates)/sum(aa[d][2] for d in dates))),
            "mlp_rmse":float(np.sqrt(sum(bb[d][1] for d in dates)/sum(bb[d][2] for d in dates))),
            "paired_mlp_minus_ridge_mae_ci":bootstrap_mean(bm-am,20)}


def read_wealth(path):
    d=defaultdict(dict)
    with path.open(newline="") as f:
        for r in csv.DictReader(f):d[(r["horizon"],r["policy"])][r["date"]]=float(r["wealth"])
    return d


def decision_pair(wealth,h,left,right):
    a=wealth[(str(h),left)];b=wealth[(str(h),right)]
    days=sorted(set(a)&set(b))
    if len(days)!=len(a) or len(days)!=len(b):raise ValueError("Decision dates do not match")
    av=np.array([a[d] for d in days]);bv=np.array([b[d] for d in days])
    return {"annualized_log_growth_difference_ci":[252*x for x in bootstrap_mean(np.diff(np.log(bv))-np.diff(np.log(av)),60)],
            "twenty_day_cvar_loss_difference_ci":paired_cvar(av,bv)}


def main():
    arg=argparse.ArgumentParser()
    arg.add_argument("--universe",choices=("industry10","industry17","industry10_plus3","industry17_plus3"),required=True)
    args=arg.parse_args();core.configure(args.universe)
    root=core.HERE;out=root/"mlp_backprop"
    ridge=read_errors(root/"exploratory_forecasts.csv","ridge_rms","industry")
    mlp=read_errors(out/"evaluation_forecasts.csv","mlp_rms","asset")
    rb=read_errors(root/"block_forecasts.csv","ridge_rms","industry")
    mb=read_errors(out/"validation_forecasts.csv","mlp_rms","asset")
    original=json.loads((root/"decision_horizon_results.json").read_text())
    decision=json.loads((out/"decision_results.json").read_text())
    wealth=read_wealth(out/"decision_daily_wealth.csv")
    result={"universe":core.UNIVERSE,"architecture":json.loads((out/"evaluation_metrics.json").read_text())["architecture"],
            "status":"exploratory","horizons":{},"windows":{},"blocks":{},"decisions":{}}
    for h in core.HORIZONS:
        key=("horizon",str(h),h)
        result["horizons"][str(h)]=compare(ridge,mlp,key)
        for policy in ("equal","nominal_trailing","nominal_ridge"):
            a=original["horizons"][str(h)][policy]["terminal_wealth"]
            b=decision["horizons"][str(h)][policy]["terminal_wealth"]
            if abs(a-b)>1e-8:raise ValueError(f"Original policy changed: {h} {policy}: {a} vs {b}")
        result["decisions"][str(h)]={"policies":decision["horizons"][str(h)],
            "mlp_vs_ridge":decision_pair(wealth,h,"nominal_ridge","nominal_mlp"),
            "mlp_vs_equal":decision_pair(wealth,h,"equal","nominal_mlp")}
    for w in core.WINDOWS:
        key=("window",str(w),5)
        result["windows"][str(w)]=compare(ridge,mlp,key)
    for block in ("2000-2004","2005-2009","2010-2014"):
        key=("block",block,5)
        result["blocks"][block]=compare(rb,mb,key)
    (out/"paired_results.json").write_text(json.dumps(result,indent=2)+"\n")
    lines=[f"# Fixed small backpropagation MLP: {core.UNIVERSE}","",
        "A 16-unit, one-hidden-layer ReLU MLP was trained on log RMS risk by backpropagation with Adam. L2 penalty 10, at most 120 epochs, and early stopping on 10% of **completed past training rows** were fixed from the prior five-day work. The random internal early-stopping split stays entirely inside each past training window; it is not a chronological model-selection test. Monthly scalers and weights were refitted using only completed labels. The 2015–2026 results are exploratory because those years had already been inspected.","",
        "## Historical five-year blocks","",
        "| Scored year | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval |",
        "|---|---:|---:|---:|"]
    for name in ("2000-2004","2005-2009","2010-2014"):
        x=result["blocks"][name];c=x["paired_mlp_minus_ridge_mae_ci"]
        lines.append(f"| {name[-4:]} | {100*x['ridge_mae']:.3f}% | {100*x['mlp_mae']:.3f}% | {100*c[0]:+.3f} [{100*c[1]:+.3f}, {100*c[2]:+.3f}] pp |")
    lines.extend(["","## Five-day target by training-window length","",
        "| Training window | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval |",
        "|---|---:|---:|---:|"])
    for w in core.WINDOWS:
        x=result["windows"][str(w)];c=x["paired_mlp_minus_ridge_mae_ci"]
        lines.append(f"| {w} years | {100*x['ridge_mae']:.3f}% | {100*x['mlp_mae']:.3f}% | {100*c[0]:+.3f} [{100*c[1]:+.3f}, {100*c[2]:+.3f}] pp |")
    lines.extend(["","## Horizon sensitivity: five-year monthly refits","",
        "| Horizon | Ridge MAE | MLP MAE | Paired MLP minus Ridge MAE, 95% interval | Ridge wealth | MLP wealth |",
        "|---|---:|---:|---:|---:|---:|"])
    for h in core.HORIZONS:
        x=result["horizons"][str(h)];c=x["paired_mlp_minus_ridge_mae_ci"]
        rd=decision["horizons"][str(h)]["nominal_ridge"]["terminal_wealth"]
        md=decision["horizons"][str(h)]["nominal_mlp"]["terminal_wealth"]
        lines.append(f"| {h}{' (post-hoc)' if h==30 else ''} | {100*x['ridge_mae']:.3f}% | {100*x['mlp_mae']:.3f}% | {100*c[0]:+.3f} [{100*c[1]:+.3f}, {100*c[2]:+.3f}] pp | {rd:.3f} | {md:.3f} |")
    h5=result["horizons"]["5"];i5=result["decisions"]["5"]["mlp_vs_ridge"]
    lines.extend(["",f"For the five-day reference, the paired MLP-minus-Ridge MAE difference is {100*h5['paired_mlp_minus_ridge_mae_ci'][0]:+.3f} pp, with 95% interval [{100*h5['paired_mlp_minus_ridge_mae_ci'][1]:+.3f}, {100*h5['paired_mlp_minus_ridge_mae_ci'][2]:+.3f}]. The paired annualized log-growth difference for its capped nominal policy is {100*i5['annualized_log_growth_difference_ci'][0]:+.2f} percentage points, interval [{100*i5['annualized_log_growth_difference_ci'][1]:+.2f}, {100*i5['annualized_log_growth_difference_ci'][2]:+.2f}]. Compare prediction and decision outcomes separately.","",
        "The decision layer holds the same dates, 15% cap on every asset, 10 bp assumed proportional cost, 95% CVaR, and 500 completed joint scenarios for Ridge and MLP. Horizon changes still alter trading cadence and target distribution, so raw MAE across horizons cannot establish the best horizon. Thirty days was added after earlier horizon results were viewed. The two Treasury returns in mixed universes are approximations; costs and execution are assumptions. No live-profitability claim is made.","",
        "Full paired growth and tail-risk intervals, turnover, drawdown, and daily wealth are saved beside this summary. Reproduce using `mlp_backprop.py validation --universe NAME`, then `mlp_backprop.py evaluation --universe NAME`, `decision_mlp.py --universe NAME`, and `summarize_mlp.py --universe NAME` from the parent robustness folder with the project `.venv/bin/python`."])
    (out/"RESULTS.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":main()
