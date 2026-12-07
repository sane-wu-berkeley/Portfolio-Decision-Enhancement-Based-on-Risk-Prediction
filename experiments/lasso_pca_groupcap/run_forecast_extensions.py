"""Leakage-aware LASSO and PCA-Ridge extensions to the frozen risk forecast."""
from __future__ import annotations

import csv
import json
import math
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import Lasso, Ridge
from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
FINAL = PROJECT / "experiments/risk_forecast_final"
PILOT = PROJECT / "experiments/risk_forecast_pilot"
sys.path.insert(0, str(FINAL))
import run_holdout_forecasts as source

INDUSTRIES = source.INDUSTRIES
ALPHAS = (0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03)
NAMES = ("industry_log_rms_5", "industry_log_rms_20", "industry_log_rms_60",
         "market_log_rms_5", "market_log_rms_20", "market_log_rms_60",
         "industry_mean_5", "industry_mean_20", "industry_downside_moment_20",
         "log_vix", "log_vix_change", *[f"industry_{x}" for x in INDUSTRIES])


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    return {"n": int(len(y)), "mae": float(np.mean(abs(y-p))),
            "rmse": float(np.sqrt(np.mean((y-p)**2))),
            "qlike": float(np.mean(np.log(p*p)+y*y/(p*p)))}


def interval(y: np.ndarray, left: np.ndarray, right: np.ndarray) -> list[float]:
    delta=(abs(y-left)-abs(y-right)).reshape(-1,10).mean(axis=1)
    n=len(delta); rng=np.random.default_rng(42); boot=[]
    for _ in range(2000):
        starts=rng.integers(n,size=math.ceil(n/20))
        ix=np.concatenate([(np.arange(20)+s)%n for s in starts])[:n]
        boot.append(float(np.mean(delta[ix])))
    return [float(delta.mean()), *[float(v) for v in np.quantile(boot,[.025,.975])]]


def initial_lasso_selection(x: np.ndarray, y: np.ndarray, dates: np.ndarray,
                            exits: np.ndarray) -> dict:
    base=(dates<="2009-12-31") & (exits<="2009-12-31")
    unique=np.unique(dates[base])
    cv=[]
    folds=list(TimeSeriesSplit(n_splits=4).split(unique))
    for alpha in ALPHAS:
        errors=[]; sizes=[]
        for train_ix,val_ix in folds:
            first=unique[val_ix[0]]
            tr=base & (dates>=unique[train_ix[0]]) & (dates<=unique[train_ix[-1]]) & (exits<first)
            va=base & (dates>=unique[val_ix[0]]) & (dates<=unique[val_ix[-1]])
            scaler=StandardScaler().fit(x[tr])
            fit=Lasso(alpha=alpha,max_iter=5000,tol=1e-4,random_state=42).fit(
                scaler.transform(x[tr]),np.log(np.maximum(y[tr],1e-6)))
            pred=np.exp(fit.predict(scaler.transform(x[va])))
            errors.append(float(np.mean(abs(y[va]-pred))))
            sizes.append([int(tr.sum()),int(va.sum()),str(first)])
        cv.append({"alpha":alpha,"fold_mae":errors,"mean_mae":float(np.mean(errors)),
                   "fold_sizes_and_first_validation_date":sizes})
    chosen=min(cv,key=lambda z:(z["mean_mae"],z["alpha"]))["alpha"]
    scaler=StandardScaler().fit(x[base])
    fit=Lasso(alpha=chosen,max_iter=5000,tol=1e-4,random_state=42).fit(
        scaler.transform(x[base]),np.log(np.maximum(y[base],1e-6)))
    coef={name:float(v) for name,v in zip(NAMES,fit.coef_)}
    return {"alpha":chosen,"cv":cv,"initial_training_rows":int(base.sum()),
            "initial_nonzero":{k:v for k,v in coef.items() if abs(v)>1e-9},
            "initial_zero":[k for k,v in coef.items() if abs(v)<=1e-9]}


