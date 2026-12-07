"""Check matched dates, targets, and all saved portfolio constraints."""
from __future__ import annotations
import csv,json,math
from pathlib import Path

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
FINAL=PROJECT/"experiments/risk_forecast_final"
PILOT=PROJECT/"experiments/risk_forecast_pilot"
ASSETS=("NoDur","Durbl","Manuf","Enrgy","HiTec","Telcm","Shops","Hlth","Utils","Other")

def read(path):
    with path.open(newline="") as f:return list(csv.DictReader(f))

def main():
    checks={}
    for period in ("validation","test","holdout"):
        original=read((FINAL if period=="holdout" else PILOT)/f"{period}_forecasts.csv")
        ext=read(HERE/f"{period}_extension_forecasts.csv")
        a={(r["decision_date"],r["industry"]):r for r in original}
        b={(r["decision_date"],r["industry"]):r for r in ext}
        if len(a)!=len(original) or len(b)!=len(ext) or set(a)!=set(b):
            raise ValueError(f"Forecast key mismatch: {period}")
        if any(not math.isclose(float(a[k]["actual_volatility"]),
                                float(b[k]["actual_volatility"]),abs_tol=1e-12) for k in a):
            raise ValueError(f"Forecast target mismatch: {period}")
        decision=read(HERE/f"{period}_group_decisions.csv")
        main=read(FINAL/f"{period}_decisions.csv")
        main_dates={r["decision_date"] for r in main if r["policy"]=="cap_nominal_ridge"}
        group_dates={r["decision_date"] for r in decision if r["policy"]=="group_nominal"}
        if main_dates!=group_dates or len(decision)!=2*len(main_dates):
            raise ValueError(f"Decision date mismatch: {period}")
        for row in decision:
            w=[float(row[f"weight_{a}"]) for a in ASSETS]
            labels=[int(row[f"cluster_{a}"]) for a in ASSETS]
            cap=float(row["group_cap_used"])
            if not math.isclose(sum(w),1,abs_tol=1e-7) or min(w)<-1e-7 or max(w)>.150001:
                raise ValueError(f"Simplex/asset cap violation: {period}")
            if any(sum(w[j] for j in range(10) if labels[j]==group)>cap+2e-5
                   for group in set(labels)):
                raise ValueError(f"Group cap violation: {period}")
        checks[period]={"forecast_rows":len(ext),"matched_decision_dates":len(main_dates),
                        "group_decision_rows":len(decision),"constraint_violations":0}
    (HERE/"output_checks.json").write_text(json.dumps(checks,indent=2)+"\n")
    print(json.dumps(checks,indent=2))

if __name__=="__main__":main()
