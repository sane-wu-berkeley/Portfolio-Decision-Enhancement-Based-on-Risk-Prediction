"""Paired moving-block intervals for mean return and empirical CVaR differences."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PAIRS = (("cap_nominal_trailing","cap_nominal_ridge"),
         ("cap_nominal_ridge","cap_dro_ridge_0.00025"),
         ("equal","cap_nominal_ridge"),
         ("equal","cap_dro_ridge_0.00025"))


def cvar(x):
    n = max(1,math.ceil(.05*len(x)))
    return float(np.sort(-x)[-n:].mean())


def main():
    out={}
    for part in ("validation","test","holdout"):
        with (HERE/f"{part}_decisions.csv").open(newline="") as handle:
            rows=list(csv.DictReader(handle))
        by={}
        for r in rows:
            by.setdefault(r["policy"],{})[r["decision_date"]]=float(r["net_five_day_return"])
        dates=sorted(by["equal"]); n=len(dates)
        out[part]={"decisions":n,"cvar_tail_count":max(1,math.ceil(.05*n)),"pairs":{}}
        rng=np.random.default_rng(42)
        bootstrap=[]
        for _ in range(2000):
            starts=rng.integers(n,size=math.ceil(n/12))
            bootstrap.append(np.concatenate([(np.arange(12)+s)%n for s in starts])[:n])
        for left,right in PAIRS:
            a=np.array([by[left][d] for d in dates]); b=np.array([by[right][d] for d in dates])
            mean=np.array([np.mean(b[ix]-a[ix]) for ix in bootstrap])
            risk=np.array([cvar(a[ix])-cvar(b[ix]) for ix in bootstrap])
            out[part]["pairs"][f"{right}_vs_{left}"]={
                "mean_net_gain": [float(np.mean(b-a)),
                                  *[float(x) for x in np.quantile(mean,[.025,.975])]],
                "cvar_loss_reduction": [cvar(a)-cvar(b),
                                       *[float(x) for x in np.quantile(risk,[.025,.975])]]}
    (HERE/"decision_uncertainty.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({k:{"decisions":v["decisions"],"cvar_tail_count":v["cvar_tail_count"]}
                      for k,v in out.items()},indent=2))


if __name__=="__main__": main()
