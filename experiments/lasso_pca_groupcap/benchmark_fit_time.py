"""Same-window fit-time comparison; descriptive hardware-specific benchmark."""
from __future__ import annotations
import json,sys,time
from pathlib import Path
import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

HERE=Path(__file__).resolve().parent
FINAL=HERE.parents[1]/"experiments/risk_forecast_final"
sys.path.insert(0,str(FINAL))
import run_holdout_forecasts as source

def main():
    rows,_=source.build_panel()
    dates=np.array([r["decision_date"] for r in rows])
    exits=np.array([r["exit_date"] for r in rows])
    y=np.log(np.maximum(np.array([r["actual_volatility"] for r in rows]),1e-6))
    f=np.array([r["features"] for r in rows]);onehot=np.eye(10)[[r["industry_index"] for r in rows]]
    train=(dates>="2021-01-01")&(exits<"2026-01-01")
    selected_dates=np.unique(dates[train])
    unique=np.unique(dates); datepos={d:i for i,d in enumerate(unique)}
    cross20=f.reshape(-1,10,f.shape[1])[:,:,1]
    pos=np.array([datepos[d] for d in selected_dates])
    original=np.column_stack((f,onehot))[train]
    own=np.column_stack((f[:,0:3],f[:,6:11],onehot))[train]
    measurements={"original_ridge":[],"pca3_ridge":[]}
    for _ in range(10):
        t=time.perf_counter()
        xsc=StandardScaler().fit_transform(original)
        Ridge(alpha=100).fit(xsc,y[train])
        measurements["original_ridge"].append(time.perf_counter()-t)
        t=time.perf_counter()
        psc=StandardScaler().fit_transform(cross20[pos])
        pcs=PCA(n_components=3,svd_solver="full").fit_transform(psc)
        # Training rows are ten industries per date in the same date order.
        pc_by_date={d:pcs[i] for i,d in enumerate(selected_dates)}
        row_pc=np.array([pc_by_date[d] for d in dates[train]])
        xx=np.column_stack((own,row_pc))
        Ridge(alpha=100).fit(StandardScaler().fit_transform(xx),y[train])
        measurements["pca3_ridge"].append(time.perf_counter()-t)
    result={"window":"2021-01 to 2025-12 completed labels",
            "training_rows":int(train.sum()),"repetitions":10,
            "note":"Fit plus preprocessing on one computer; timings are hardware-specific, and monthly production code adds data handling.",
            "median_seconds":{k:float(np.median(v)) for k,v in measurements.items()},
            "all_seconds":measurements}
    (HERE/"fit_time_results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result["median_seconds"],indent=2))

if __name__=="__main__":main()
