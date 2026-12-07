"""Fixed small backpropagation MLP on the seven horizons and four universes.

The 16-unit, L2=10, 120-epoch Adam configuration comes from the earlier
five-day project. No architecture or penalty is selected from 2015-2026.
Validation reads only pre-2015 restricted snapshots; evaluation reads full
frozen panels after the configuration has been fixed. Outputs are separate.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import warnings
from pathlib import Path

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

import run_robustness as core

CONFIG={"hidden_layer_sizes":[16],"activation":"relu","solver":"adam",
        "alpha":10.0,"max_iter":120,"early_stopping":True,
        "validation_fraction":.1,"n_iter_no_change":8,"random_state":42,
        "target":"log_h_day_daily_RMS"}


def fit_months(p,first,last,lookback=5,block_start=None):
    d=p["dates"];n=len(core.ASSETS);width=11+n
    months=sorted(set(str(x)[:7] for x in d if first<=x<=last))
    out=[];audit=[]
    for month in months:
        ev=(d>=first)&(d<=last)&np.char.startswith(d.astype(str),month)
        refit=str(d[ev][0]);start=core.years_before(refit,lookback)
        if block_start:start=max(start,block_start)
        tr=(d>=start)&(d<refit)&(p["exit"]<=refit)
        if tr.sum()<200:raise ValueError(f"Insufficient completed data: {refit}")
        x=p["x"][tr].reshape(-1,width)
        y=np.log(np.maximum(p["y"][tr].reshape(-1),1e-6))
        scale=StandardScaler().fit(x)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=ConvergenceWarning)
            model=MLPRegressor(hidden_layer_sizes=(16,),activation="relu",solver="adam",
                alpha=10,max_iter=120,early_stopping=True,validation_fraction=.1,
                n_iter_no_change=8,random_state=42)
            model.fit(scale.transform(x),y)
        pred=np.exp(model.predict(scale.transform(p["x"][ev].reshape(-1,width)))).reshape(-1,n)
        for k,j in enumerate(np.where(ev)[0]):
            if p["exit"][j]>last and last=="2026-09-30":continue
            out.append((str(d[j]),str(p["exit"][j]),p["y"][j],p["baseline"][j],pred[k]))
        audit.append({"refit":refit,"window_start":start,"latest_train_feature":str(d[tr][-1]),
            "latest_train_exit":str(max(p["exit"][tr])),"training_dates":int(tr.sum()),
            "training_asset_rows":int(n*tr.sum()),"epochs":int(model.n_iter_)})
    return out,audit


def score(rows):
    y=np.stack([r[2] for r in rows]);b=np.stack([r[3] for r in rows]);m=np.stack([r[4] for r in rows])
    return {"dates":len(rows),"asset_rows":int(y.size),
        "trailing_mae":float(np.abs(y-b).mean()),"mlp_mae":float(np.abs(y-m).mean()),
        "mlp_rmse":float(np.sqrt(np.mean((y-m)**2)))}


def write_forecasts(path,records):
    with path.open("w",newline="") as f:
        wr=csv.DictWriter(f,fieldnames=("study","setting","horizon","date","exit","asset","actual_rms","trailing_rms","mlp_rms"))
        wr.writeheader()
        for study,setting,h,rows in records:
            for d,exit,y,b,m in rows:
                for i,a in enumerate(core.ASSETS):
                    wr.writerow({"study":study,"setting":setting,"horizon":h,"date":d,"exit":exit,
                        "asset":a,"actual_rms":float(y[i]),"trailing_rms":float(b[i]),"mlp_rms":float(m[i])})


def run(phase):
    d,r,rf,v=core.read_input(phase=="validation")
    output=core.HERE/"mlp_backprop";output.mkdir(exist_ok=True)
    result={"universe":core.UNIVERSE,"phase":phase,"source_max":str(d[-1]),"architecture":CONFIG,
            "horizons":{},"windows":{},"blocks":{}}
    audits=[];records=[]
    first,last=("2010-01-01","2014-12-31") if phase=="validation" else ("2015-01-01","2026-09-30")
    h5_rows=None
    for h in core.HORIZONS:
        p=core.panel(d,r,rf,v,h)
        rows,audit=fit_months(p,first,last)
        result["horizons"][str(h)]=score(rows)
        audits.extend({"study":"horizon","setting":h,**x} for x in audit)
        records.append(("horizon",str(h),h,rows))
        if h==5:h5_rows=rows
        print(core.UNIVERSE,phase,"horizon",h,"MAE",result["horizons"][str(h)]["mlp_mae"],flush=True)
    # The five-day window check belongs to the same matched robustness study.
    p=core.panel(d,r,rf,v,5)
    for years in (3,5,10):
        if years==5:
            rows=h5_rows;audit=[]
        else:
            rows,audit=fit_months(p,first,last,years)
        result["windows"][str(years)]=score(rows)
        audits.extend({"study":"window","setting":years,**x} for x in audit)
        records.append(("window",str(years),5,rows))
        print(core.UNIVERSE,phase,"window",years,"MAE",result["windows"][str(years)]["mlp_mae"],flush=True)
    if phase=="validation":
        blocks=[("2000-2004","2000-01-01","2004-01-01","2004-12-31"),
                ("2005-2009","2005-01-01","2009-01-01","2009-12-31"),
                ("2010-2014","2010-01-01","2014-01-01","2014-12-31")]
        p=core.panel(d,r,rf,v,5)
        for name,start,bfirst,blast in blocks:
            rows,audit=fit_months(p,bfirst,blast,3,start)
            result["blocks"][name]=score(rows)
            audits.extend({"study":"block","setting":name,**x} for x in audit)
            records.append(("block",name,5,rows))
            print(core.UNIVERSE,"block",name,"MAE",result["blocks"][name]["mlp_mae"],flush=True)
    (output/f"{phase}_metrics.json").write_text(json.dumps(result,indent=2)+"\n")
    (output/f"{phase}_audit.json").write_text(json.dumps(audits,indent=2)+"\n")
    write_forecasts(output/f"{phase}_forecasts.csv",records)


def main():
    arg=argparse.ArgumentParser()
    arg.add_argument("phase",choices=("validation","evaluation"))
    arg.add_argument("--universe",choices=("industry10","industry17","industry10_plus3","industry17_plus3"),required=True)
    args=arg.parse_args();core.configure(args.universe);run(args.phase)


if __name__=="__main__":main()
