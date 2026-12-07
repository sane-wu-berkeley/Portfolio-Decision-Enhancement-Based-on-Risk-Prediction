"""Reproduce paired diagnostics and the TA robustness-study summary."""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import run_robustness as core

HERE=Path(__file__).resolve().parent


def bootstrap_mean(delta,block=20,seed=42,draws=2000):
    delta=np.asarray(delta,dtype=float);n=len(delta)
    rng=np.random.default_rng(seed); b=np.empty(draws)
    for i in range(draws):
        starts=rng.integers(n,size=math.ceil(n/block))
        idx=np.concatenate([(s+np.arange(block))%n for s in starts])[:n]
        b[i]=delta[idx].mean()
    return [float(delta.mean()),float(np.quantile(b,.025)),float(np.quantile(b,.975))]


def read_forecasts(path):
    tmp=defaultdict(lambda:defaultdict(list))
    with (HERE/path).open(newline="") as f:
        for r in csv.DictReader(f):
            key=(r["study"],r["setting"],int(r["horizon"]))
            tmp[key][r["date"]].append((float(r["actual_rms"]),float(r["trailing_rms"]),float(r["ridge_rms"])))
    out={}
    for key,day in tmp.items():
        if any(len(v)!=len(core.ASSETS) for v in day.values()):raise ValueError("Incomplete asset date")
        out[key]={d:np.array(v) for d,v in day.items()}
    return out


def read_wealth():
    out=defaultdict(dict)
    with (HERE/"decision_horizon_daily_wealth.csv").open(newline="") as f:
        for r in csv.DictReader(f):out[(int(r["horizon"]),r["policy"])][r["date"]]=float(r["wealth"])
    return out


def paired_cvar(wleft,wright,seed=42):
    # Paired 20-day losses, resampled in 3-window/60-trading-day blocks.
    a=np.asarray(wleft);b=np.asarray(wright)
    x=-(a[21::20]/a[1:-20:20]-1)
    y=-(b[21::20]/b[1:-20:20]-1)
    if len(x)!=len(y):raise ValueError("Different 20-day interval counts")
    def cvar(z):return np.sort(z)[-max(1,math.ceil(.05*len(z))):].mean()
    rng=np.random.default_rng(seed);boot=[];n=len(x)
    for _ in range(2000):
        start=rng.integers(n,size=math.ceil(n/3))
        idx=np.concatenate([(s+np.arange(3))%n for s in start])[:n]
        boot.append(cvar(y[idx])-cvar(x[idx]))
    return [float(cvar(y)-cvar(x)),float(np.quantile(boot,.025)),float(np.quantile(boot,.975))]


