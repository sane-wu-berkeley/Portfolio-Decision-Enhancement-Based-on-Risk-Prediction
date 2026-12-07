"""Independent TA robustness checks. Run `select`, then `evaluate`.

`select` reads physically restricted pre-2015 snapshots. `evaluate` reads its
frozen choices and the full frozen data. Main experiments are never modified.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from datetime import date
from pathlib import Path

import cvxpy as cp
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

BASE = Path(__file__).resolve().parent
HERE = BASE
ROOT = BASE.parents[1]
RESTRICTED = ROOT / "experiments/clean_re_run/data"
FULL = ROOT / "experiments/risk_forecast_final/data"
ASSETS = ("NoDur", "Durbl", "Manuf", "Enrgy", "HiTec", "Telcm", "Shops", "Hlth", "Utils", "Other")
EQUITY_COUNT = 10
FULL_RETURNS = "industry_returns_through_2026_09.csv"
UNIVERSE = "industry10"
ALPHAS = (1., 10., 100., 1000.)
HORIZONS = (1, 2, 5, 10, 15, 20, 30)
WINDOWS = (3, 5, 10)
SCENARIOS = 500
COST = .001
CAP = .15
EPS = 1e-8


def configure(universe: str) -> None:
    global HERE, RESTRICTED, FULL, ASSETS, EQUITY_COUNT, FULL_RETURNS, UNIVERSE
    UNIVERSE = universe
    if universe == "industry10":
        HERE = BASE
        RESTRICTED = ROOT / "experiments/clean_re_run/data"
        FULL = ROOT / "experiments/risk_forecast_final/data"
        ASSETS = ("NoDur","Durbl","Manuf","Enrgy","HiTec","Telcm","Shops","Hlth","Utils","Other")
        EQUITY_COUNT = 10
        FULL_RETURNS = "industry_returns_through_2026_09.csv"
    elif universe == "industry17":
        HERE = BASE / universe
        RESTRICTED = FULL = ROOT / "experiments/industry17_cap15/data"
        ASSETS = ("Food","Mines","Oil","Clths","Durbl","Chems","Cnsum","Cnstr","Steel","FabPr","Machn","Cars","Trans","Utils","Rtail","Finan","Other")
        EQUITY_COUNT = 17
        FULL_RETURNS = "industry17_returns_through_2026_09.csv"
    elif universe in ("industry10_plus3","industry17_plus3"):
        HERE = BASE / universe
        original = "cross_asset_10plus3" if universe == "industry10_plus3" else "cross_asset_17plus3"
        RESTRICTED = FULL = ROOT / "experiments" / original / "data"
        industries = ("NoDur","Durbl","Manuf","Enrgy","HiTec","Telcm","Shops","Hlth","Utils","Other") if universe == "industry10_plus3" else ("Food","Mines","Oil","Clths","Durbl","Chems","Cnsum","Cnstr","Steel","FabPr","Machn","Cars","Trans","Utils","Rtail","Finan","Other")
        ASSETS = (*industries,"Cash1Y","Bond10Y","Gold")
        EQUITY_COUNT = len(industries)
        FULL_RETURNS = "mixed_returns_through_2026_09.csv"
    else:
        raise ValueError(f"Unknown universe: {universe}")
    HERE.mkdir(parents=True,exist_ok=True)


def read_input(pre2015: bool):
    rp = (RESTRICTED / "train_validation_returns.csv") if pre2015 else (FULL / FULL_RETURNS)
    vp = (RESTRICTED / "train_validation_vix.csv") if pre2015 else (FULL / "VIXCLS_through_2026_09.csv")
    with rp.open(newline="") as f:
        rows = list(csv.DictReader(f))
    dates = np.array([x["date"] for x in rows])
    if not np.all(dates[1:] > dates[:-1]):
        raise ValueError("Dates not strictly increasing")
    if pre2015 and dates[-1] > "2014-12-31":
        raise ValueError("Selection source contains future data")
    returns = np.array([[float(x[a]) for a in ASSETS] for x in rows])
    rf = np.array([float(x["RF"]) for x in rows])
    with vp.open(newline="") as f:
        vx = {x["observation_date"]: x["VIXCLS"] for x in csv.DictReader(f)}
    vix = np.array([float(vx[d]) for d in dates])
    return dates, returns, rf, vix


def panel(dates, returns, rf, vix, h):
    # Preserve the main predictors' 5/20/60-day causal features, so changes
    # across horizons reflect target/holding period rather than a new feature set.
    origins = np.arange(60, len(dates)-h-1)
    n = len(origins)
    assets=len(ASSETS)
    feat = np.empty((n, assets, 11+assets))
    y = np.empty((n, assets))
    baseline = np.empty((n, assets))
    realized = np.empty((n, assets))
    market = returns[:,:EQUITY_COUNT].mean(axis=1)
    onehot = np.eye(assets)
    for row, t in enumerate(origins):
        pm = market[t-59:t+1]
        m_rms = [np.sqrt(np.mean(pm[-k:]**2)) for k in (5,20,60)]
        vix_change = np.log(vix[t]/vix[t-5])
        for i in range(assets):
            past = returns[t-59:t+1, i]
            own_rms = [np.sqrt(np.mean(past[-k:]**2)) for k in (5,20,60)]
            x = [*np.log(np.maximum(own_rms,1e-6)),
                 *np.log(np.maximum(m_rms,1e-6)),
                 past[-5:].mean(),past[-20:].mean(),
                 np.minimum(past[-20:],0).__pow__(2).mean(),
                 np.log(vix[t]),vix_change]
            feat[row,i] = [*x,*onehot[i]]
            earned = returns[t+2:t+h+2,i]
            y[row,i] = np.sqrt(np.mean(earned**2))
            baseline[row,i] = np.sqrt(np.mean(past[-h:]**2))
            realized[row,i] = np.prod(1+earned)-1
    return {"dates":dates[origins],"origins":origins,"exit":dates[origins+h+1],
            "x":feat,"y":y,"baseline":baseline,"realized":realized,
            "daily_dates":dates,"daily_returns":returns,"rf":rf}


def years_before(day, years):
    d=date.fromisoformat(str(day))
    try: return d.replace(year=d.year-years).isoformat()
    except ValueError: return d.replace(year=d.year-years,day=28).isoformat()


def monthly_forecasts(p, first, last, lookback, alpha, block_start=None):
    output=[]; audits=[]
    d=p["dates"]
    months=sorted(set(str(x)[:7] for x in d if first<=x<=last))
    for month in months:
        ev=(d>=first)&(d<=last)&np.char.startswith(d.astype(str),month)
        refit=str(d[ev][0])
        start=years_before(refit,lookback)
        if block_start: start=max(start,block_start)
        tr=(d>=start)&(d<refit)&(p["exit"]<=refit)
        if tr.sum()<200:
            raise ValueError(f"Only {tr.sum()} completed training dates at {refit}")
        assets=len(ASSETS);width=11+assets
        xx=p["x"][tr].reshape(-1,width); yy=np.log(np.maximum(p["y"][tr].reshape(-1),1e-6))
        scale=StandardScaler().fit(xx)
        model=Ridge(alpha=alpha).fit(scale.transform(xx),yy)
        pred=np.exp(model.predict(scale.transform(p["x"][ev].reshape(-1,width)))).reshape(-1,assets)
        indices=np.where(ev)[0]
        for k,j in enumerate(indices):
            output.append({"date":str(d[j]),"exit":str(p["exit"][j]),"j":int(j),
                "y":p["y"][j],"base":p["baseline"][j],"ridge":pred[k],
                "actual_return":p["realized"][j],
                "mu":p["realized"][tr].mean(axis=0)})
        audits.append({"refit":refit,"window_start":start,
            "latest_train_feature":str(d[tr][-1]),"latest_train_exit":str(max(p["exit"][tr])),
            "train_dates":int(tr.sum()),"alpha":alpha})
    return output,audits


def loss(y,pred,kind):
    pred=np.maximum(pred,1e-6)
    if kind=="mae":return np.abs(y-pred)
    return np.log(pred**2)+y**2/pred**2


def score(rows):
    if not rows:return None
    y=np.stack([r["y"] for r in rows]); b=np.stack([r["base"] for r in rows]); m=np.stack([r["ridge"] for r in rows])
    return {"dates":len(rows),"industry_rows":y.size,
        **{f"{name}_{metric}":float(loss(y,pred,metric).mean()) for name,pred in (("trailing",b),("ridge",m)) for metric in ("mae","qlike")}}


def choose_alpha(p,first,last,lookback,block_start=None):
    fits=[]
    for alpha in ALPHAS:
        rows,_=monthly_forecasts(p,first,last,lookback,alpha,block_start)
        s=score(rows)
        fits.append({"alpha":alpha,**s})
    selected=min(fits,key=lambda v:(v["ridge_mae"],v["alpha"]))["alpha"]
    return selected,fits


def save_rows(name,rows,kind):
    with (HERE/name).open("w",newline="") as f:
        cols=["study","setting","horizon","date","exit","industry","actual_rms","trailing_rms","ridge_rms","actual_return","mu_return"]
        wr=csv.DictWriter(f,fieldnames=cols);wr.writeheader()
        for study,setting,h,rr in rows:
            for i,a in enumerate(ASSETS):
                wr.writerow({"study":study,"setting":setting,"horizon":h,"date":rr["date"],"exit":rr["exit"],
                    "industry":a,"actual_rms":rr["y"][i],"trailing_rms":rr["base"][i],
                    "ridge_rms":rr["ridge"][i],"actual_return":rr["actual_return"][i],"mu_return":rr["mu"][i]})


def select():
    dates,returns,rf,vix=read_input(True)
    p5=panel(dates,returns,rf,vix,5)
    result={"source_max":str(dates[-1]),"block":{},"windows":{},"horizons":{}}
    rows_out=[];audit=[]
    blocks=[("2000-2004","2000-01-01","2003-01-01","2003-12-31","2004-01-01","2004-12-31"),
            ("2005-2009","2005-01-01","2008-01-01","2008-12-31","2009-01-01","2009-12-31"),
            ("2010-2014","2010-01-01","2013-01-01","2013-12-31","2014-01-01","2014-12-31")]
    for name,start,v0,v1,t0,t1 in blocks:
        alpha,grid=choose_alpha(p5,v0,v1,3,start)
        rows,a=monthly_forecasts(p5,t0,t1,3,alpha,start)
        result["block"][name]={"alpha":alpha,"validation_grid":grid,"scored_year":score(rows)}
        rows_out.extend(("block",name,5,r) for r in rows);audit.extend({"study":"block","setting":name,**x} for x in a)
        print("block",name,"alpha",alpha,score(rows),flush=True)
    for years in WINDOWS:
        alpha,grid=choose_alpha(p5,"2010-01-01","2014-12-31",years)
        result["windows"][str(years)]={"alpha":alpha,"validation_grid":grid}
        print("window",years,"alpha",alpha,flush=True)
    for h in HORIZONS:
        p=panel(dates,returns,rf,vix,h)
        alpha,grid=choose_alpha(p,"2010-01-01","2014-12-31",5)
        result["horizons"][str(h)]={"alpha":alpha,"validation_grid":grid}
        print("horizon",h,"alpha",alpha,flush=True)
    (HERE/"selection.json").write_text(json.dumps(result,indent=2)+"\n")
    save_rows("block_forecasts.csv",rows_out,"block")
    (HERE/"selection_audit.json").write_text(json.dumps(audit,indent=2)+"\n")


def moving_ci(rows,seed=42):
    if len(rows)<30:return None
    delta=np.array([loss(r["y"],r["ridge"],"mae").mean()-loss(r["y"],r["base"],"mae").mean() for r in rows])
    rng=np.random.default_rng(seed); n=len(delta);out=[];block=20
    for _ in range(2000):
        starts=rng.integers(n,size=math.ceil(n/block))
        ix=np.concatenate([(np.arange(block)+s)%n for s in starts])[:n]
        out.append(delta[ix].mean())
    return [float(delta.mean()),*[float(x) for x in np.quantile(out,[.025,.975])]]


def evaluate():
    sel=json.loads((HERE/"selection.json").read_text())
    dates,returns,rf,vix=read_input(False)
    allrows=[];audit=[];result={"source_max":str(dates[-1]),"windows":{},"windows_fixed_alpha":{},"horizons":{}}
    p5=panel(dates,returns,rf,vix,5)
    for years in WINDOWS:
        alpha=sel["windows"][str(years)]["alpha"]
        rows,a=monthly_forecasts(p5,"2015-01-01","2026-09-30",years,alpha)
        rows=[r for r in rows if r["exit"]<="2026-09-30"]
        result["windows"][str(years)]={"selected_alpha":alpha,"all":score(rows),"paired_mae_ci":moving_ci(rows),
            "by_year":{str(y):score([r for r in rows if r["date"].startswith(str(y))]) for y in range(2015,2027)}}
        allrows.extend(("window",str(years),5,r) for r in rows)
        audit.extend({"study":"window","setting":years,**x} for x in a)
        print("evaluated window",years,score(rows),flush=True)
    # Hold the five-year validation-selected penalty constant to isolate the
    # training-window effect from penalty choice.
    common_alpha=sel["windows"]["5"]["alpha"]
    for years in WINDOWS:
        rows,a=monthly_forecasts(p5,"2015-01-01","2026-09-30",years,common_alpha)
        rows=[r for r in rows if r["exit"]<="2026-09-30"]
        result["windows_fixed_alpha"][str(years)]={"alpha":common_alpha,"all":score(rows),"paired_mae_ci":moving_ci(rows)}
        allrows.extend(("window_fixed_alpha",str(years),5,r) for r in rows)
        audit.extend({"study":"window_fixed_alpha","setting":years,**x} for x in a)
    for h in HORIZONS:
        p=panel(dates,returns,rf,vix,h)
        alpha=sel["horizons"][str(h)]["alpha"]
        rows,a=monthly_forecasts(p,"2015-01-01","2026-09-30",5,alpha)
        rows=[r for r in rows if r["exit"]<="2026-09-30"]
        result["horizons"][str(h)]={"selected_alpha":alpha,"all":score(rows),"paired_mae_ci":moving_ci(rows),
            "by_year":{str(y):score([r for r in rows if r["date"].startswith(str(y))]) for y in range(2015,2027)}}
        allrows.extend(("horizon",str(h),h,r) for r in rows)
        audit.extend({"study":"horizon","setting":h,**x} for x in a)
        print("evaluated horizon",h,score(rows),flush=True)
    save_rows("exploratory_forecasts.csv",allrows,"exploratory")
    (HERE/"exploratory_forecast_results.json").write_text(json.dumps(result,indent=2)+"\n")
    (HERE/"evaluation_audit.json").write_text(json.dumps(audit,indent=2)+"\n")


def main():
    arg=argparse.ArgumentParser();arg.add_argument("phase",choices=("select","evaluate"))
    arg.add_argument("--universe",choices=("industry10","industry17","industry10_plus3","industry17_plus3"),default="industry10")
    args=arg.parse_args();configure(args.universe);phase=args.phase
    if phase=="select":select()
    else:evaluate()


if __name__=="__main__":main()