def main() -> None:
    rows,meta=source.build_panel()
    dates=np.array([r["decision_date"] for r in rows])
    exits=np.array([r["exit_date"] for r in rows])
    y=np.array([r["actual_volatility"] for r in rows])
    f=np.array([r["features"] for r in rows])
    ind=np.array([r["industry_index"] for r in rows])
    onehot=np.eye(10)[ind]
    x=np.column_stack((f,onehot))
    unique=np.unique(dates)
    if len(rows)!=10*len(unique) or any(rows[j]["industry_index"]!=j%10 for j in range(len(rows))):
        raise ValueError("Panel must have ordered complete industry dates")
    # One vector per date, using only trailing-20-day volatilities observable at t.
    cross20=f.reshape(-1,10,f.shape[1])[:,:,1]
    pos=np.repeat(np.arange(len(unique)),10)
    selection=initial_lasso_selection(x,y,dates,exits)
    alpha=selection["alpha"]
    months=sorted(set(d[:7] for d in dates if d>="2010-01-01"))
    pred={name:np.full(len(rows),np.nan) for name in ("lasso","pca2","pca3")}
    loadings=[]; selected_count=np.zeros(len(NAMES),dtype=int)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=ConvergenceWarning)
        for number,month in enumerate(months):
            first=month+"-01"
            lookback=f"{int(month[:4])-5:04d}{month[4:]}-01"
            train=(dates>=lookback)&(exits<first)
            predict=np.char.startswith(dates.astype(str),month)
            if not predict.any():continue
            scaler=StandardScaler().fit(x[train])
            fit=Lasso(alpha=alpha,max_iter=5000,tol=1e-4,random_state=42).fit(
                scaler.transform(x[train]),np.log(np.maximum(y[train],1e-6)))
            pred["lasso"][predict]=np.exp(fit.predict(scaler.transform(x[predict])))
            selected_count+=np.abs(fit.coef_)>1e-9

            train_date_pos=np.unique(pos[train])
            predict_date_pos=np.unique(pos[predict])
            pca_scaler=StandardScaler().fit(cross20[train_date_pos])
            pca=PCA(n_components=3,svd_solver="full").fit(pca_scaler.transform(cross20[train_date_pos]))
            pcs=np.zeros((len(unique),3))
            pcs[np.union1d(train_date_pos,predict_date_pos)]=pca.transform(
                pca_scaler.transform(cross20[np.union1d(train_date_pos,predict_date_pos)]))
            loadings.append({"month":month,"explained_variance_ratio":pca.explained_variance_ratio_.tolist(),
                             "cumulative_first_2":float(sum(pca.explained_variance_ratio_[:2])),
                             "cumulative_first_3":float(sum(pca.explained_variance_ratio_[:3]))})
            # Preserve industry-specific inputs. Replace the three market RMS features with PCs.
            own=np.column_stack((f[:,0:3],f[:,6:11],onehot))
            for k in (2,3):
                xx=np.column_stack((own,pcs[pos,:k]))
                ridge_scaler=StandardScaler().fit(xx[train])
                model=Ridge(alpha=100.0).fit(ridge_scaler.transform(xx[train]),
                                              np.log(np.maximum(y[train],1e-6)))
                pred[f"pca{k}"][predict]=np.exp(model.predict(ridge_scaler.transform(xx[predict])))
            if number%24==0 or number+1==len(months):
                print(f"Fitted {number+1}/{len(months)} monthly extensions: {month}",flush=True)
    selection["monthly_selection_frequency"]={name:float(count/len(months))
                                                for name,count in zip(NAMES,selected_count)}
    result={"status":"exploratory extension; original forecasts unchanged",
            "source_audit":meta,"lasso_selection":selection,
            "pca_explained_variance_by_month":loadings,
            "pca_mean_explained_variance_ratio":np.mean(
                np.array([z["explained_variance_ratio"] for z in loadings]),axis=0).tolist(),
            "periods":{}}
    for part in ("validation","test","holdout"):
        ref=(FINAL if part=="holdout" else PILOT)/f"{part}_forecasts.csv"
        with ref.open(newline="") as handle:original=list(csv.DictReader(handle))
        key={(r["decision_date"],r["industry"]):j for j,r in enumerate(rows)}
        ix=np.array([key[r["decision_date"],r["industry"]] for r in original])
        yy=y[ix]
        ridge=np.array([float(r["ridge"]) for r in original])
        if not all(np.isfinite(pred[n][ix]).all() for n in pred):raise ValueError("Missing forecasts")
        scores={"ridge_original":metrics(yy,ridge)}
        for name in pred:scores[name]=metrics(yy,pred[name][ix])
        result["periods"][part]={"scores":scores,
            "paired_mae_gain_vs_original_ridge":{name:interval(yy,ridge,pred[name][ix]) for name in pred}}
        with (HERE/f"{part}_extension_forecasts.csv").open("w",newline="") as handle:
            fields=["decision_date","industry","actual_volatility","ridge_original","lasso","pca2","pca3"]
            writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader()
            for j,r in enumerate(original):
                writer.writerow({"decision_date":r["decision_date"],"industry":r["industry"],
                    "actual_volatility":float(yy[j]),"ridge_original":float(ridge[j]),
                    **{name:float(pred[name][ix[j]]) for name in pred}})
    choice=min((2,3),key=lambda k:(result["periods"]["validation"]["scores"][f"pca{k}"]["mae"],k))
    result["pca_selected_components_validation"]=choice
    (HERE/"forecast_extension_results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"lasso_alpha":alpha,"pca_components":choice,
                      "scores":{p:v["scores"] for p,v in result["periods"].items()}},indent=2))


if __name__=="__main__":main()