def main():
    global HERE
    arg=argparse.ArgumentParser()
    arg.add_argument("--universe",choices=("industry10","industry17","industry10_plus3","industry17_plus3"),default="industry10")
    args=arg.parse_args()
    core.configure(args.universe)
    HERE=core.HERE
    select=json.loads((HERE/"selection.json").read_text())
    pred=json.loads((HERE/"exploratory_forecast_results.json").read_text())
    decisions=json.loads((HERE/"decision_horizon_results.json").read_text())
    train=read_forecasts("block_forecasts.csv")
    test=read_forecasts("exploratory_forecasts.csv")
    wealth=read_wealth()
    ci={"blocks":{},"windows":{},"horizons":{},"decisions":{}}
    for key,days in train.items():
        delta=[np.mean(np.abs(v[:,0]-v[:,2])-np.abs(v[:,0]-v[:,1])) for _,v in sorted(days.items())]
        ci["blocks"][key[1]]=bootstrap_mean(delta)
    for years in (3,5,10):
        days=test[("window",str(years),5)]
        delta=[np.mean(np.abs(v[:,0]-v[:,2])-np.abs(v[:,0]-v[:,1])) for _,v in sorted(days.items())]
        ci["windows"][str(years)+"_vs_trailing"]=bootstrap_mean(delta)
    for other in (3,10):
        a=test[("window","5",5)];b=test[("window",str(other),5)]
        common=sorted(set(a)&set(b))
        delta=[np.mean(np.abs(b[d][:,0]-b[d][:,2])-np.abs(a[d][:,0]-a[d][:,2])) for d in common]
        ci["windows"][f"{other}_vs_5_ridge"]=bootstrap_mean(delta)
        a=test[("window_fixed_alpha","5",5)];b=test[("window_fixed_alpha",str(other),5)]
        common=sorted(set(a)&set(b))
        delta=[np.mean(np.abs(b[d][:,0]-b[d][:,2])-np.abs(a[d][:,0]-a[d][:,2])) for d in common]
        ci["windows"][f"{other}_vs_5_fixed_alpha"]=bootstrap_mean(delta)
    for h in (1,2,5,10,15,20,30):
        days=test[("horizon",str(h),h)]
        delta=[np.mean(np.abs(v[:,0]-v[:,2])-np.abs(v[:,0]-v[:,1])) for _,v in sorted(days.items())]
        ci["horizons"][str(h)+"_ridge_vs_trailing_mae"]=bootstrap_mean(delta)
        ci["decisions"][str(h)]={}
        for right in ("nominal_trailing","nominal_ridge"):
            a=wealth[(h,"equal")];b=wealth[(h,right)]
            ds=sorted(set(a)&set(b))
            av=np.array([a[d] for d in ds]);bv=np.array([b[d] for d in ds])
            log_delta=np.diff(np.log(bv))-np.diff(np.log(av))
            ci["decisions"][str(h)][right+"_vs_equal_log_growth_per_day"]=bootstrap_mean(log_delta,60)
            ci["decisions"][str(h)][right+"_vs_equal_20day_cvar"]=paired_cvar(av,bv)
        a=wealth[(h,"nominal_trailing")];b=wealth[(h,"nominal_ridge")]
        ds=sorted(set(a)&set(b));av=np.array([a[d] for d in ds]);bv=np.array([b[d] for d in ds])
        ci["decisions"][str(h)]["ridge_vs_trailing_log_growth_per_day"]=bootstrap_mean(np.diff(np.log(bv))-np.diff(np.log(av)),60)
        ci["decisions"][str(h)]["ridge_vs_trailing_20day_cvar"]=paired_cvar(av,bv)
    # Price rounding makes short-horizon trailing RMS exactly zero on some dates.
    for h in (1,2):
        d=test[("horizon",str(h),h)]
        allv=np.concatenate([v for _,v in sorted(d.items())],axis=0)
        ci["horizons"][f"{h}_day_zero_baseline_share"]=float(np.mean(allv[:,1]==0))
        ci["horizons"][f"{h}_day_qlike_floor_sensitivity"]={}
        for floor in (1e-6,1e-4,1e-3):
            vals={}
            for model,col in (("trailing",1),("ridge",2)):
                p=np.maximum(allv[:,col],floor)
                vals[model]=float(np.mean(np.log(p*p)+allv[:,0]**2/(p*p)))
            ci["horizons"][f"{h}_day_qlike_floor_sensitivity"][str(floor)]=vals
    if core.EQUITY_COUNT < len(core.ASSETS):
        ci["asset_groups"]={}
        for h in (1,2,5,10,15,20,30):
            d=test[("horizon",str(h),h)]
            allv=np.stack([v for _,v in sorted(d.items())])
            ci["asset_groups"][str(h)]={}
            for name,part in (("equities",allv[:,:core.EQUITY_COUNT]),
                              ("added_assets",allv[:,core.EQUITY_COUNT:])):
                ci["asset_groups"][str(h)][name]={
                    "trailing_mae":float(np.abs(part[:,:,0]-part[:,:,1]).mean()),
                    "ridge_mae":float(np.abs(part[:,:,0]-part[:,:,2]).mean())}
    (HERE/"paired_intervals_and_diagnostics.json").write_text(json.dumps(ci,indent=2)+"\n")
    md=["# TA follow-up: separate robustness results","",
        f"**Status:** Completed exploratory robustness experiments for {core.UNIVERSE} ({len(core.ASSETS)} assets). The original five-day main results were not overwritten or retuned. Historical blocks reuse previously inspected years; all 2015–2026 comparisons are also exploratory because that period had been inspected previously.","",
        "## Training-window checks","",
        "The current main model already refits monthly. The checks below ask whether its five-year lookback is sensitive to historical period or training-window length.","",
        "| 3+1+1 historical block | Validation-selected Ridge alpha | Scored-year trailing MAE | Scored-year Ridge MAE | Paired Ridge minus trailing MAE, 95% interval |",
        "|---|---:|---:|---:|---:|"]
    for key in ("2000-2004","2005-2009","2010-2014"):
        v=select["block"][key];s=v["scored_year"];c=ci["blocks"][key]
        md.append(f"| {key} | {v['alpha']:g} | {100*s['trailing_mae']:.3f}% | {100*s['ridge_mae']:.3f}% | {100*c[0]:+.3f} [{100*c[1]:+.3f}, {100*c[2]:+.3f}] pp |")
    md.extend(["","Each block selected its penalty in the fourth year and scored the fifth. The varying selected penalties caution against claiming a stable historical tuning parameter. The blocks are a diagnostic, not a selection pool.","",
        "| Monthly training lookback | Pre-2015 selected alpha | 2015–2026 Ridge MAE | Paired MAE versus 5-year Ridge, 95% interval |",
        "|---|---:|---:|---:|"])
    for years in (3,5,10):
        p=pred["windows"][str(years)];c=ci["windows"].get(f"{years}_vs_5_ridge")
        delta="reference" if c is None else f"{100*c[0]:+.3f} [{100*c[1]:+.3f}, {100*c[2]:+.3f}] pp"
        md.append(f"| {years} years | {p['selected_alpha']:g} | {100*p['all']['ridge_mae']:.3f}% | {delta} |")
    fixed_alpha=select["windows"]["5"]["alpha"]
    md.extend(["",f"The first window comparison changes both lookback and its pre-2015-selected penalty; it measures each selected pipeline. The next holds the five-year selected alpha fixed at {fixed_alpha:g}, isolating lookback length on the same dates.","",
        f"| Lookback, alpha fixed at {fixed_alpha:g} | 2015–2026 Ridge MAE | Paired MAE versus five-year Ridge, 95% interval |",
        "|---|---:|---:|"])
    for years in (3,5,10):
        s=pred["windows_fixed_alpha"][str(years)]["all"]
        c=ci["windows"].get(f"{years}_vs_5_fixed_alpha")
        delta="reference" if c is None else f"{100*c[0]:+.3f} [{100*c[1]:+.3f}, {100*c[2]:+.3f}] pp"
        md.append(f"| {years} years | {100*s['ridge_mae']:.3f}% | {delta} |")
    md.extend(["","Shorter is not automatically better.","",
        "## Separate forecast/holding-horizon experiment","",
        "Five days is a weekly *operating assumption*: the forecast covers the five returns actually earned by the five-day holding rule after next-close execution. It was not empirically selected as optimal. The experiment below asks whether conclusions change when forecast target and holding rule change together. Raw MAE cannot rank horizons because their target distributions differ; the skill column compares Ridge with its matching-horizon trailing-risk baseline.","",
        "| Holding horizon | Validation alpha | Trailing MAE | Ridge MAE | MAE reduction | Paired difference, 95% interval |",
        "|---|---:|---:|---:|---:|---:|"])
    for h in (1,2,5,10,15,20,30):
        p=pred["horizons"][str(h)];s=p["all"];c=ci["horizons"][f"{h}_ridge_vs_trailing_mae"]
        skill=100*(1-s["ridge_mae"]/s["trailing_mae"])
        md.append(f"| {h} {'day' if h==1 else 'days'}{' (post-hoc)' if h==30 else ''} | {p['selected_alpha']:g} | {100*s['trailing_mae']:.3f}% | {100*s['ridge_mae']:.3f}% | {skill:.1f}% | {100*c[0]:+.3f} [{100*c[1]:+.3f}, {100*c[2]:+.3f}] pp |")
    if "asset_groups" in ci:
        md.extend(["","The mixed-universe pooled forecast score combines equities with lower-risk added assets. The following five-day scores separate those groups:","",
            "| Asset group | Trailing MAE | Ridge MAE |",
            "|---|---:|---:|"])
        for group in ("equities","added_assets"):
            z=ci["asset_groups"]["5"][group]
            md.append(f"| {group.replace('_',' ')} | {100*z['trailing_mae']:.3f}% | {100*z['ridge_mae']:.3f}% |")
    q=ci["horizons"]["1_day_qlike_floor_sensitivity"]
    md.extend(["",f"For the one-day target, {100*ci['horizons']['1_day_zero_baseline_share']:.2f}% of trailing one-day risk predictions are exactly zero in the rounded source data. Two-day values can also be very small. QLIKE is undefined at zero and highly sensitive to an arbitrary floor (one-day trailing QLIKE {q['1e-06']['trailing']:.1f} at 1e-6 versus {q['0.001']['trailing']:.1f} at 0.001); therefore **short-horizon QLIKE is not used to rank horizons**. MAE remains the primary forecast score.","",
        f"All decision policies use the same calendar interval, {decisions['design']['start']} through {decisions['design']['end']}, 10 bp per unit L1 turnover, a 15% asset cap for nominal CVaR, 95% CVaR in the optimization, and 500 completed joint return scenarios. Trades execute at the next close; the previous holdings earn the intervening return. Risk is evaluated using common 20-trading-day net-wealth intervals.","",
        "| Horizon | Policy | Terminal wealth | Max drawdown | 20-day CVaR loss | Annual L1 turnover |",
        "|---|---|---:|---:|---:|---:|"])
    for h in (1,2,5,10,15,20,30):
        for policy in ("equal","nominal_trailing","nominal_ridge"):
            z=decisions["horizons"][str(h)][policy]
            md.append(f"| {h} | {policy.replace('_',' ')} | {z['terminal_wealth']:.3f} | {100*z['max_drawdown']:.1f}% | {100*z['cvar_95_20day_net_loss']:.2f}% | {z['annual_l1_turnover']:.2f} |")
    c20=ci["decisions"]["20"]["nominal_ridge_vs_equal_log_growth_per_day"]
    c30=ci["decisions"]["30"]["nominal_ridge_vs_equal_log_growth_per_day"]
    md.extend(["",f"The paired annualized log-growth difference for Ridge versus equal weights is {25200*c20[0]:+.2f} percentage points at 20 days (95% interval [{25200*c20[1]:+.2f}, {25200*c20[2]:+.2f}]) and {25200*c30[0]:+.2f} at 30 days (interval [{25200*c30[1]:+.2f}, {25200*c30[2]:+.2f}]). Interpret each interval on its own; 30 days was added post hoc.","",
        "Paired 60-trading-day block intervals for daily log-growth differences and paired 20-day CVaR differences are in `paired_intervals_and_diagnostics.json`. These intervals quantify sampling variation only; they do not repair repeated inspection or assumptions in the synthetic backtest. The 30-day check was added after the first four horizon results had been viewed and is post-hoc exploratory. A higher-wealth longer-horizon policy must not be presented as a newly validated best horizon. Its lower trading frequency is part of the policy change, not a forecast-only effect.","",
        "## Interpretation and limits","",
        f"The block test finds Ridge gains against the trailing-risk baseline in three earlier periods. The common-date check does not support the TA concern as a claim that *shorter is necessarily better*: the lowest exploratory pooled Ridge MAE among the selected-window pipelines occurs at {min((3,5,10),key=lambda k:pred['windows'][str(k)]['all']['ridge_mae'])} years, but paired intervals determine how much weight to place on that difference. This is consistent with a variance-versus-adaptation trade-off.","",
        "Five days remains defensible as a weekly decision cadence that matches the forecasted exposure. The horizon experiment shows that conclusions depend on the mandate: daily rebalancing is costly under the assumed 10 bp cost, while twenty-day rebalancing can alter both turnover and risk response. Neither the raw improvement at longer horizons nor this already-inspected test period establishes an optimal horizon. Different horizon-specific scenarios and settings mean these numbers are a separate experiment and must not be spliced into the original main table.","",
        "The French industry portfolios are research constructs; execution prices and costs are assumed. The one-day series has rounding-induced zeros. In mixed universes, the 1Y and 10Y Treasury returns are duration approximations, while gold uses a price series; pooled MAE includes assets with very different risk levels and should not be compared directly with equity-only MAE. No claim of live profitability is made.","",
        "## Reproduction","",
        f"From the project root, run the four scripts in the parent folder with `--universe {core.UNIVERSE}`: `run_robustness.py select`, `run_robustness.py evaluate`, `decision_horizons.py`, and `summarize.py`, using the project `.venv/bin/python`. The selection stage reads only the pre-2015 restricted files; the evaluation stage reads the frozen selection and full dataset. Audit JSON files record every monthly fit's latest feature and label-exit date.","",
        "Sources: [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); [Corsi (2009)](https://doi.org/10.1093/jjfinec/nbp001) for multi-horizon volatility modeling."])
    (HERE/"RESULTS.md").write_text("\n".join(md)+"\n")


if __name__=="__main__":main()
