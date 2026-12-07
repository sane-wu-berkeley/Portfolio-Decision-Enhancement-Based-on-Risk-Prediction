"""Training-selected K-means group cap, matched to saved nominal/DRO runs."""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import cvxpy as cp
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
FINAL=PROJECT/"experiments/risk_forecast_final"
sys.path.insert(0,str(FINAL))
from run_decisions import INDUSTRIES, SCENARIOS, CAP, inputs, vec, score, cvar_loss

ALPHA=.95
COST=.001
GROUP_CAP=.4
RADIUS=.00025


def industry_features(returns:np.ndarray)->np.ndarray:
    market=returns.mean(axis=1)
    variance=float(np.var(market))
    return np.column_stack((
        returns.mean(axis=0),
        np.sqrt(np.mean(returns**2,axis=0)),
        np.sqrt(np.mean(np.minimum(returns,0)**2,axis=0)),
        np.mean((returns-returns.mean(axis=0))*(market[:,None]-market.mean()),axis=0)/variance))


def choose_k(dates:list[str],matrix:np.ndarray)->dict:
    training=matrix[[i for i,d in enumerate(dates) if "2000-01-01"<=d<="2009-12-31"]]
    x=StandardScaler().fit_transform(industry_features(training))
    scores={}
    for k in (3,4):
        labels=KMeans(n_clusters=k,n_init=20,random_state=42).fit_predict(x)
        scores[k]=float(silhouette_score(x,labels))
    chosen=max(scores,key=lambda k:(scores[k],-k))
    return {"training_days":len(training),"training_silhouette":scores,"selected_k":chosen}


def feasible_cap(labels:np.ndarray,k:int)->float:
    counts=np.bincount(labels,minlength=k)
    if sum(min(GROUP_CAP,CAP*n) for n in counts)>=1-1e-12:
        return GROUP_CAP
    lo,hi=GROUP_CAP,1.0
    for _ in range(50):
        mid=(lo+hi)/2
        if sum(min(mid,CAP*n) for n in counts)>=1:hi=mid
        else:lo=mid
    return hi+1e-7


class GroupOptimizer:
    def __init__(self,k:int):
        self.scenarios=cp.Parameter((SCENARIOS,10))
        self.previous=cp.Parameter(10)
        self.groups=cp.Parameter((k,10))
        self.group_cap=cp.Parameter(nonneg=True)
        self.radius=cp.Parameter(nonneg=True)
        self.w=cp.Variable(10)
        eta=cp.Variable()
        loss=-self.scenarios@self.w
        cvar=eta+cp.sum(cp.pos(loss-eta))/((1-ALPHA)*SCENARIOS)
        objective=cvar+self.radius/(1-ALPHA)*cp.norm2(self.w)
        objective+=COST*cp.norm1(self.w-self.previous)
        constraints=[self.w>=0,cp.sum(self.w)==1,self.w<=CAP,
                     self.groups@self.w<=self.group_cap]
        self.problem=cp.Problem(cp.Minimize(objective),constraints)

    def solve(self,scenarios,previous,labels,k,group_cap,radius):
        matrix=np.zeros((k,10))
        matrix[labels,np.arange(10)]=1.0
        self.scenarios.value=scenarios
        self.previous.value=previous
        self.groups.value=matrix
        self.group_cap.value=group_cap
        self.radius.value=radius
        self.problem.solve(solver=cp.CLARABEL,warm_start=True)
        if self.problem.status not in (cp.OPTIMAL,cp.OPTIMAL_INACCURATE):
            raise RuntimeError(f"Group optimization failed: {self.problem.status}")
        w=np.maximum(np.asarray(self.w.value).reshape(-1),0)
        w=w/w.sum()
        if np.max(matrix@w)>group_cap+2e-5 or max(w)>CAP+2e-5:
            raise ValueError("Group/individual cap violated")
        return w


def block_intervals(left:np.ndarray,right:np.ndarray)->dict:
    n=len(left);rng=np.random.default_rng(42);mean=[];tail=[]
    for _ in range(2000):
        starts=rng.integers(n,size=math.ceil(n/12))
        ix=np.concatenate([(np.arange(12)+s)%n for s in starts])[:n]
        mean.append(float(np.mean(right[ix]-left[ix])))
        tail.append(cvar_loss(left[ix],ALPHA)-cvar_loss(right[ix],ALPHA))
    return {"mean_net_return_gain":[float(np.mean(right-left)),
        *[float(x) for x in np.quantile(mean,[.025,.975])]],
        "cvar_loss_reduction":[cvar_loss(left,ALPHA)-cvar_loss(right,ALPHA),
        *[float(x) for x in np.quantile(tail,[.025,.975])]]}


def main()->None:
    risk,returns,daily,rf=inputs()
    calendar=sorted(daily)
    matrix=np.array([daily[d] for d in calendar])
    pos={d:i for i,d in enumerate(calendar)}
    selection=choose_k(calendar,matrix)
    k=selection["selected_k"]
    print("Training-only silhouette selection:",selection,flush=True)
    bank=[]
    for d in risk:
        residual=(vec(returns[d],"actual_return_5d")-vec(returns[d],"predicted_return_5d"))/\
            np.maximum(vec(risk[d],"trailing_5d"),1e-6)
        bank.append((risk[d][INDUSTRIES[0]]["exit_date"],d,residual))
    bank.sort(key=lambda z:(z[0],z[1]))
    reports={"selection":selection,"periods":{},"settings":{
        "features":"trailing 252 daily mean, RMS, downside RMS, market beta",
        "group_cap_target":GROUP_CAP,"single_asset_cap":CAP,"radius":RADIUS,
        "risk_input":"frozen Ridge","scenario_count":SCENARIOS,"cost":COST,"cvar_alpha":ALPHA}}
    for period in ("validation","test","holdout"):
        with (FINAL/f"{period}_decisions.csv").open(newline="") as handle:
            original=list(csv.DictReader(handle))
        main={name:{r["decision_date"]:float(r["net_five_day_return"])
                    for r in original if r["policy"]==name}
              for name in ("equal","cap_nominal_ridge")}
        decision_dates=sorted(main["equal"])
        if set(main["equal"])!=set(main["cap_nominal_ridge"]):raise ValueError("Main dates differ")
        optimizer=GroupOptimizer(k)
        states={name:{"w":np.full(10,.1),"net":[],"rf":[],"turnover":[],
                      "daily_wealth":[1.0]} for name in ("group_nominal","group_dro")}
        group_records=[];relaxations=0;max_cap=GROUP_CAP
        bankpos=0;available=[]
        for count,d in enumerate(decision_dates):
            while bankpos<len(bank) and bank[bankpos][0]<=d:
                available.append(bank[bankpos][2]);bankpos+=1
            shocks=np.asarray(available[-SCENARIOS:])
            if shocks.shape!=(SCENARIOS,10):raise ValueError("Incomplete scenario bank")
            scenarios=vec(returns[d],"predicted_return_5d")+shocks*vec(risk[d],"ridge")
            j=pos[d]
            if j<251:raise ValueError("Insufficient trailing returns")
            features=StandardScaler().fit_transform(industry_features(matrix[j-251:j+1]))
            labels=KMeans(n_clusters=k,n_init=20,random_state=42).fit_predict(features)
            cap=feasible_cap(labels,k)
            if cap>GROUP_CAP+1e-6:relaxations+=1
            max_cap=max(max_cap,cap)
            execution= risk[d][INDUSTRIES[0]]["execution_date"]
            end=risk[d][INDUSTRIES[0]]["exit_date"]
            i0=pos[execution];i1=pos[end]
            if i1-i0!=5:raise ValueError("Wrong holding length")
            earned=calendar[i0+1:i1+1]
            block_rf=float(np.prod([1+rf[day] for day in earned])-1)
            for name,s in states.items():
                radius=0.0 if name=="group_nominal" else RADIUS
                target=optimizer.solve(scenarios,s["w"],labels,k,cap,radius)
                turnover=float(np.abs(target-s["w"]).sum())
                before=s["daily_wealth"][-1]
                wealth=before*(1-COST*turnover)
                s["daily_wealth"].append(wealth)
                w=target.copy()
                for day in earned:
                    gross=float(w@daily[day]);wealth*=1+gross
                    s["daily_wealth"].append(wealth)
                    w=w*(1+daily[day])/(1+gross)
                s["w"]=w
                s["net"].append(wealth/before-1)
                s["rf"].append(block_rf)
                s["turnover"].append(turnover)
                group_records.append({"period":period,"decision_date":d,"execution_date":execution,
                    "exit_date":end,"policy":name,"net_five_day_return":s["net"][-1],
                    "turnover_l1":turnover,"group_cap_used":cap,
                    "cluster_sizes":"-".join(map(str,np.bincount(labels,minlength=k))),
                    **{f"cluster_{a}":int(labels[i]) for i,a in enumerate(INDUSTRIES)},
                    **{f"weight_{a}":float(target[i]) for i,a in enumerate(INDUSTRIES)}})
            if count%50==0 or count==len(decision_dates)-1:
                print(f"{period}: {count+1}/{len(decision_dates)}",flush=True)
        with (HERE/f"{period}_group_decisions.csv").open("w",newline="") as handle:
            writer=csv.DictWriter(handle,fieldnames=list(group_records[0]))
            writer.writeheader();writer.writerows(group_records)
        baseline=json.loads((FINAL/f"{period}_decision_results.json").read_text())["metrics"]
        scores={name:score(s,ALPHA) for name,s in states.items()}
        scores["cap_nominal_ridge"]=baseline["cap_nominal_ridge"]
        scores["equal"]=baseline["equal"]
        all_net={name:np.array([main[name][d] for d in decision_dates]) for name in main}
        all_net.update({name:np.array(s["net"]) for name,s in states.items()})
        comparisons={f"{right}_vs_{left}":block_intervals(all_net[left],all_net[right])
             for left,right in (("cap_nominal_ridge","group_nominal"),
                                 ("group_nominal","group_dro"),("equal","group_nominal"),
                                 ("equal","group_dro"))}
        reports["periods"][period]={"decision_count":len(decision_dates),
            "group_cap_relaxation_count":relaxations,"max_group_cap_used":max_cap,
            "metrics":scores,"paired_intervals":comparisons}
    (HERE/"group_cap_results.json").write_text(json.dumps(reports,indent=2)+"\n")
    print(json.dumps({p:{"relaxations":v["group_cap_relaxation_count"],
           "metrics":{n:{"wealth":q["final_wealth"],"cvar":q["cvar_net_5d_loss"],
                         "turnover":q["mean_l1_turnover"]} for n,q in v["metrics"].items()}}
           for p,v in reports["periods"].items()},indent=2))


if __name__=="__main__":main()
