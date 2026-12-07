"""Frozen 17-industry model functions for a matched 15%-cap sensitivity.

This script has no path to the 2015-2026 source. It reads two physically
restricted CSV snapshots, verifies their maximum date, and writes frozen
choices. Module functions are reused by 02_test_evaluate.py without running
this script's main function.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import warnings
from datetime import date
from pathlib import Path

import cvxpy as cp
import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import Lasso, Ridge
from sklearn.metrics import silhouette_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
RESTRICTED_RETURNS = HERE / "data/train_validation_returns.csv"
RESTRICTED_VIX = HERE / "data/train_validation_vix.csv"
INDUSTRIES = ("Food", "Mines", "Oil", "Clths", "Durbl", "Chems", "Cnsum",
              "Cnstr", "Steel", "FabPr", "Machn", "Cars", "Trans", "Utils",
              "Rtail", "Finan", "Other")
N_ASSETS = len(INDUSTRIES)
N_LINEAR_FEATURES = 11 + N_ASSETS
N_PCA_BASE_FEATURES = 8 + N_ASSETS
FEATURE_NAMES = ("industry_log_rms_5", "industry_log_rms_20", "industry_log_rms_60",
                 "market_log_rms_5", "market_log_rms_20", "market_log_rms_60",
                 "industry_mean_5", "industry_mean_20", "industry_downside_20",
                 "log_vix", "log_vix_change")
RIDGE_GRID = (1.0, 10.0, 100.0, 1000.0)
LASSO_GRID = (0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03)
RADIUS_GRID = (0.0, 0.0001, 0.00025, 0.0005, 0.001)
SCENARIO_COUNT = 500
ASSET_CAP = 0.15
CVaR_ALPHA = 0.95
BASE_COST = 0.001


def read_daily(path: Path, maximum: str | None = None) -> list[dict]:
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or "date" not in rows[0]:
        raise ValueError(f"Invalid daily returns: {path}")
    days = [r["date"] for r in rows]
    if days != sorted(set(days)):
        raise ValueError("Daily dates are not strictly increasing")
    if maximum and max(days) > maximum:
        raise ValueError("Restricted returns contain post-2014 data")
    return rows


def read_vix(path: Path, maximum: str | None = None) -> dict[str, float]:
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or set(rows[0]) != {"observation_date", "VIXCLS"}:
        raise ValueError("Invalid VIX schema")
    if maximum and max(r["observation_date"] for r in rows) > maximum:
        raise ValueError("Restricted VIX contains post-2014 data")
    return {r["observation_date"]: float(r["VIXCLS"]) for r in rows
            if r["VIXCLS"] not in ("", ".")}


def five_years_earlier(day: str) -> str:
    d = date.fromisoformat(day)
    try:
        return d.replace(year=d.year - 5).isoformat()
    except ValueError:
        return d.replace(year=d.year - 5, day=28).isoformat()


def build_panel(daily_rows: list[dict], vix_map: dict[str, float]) -> dict:
    """Build only causal feature values; target arrays are used only after exit."""
    daily_dates = np.array([r["date"] for r in daily_rows])
    returns = np.array([[float(r[a]) for a in INDUSTRIES] for r in daily_rows])
    rf = np.array([float(r["RF"]) for r in daily_rows])
    missing = [d for d in daily_dates if d not in vix_map]
    if missing:
        raise ValueError(f"Unmatched VIX date: {missing[0]}")
    vix = np.array([vix_map[d] for d in daily_dates])
    market = returns.mean(axis=1)
    origin = np.arange(60, len(daily_dates) - 6)
    n = len(origin)
    features = np.empty((n, N_ASSETS, 11))
    target = np.empty((n, N_ASSETS))
    trail = np.empty((n, N_ASSETS))
    target_return = np.empty((n, N_ASSETS))
    for j, t in enumerate(origin):
        past_market = market[t - 59:t + 1]
        market_rms = [np.sqrt(np.mean(past_market[-h:] ** 2)) for h in (5, 20, 60)]
        vix_change = float(np.log(vix[t] / vix[t - 5]))
        for i in range(N_ASSETS):
            past = returns[t - 59:t + 1, i]
            own_rms = [np.sqrt(np.mean(past[-h:] ** 2)) for h in (5, 20, 60)]
            features[j, i] = [*np.log(np.maximum(own_rms, 1e-6)),
                              *np.log(np.maximum(market_rms, 1e-6)),
                              np.mean(past[-5:]), np.mean(past[-20:]),
                              np.mean(np.minimum(past[-20:], 0) ** 2),
                              np.log(vix[t]), vix_change]
            earned = returns[t + 2:t + 7, i]
            target[j, i] = np.sqrt(np.mean(earned ** 2))
            trail[j, i] = own_rms[0]
            target_return[j, i] = np.prod(1 + earned) - 1
    return {"daily_dates": daily_dates, "daily_returns": returns, "rf": rf,
            "decision_dates": daily_dates[origin],
            "execution_dates": daily_dates[origin + 1],
            "exit_dates": daily_dates[origin + 6],
            "features": features, "target": target, "trailing_5d": trail,
            "target_return": target_return, "origin": origin}


def monthly_masks(panel: dict, month: str) -> tuple[np.ndarray, np.ndarray, dict]:
    dates = panel["decision_dates"]
    daily = panel["daily_dates"]
    select = np.char.startswith(dates.astype(str), month)
    if not select.any():
        raise ValueError(f"No panel rows for {month}")
    refit = str(dates[select][0])
    t = int(np.searchsorted(daily, refit))
    if t < 2 or daily[t] != refit:
        raise ValueError("Invalid refit date")
    cutoff = str(daily[t - 2])  # T-2 means two trading days, not calendar days.
    start = five_years_earlier(refit)
    train = (dates >= start) & (dates <= cutoff) & (panel["exit_dates"] <= refit)
    if not train.any() or max(dates[train]) > cutoff or max(panel["exit_dates"][train]) > refit:
        raise ValueError(f"Temporal training violation: {month}")
    audit = {"month": month, "refit_T": refit, "T_minus_2_trading_days": cutoff,
             "window_start": start, "train_feature_min": str(min(dates[train])),
             "train_feature_max": str(max(dates[train])),
             "train_exit_max": str(max(panel["exit_dates"][train])),
             "eval_min": str(min(dates[select])), "eval_max": str(max(dates[select])),
             "training_industry_rows": int(N_ASSETS * train.sum())}
    return train, select, audit


def write_audit(record: dict, phase: str) -> None:
    with (HERE / "LEAKAGE_AUDIT.log").open("a") as stream:
        stream.write(f"{phase} " + " ".join(f"{k}={v}" for k, v in record.items()) + "\n")


def matrices(panel: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    f = panel["features"]
    n = len(f)
    onehot = np.broadcast_to(np.eye(N_ASSETS), (n, N_ASSETS, N_ASSETS))
    x = np.concatenate((f, onehot), axis=2)
    tree = np.concatenate((f, np.broadcast_to(np.arange(N_ASSETS), (n, N_ASSETS))[..., None]), axis=2)
    return x, tree, onehot


def initial_lasso_cv(panel: dict, x: np.ndarray) -> dict:
    dates = panel["decision_dates"]
    exits = panel["exit_dates"]
    y = panel["target"]
    usable = (dates <= "2009-12-31") & (exits <= "2009-12-31")
    unique = dates[usable]
    fold_results = []
    for alpha in LASSO_GRID:
        fold_mae = []
        for ti, vi in TimeSeriesSplit(n_splits=4).split(unique):
            first = str(unique[vi[0]])
            cutoff = str(unique[ti[-1]])
            train = usable & (dates <= cutoff) & (exits < first)
            val = usable & (dates >= first) & (dates <= unique[vi[-1]])
            scaler = StandardScaler().fit(x[train].reshape(-1, N_LINEAR_FEATURES))
            fit = Lasso(alpha=alpha, max_iter=5000, random_state=42).fit(
                scaler.transform(x[train].reshape(-1, N_LINEAR_FEATURES)), np.log(np.maximum(y[train].reshape(-1), 1e-6)))
            pred = np.exp(fit.predict(scaler.transform(x[val].reshape(-1, N_LINEAR_FEATURES))))
            fold_mae.append(float(np.mean(abs(y[val].reshape(-1) - pred))))
        fold_results.append({"alpha": alpha, "fold_mae": fold_mae, "mean_mae": float(np.mean(fold_mae))})
    best = min(fold_results, key=lambda r: (r["mean_mae"], r["alpha"]))["alpha"]
    return {"selected_alpha": best, "training_folds": fold_results}


def industry_features(returns: np.ndarray) -> np.ndarray:
    market = returns.mean(axis=1)
    var = float(np.var(market))
    return np.column_stack((returns.mean(axis=0), np.sqrt(np.mean(returns ** 2, axis=0)),
        np.sqrt(np.mean(np.minimum(returns, 0) ** 2, axis=0)),
        np.mean((returns - returns.mean(axis=0)) * (market[:, None] - market.mean()), axis=0) / var))


def select_k(panel: dict) -> dict:
    raw = panel["daily_returns"][panel["daily_dates"] <= "2009-12-31"]
    features = StandardScaler().fit_transform(industry_features(raw))
    scores = {}
    for k in (3, 4):
        labels = KMeans(n_clusters=k, n_init=20, random_state=42).fit_predict(features)
        scores[str(k)] = float(silhouette_score(features, labels))
    chosen = max((3, 4), key=lambda k: (scores[str(k)], -k))
    return {"selected_k": chosen, "training_silhouette": scores, "training_days": len(raw)}


def forecast_month(panel: dict, train: np.ndarray, select: np.ndarray,
                   ridge_alpha: float, lasso_alpha: float,
                   include_nonlinear: bool = True) -> dict[str, np.ndarray]:
    x, tree, onehot = matrices(panel)
    y = panel["target"]
    train_x = x[train].reshape(-1, N_LINEAR_FEATURES)
    select_x = x[select].reshape(-1, N_LINEAR_FEATURES)
    train_y = np.log(np.maximum(y[train].reshape(-1), 1e-6))
    scaler = StandardScaler().fit(train_x)
    scaled_train = scaler.transform(train_x)
    scaled_select = scaler.transform(select_x)
    pred = {"trailing_5d": panel["trailing_5d"][select].copy()}
    pred["ridge"] = np.exp(Ridge(alpha=ridge_alpha).fit(scaled_train, train_y).predict(scaled_select)).reshape(-1, N_ASSETS)
    pred["lasso"] = np.exp(Lasso(alpha=lasso_alpha, max_iter=5000, random_state=42)
        .fit(scaled_train, train_y).predict(scaled_select)).reshape(-1, N_ASSETS)
    cross20 = panel["features"][:, :, 1]
    pca_scaler = StandardScaler().fit(cross20[train])
    pca = PCA(n_components=3, svd_solver="full").fit(pca_scaler.transform(cross20[train]))
    train_pc = pca.transform(pca_scaler.transform(cross20[train]))
    select_pc = pca.transform(pca_scaler.transform(cross20[select]))
    own_train = np.concatenate((panel["features"][train, :, 0:3],
        panel["features"][train, :, 6:11], onehot[train]), axis=2)
    own_select = np.concatenate((panel["features"][select, :, 0:3],
        panel["features"][select, :, 6:11], onehot[select]), axis=2)
    for k in (2, 3):
        xx_train = np.concatenate((own_train, np.repeat(train_pc[:, None, :k], N_ASSETS, axis=1)), axis=2).reshape(-1, N_PCA_BASE_FEATURES+k)
        xx_select = np.concatenate((own_select, np.repeat(select_pc[:, None, :k], N_ASSETS, axis=1)), axis=2).reshape(-1, N_PCA_BASE_FEATURES+k)
        ss = StandardScaler().fit(xx_train)
        pred[f"pca{k}"] = np.exp(Ridge(alpha=ridge_alpha).fit(ss.transform(xx_train), train_y)
            .predict(ss.transform(xx_select))).reshape(-1, N_ASSETS)
    pred["pca_explained"] = pca.explained_variance_ratio_
    if include_nonlinear:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=ConvergenceWarning)
            boost = HistGradientBoostingRegressor(max_iter=100, max_leaf_nodes=15,
                min_samples_leaf=80, l2_regularization=10, categorical_features=[11],
                random_state=42).fit(tree[train].reshape(-1, 12), train_y)
            pred["gradient_boosting"] = np.exp(boost.predict(tree[select].reshape(-1, 12))).reshape(-1, N_ASSETS)
            mlp = MLPRegressor(hidden_layer_sizes=(16,), alpha=10, max_iter=120,
                early_stopping=True, validation_fraction=.1, n_iter_no_change=8,
                random_state=42).fit(scaled_train, train_y)
            pred["mlp"] = np.exp(mlp.predict(scaled_select)).reshape(-1, N_ASSETS)
    # Monthly mean return uses exactly the same completed training origins.
    mu = panel["target_return"][train].mean(axis=0)
    pred["return_mean"] = np.broadcast_to(mu, (int(select.sum()), N_ASSETS)).copy()
    return pred


def append_forecasts(panel: dict, select: np.ndarray, forecasts: dict, output: list[dict], period_end: str) -> None:
    positions = np.where(select & (panel["exit_dates"] < period_end))[0]
    select_pos = np.where(select)[0]
    mapping = {j: i for i, j in enumerate(select_pos)}
    for j in positions:
        local = mapping[j]
        for i, asset in enumerate(INDUSTRIES):
            output.append({"decision_date": str(panel["decision_dates"][j]),
                "execution_date": str(panel["execution_dates"][j]),
                "exit_date": str(panel["exit_dates"][j]), "industry": asset,
                "actual_volatility": float(panel["target"][j, i]),
                "actual_return_5d": float(panel["target_return"][j, i]),
                **{name: float(forecasts[name][local, i]) for name in
                   ("trailing_5d", "ridge", "lasso", "pca2", "pca3",
                    "gradient_boosting", "mlp", "return_mean")}})


def save_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def scores(rows: list[dict], model: str) -> dict:
    y = np.array([r["actual_volatility"] for r in rows])
    p = np.maximum(np.array([r[model] for r in rows]), 1e-6)
    return {"n": len(y), "mae": float(np.mean(abs(y-p))),
        "rmse": float(np.sqrt(np.mean((y-p)**2))),
        "qlike": float(np.mean(np.log(p*p) + y*y/(p*p)))}


def read_grouped(rows: list[dict]) -> dict[str, dict[str, dict]]:
    out = {}
    for row in rows:
        out.setdefault(row["decision_date"], {})[row["industry"]] = row
    if any(set(group) != set(INDUSTRIES) for group in out.values()):
        raise ValueError("Incomplete forecast date")
    return out


def vec(group: dict, field: str) -> np.ndarray:
    return np.array([float(group[a][field]) for a in INDUSTRIES])


def empirical_cvar(net: list[float], alpha: float = CVaR_ALPHA) -> float:
    tail = max(1, math.ceil((1-alpha)*len(net)))
    return float(np.sort(-np.array(net))[-tail:].mean())


class Optimizer:
    def __init__(self, cost: float = BASE_COST, group_k: int | None = None):
        self.scenario = cp.Parameter((SCENARIO_COUNT, N_ASSETS))
        self.previous = cp.Parameter(N_ASSETS)
        self.radius = cp.Parameter(nonneg=True)
        self.w = cp.Variable(N_ASSETS)
        eta = cp.Variable()
        loss = -(self.scenario @ self.w)
        cvar = eta + cp.sum(cp.pos(loss-eta))/((1-CVaR_ALPHA)*SCENARIO_COUNT)
        objective = cvar + self.radius/(1-CVaR_ALPHA)*cp.norm2(self.w)
        objective += cost*cp.norm1(self.w-self.previous)
        constraints = [self.w>=0, cp.sum(self.w)==1, self.w<=ASSET_CAP]
        if group_k:
            self.group = cp.Parameter((group_k,N_ASSETS))
            self.group_cap = cp.Parameter(nonneg=True)
            constraints.append(self.group@self.w<=self.group_cap)
        self.problem = cp.Problem(cp.Minimize(objective), constraints)

    def solve(self, scenario: np.ndarray, previous: np.ndarray, radius: float,
              labels: np.ndarray | None = None, group_cap: float | None = None) -> np.ndarray:
        self.scenario.value=scenario; self.previous.value=previous; self.radius.value=radius
        if labels is not None:
            g = np.zeros(self.group.shape)
            g[labels,np.arange(N_ASSETS)] = 1
            self.group.value=g; self.group_cap.value=group_cap
        self.problem.solve(solver=cp.CLARABEL, warm_start=True)
        if self.problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            raise RuntimeError(f"CVaR solve failed: {self.problem.status}")
        w=np.maximum(np.asarray(self.w.value).reshape(-1),0)
        return w/w.sum()


def radius_validation(panel: dict, rows: list[dict]) -> dict:
    grouped=read_grouped(rows)
    bank=[]
    for day,group in grouped.items():
        shock=(vec(group,"actual_return_5d")-vec(group,"return_mean"))/\
              np.maximum(vec(group,"trailing_5d"),1e-6)
        bank.append((group[INDUSTRIES[0]]["exit_date"],day,shock))
    bank.sort(key=lambda z:(z[0],z[1]))
    dates=sorted(d for d in grouped if d>="2012-01-01")
    start=next(d for d in dates if sum(z[0]<=d for z in bank)>=SCENARIO_COUNT)
    decisions=[d for d in dates if d>=start][::5]
    states={r:{"w":np.full(N_ASSETS,1/N_ASSETS),"net":[],"wealth":1.0} for r in RADIUS_GRID}
    optimizer=Optimizer()
    completed=[]; position=0
    for day in decisions:
        while position<len(bank) and bank[position][0]<=day:
            completed.append(bank[position][2]);position+=1
        group=grouped[day]
        scenarios=vec(group,"return_mean")+np.array(completed[-SCENARIO_COUNT:])*vec(group,"ridge")
        actual=vec(group,"actual_return_5d")
        for radius,s in states.items():
            target=optimizer.solve(scenarios,s["w"],radius)
            turnover=float(np.abs(target-s["w"]).sum())
            gross=float(target@actual)
            net=(1-BASE_COST*turnover)*(1+gross)-1
            s["wealth"]*=1+net;s["net"].append(net)
            s["w"]=target*(1+actual)/(1+gross)
    result={str(r):{"wealth":s["wealth"],"mean_net_5d":float(np.mean(s["net"])),
             "cvar_95_net_loss":empirical_cvar(s["net"]),
             "utility":float(np.mean(s["net"]))-.5*empirical_cvar(s["net"])}
            for r,s in states.items()}
    chosen=max(RADIUS_GRID,key=lambda r:(result[str(r)]["utility"],-r))
    return {"selected_radius":chosen,"validation_decisions":len(decisions),
            "first_decision":decisions[0],"scores":result}


def main() -> None:
    (HERE/"LEAKAGE_AUDIT.log").write_text("# Restricted selection: input files end 2014-12-31; no 2015-2026 source path is opened.\n")
    manifest=json.loads((HERE/"data/RESTRICTED_INPUT_MANIFEST.json").read_text())
    for filename,meta in manifest.items():
        source=HERE/"data"/filename
        if hashlib.sha256(source.read_bytes()).hexdigest()!=meta["sha256"]:
            raise ValueError("Restricted input hash mismatch")
    daily=read_daily(RESTRICTED_RETURNS,"2014-12-31")
    vix=read_vix(RESTRICTED_VIX,"2014-12-31")
    panel=build_panel(daily,vix)
    x,_,_=matrices(panel)
    lasso=initial_lasso_cv(panel,x)
    cluster=select_k(panel)
    months=sorted(set(d[:7] for d in panel["decision_dates"] if "2010-01-01"<=d<"2015-01-01"))
    ridge_values={a:[] for a in RIDGE_GRID}
    for number,month in enumerate(months):
        tr,ev,audit=monthly_masks(panel,month)
        write_audit(audit,"RIDGE_SELECTION")
        xx=x[tr].reshape(-1,N_LINEAR_FEATURES)
        yy=np.log(np.maximum(panel["target"][tr].reshape(-1),1e-6))
        scaler=StandardScaler().fit(xx)
        pxx=scaler.transform(x[ev].reshape(-1,N_LINEAR_FEATURES))
        for alpha in RIDGE_GRID:
            p=np.exp(Ridge(alpha=alpha).fit(scaler.transform(xx),yy).predict(pxx)).reshape(-1,N_ASSETS)
            valid=ev & (panel["exit_dates"]<"2015-01-01")
            select_ix=np.where(ev)[0]; valid_ix=np.where(valid)[0]
            loc=np.searchsorted(select_ix,valid_ix)
            ridge_values[alpha].extend(abs(panel["target"][valid]-p[loc]).reshape(-1).tolist())
        if number%12==0:print(f"Ridge selection {number+1}/{len(months)}",flush=True)
    ridge_mae={str(a):float(np.mean(v)) for a,v in ridge_values.items()}
    ridge_alpha=min(RIDGE_GRID,key=lambda a:(ridge_mae[str(a)],a))
    rows=[]; pca_var=[]
    for number,month in enumerate(months):
        tr,ev,audit=monthly_masks(panel,month)
        write_audit(audit,"FINAL_VALIDATION_FIT_AND_EVAL")
        pred=forecast_month(panel,tr,ev,ridge_alpha,lasso["selected_alpha"])
        append_forecasts(panel,ev,pred,rows,"2015-01-01")
        pca_var.append(pred["pca_explained"].tolist())
        if number%12==0:print(f"Validation models {number+1}/{len(months)}",flush=True)
    models=("trailing_5d","ridge","gradient_boosting","mlp","lasso","pca2","pca3")
    val_scores={m:scores(rows,m) for m in models}
    pca_components=min((2,3),key=lambda k:(val_scores[f"pca{k}"]["mae"],k))
    radius=radius_validation(panel,rows)
    save_csv(HERE/"validation_forecasts.csv",rows)
    report={"restricted_manifest":manifest,"validation_dates":[min(r["decision_date"] for r in rows),max(r["decision_date"] for r in rows)],
            "ridge_validation_mae_grid":ridge_mae,"validation_metrics":val_scores,
            "lasso_training_cv":lasso,"pca_mean_variance_ratio":np.mean(pca_var,axis=0).tolist(),
            "k_selection":cluster,"radius_selection":radius}
    (HERE/"selection_results.json").write_text(json.dumps(report,indent=2)+"\n")
    frozen={"ridge_alpha":ridge_alpha,"lasso_alpha":lasso["selected_alpha"],
        "pca_components":pca_components,"kmeans_k":cluster["selected_k"],
        "dro_radius":radius["selected_radius"],"scenario_count":SCENARIO_COUNT,
        "asset_cap":ASSET_CAP,"asset_count":N_ASSETS,"industries":INDUSTRIES,
        "cluster_cap_requested":0.40,"cvar_alpha":CVaR_ALPHA,"base_cost":BASE_COST,
        "fixed_gradient_boosting":{"max_iter":100,"max_leaf_nodes":15,"min_samples_leaf":80,"l2_regularization":10},
        "fixed_mlp":{"hidden_layer_sizes":[16],"alpha":10,"max_iter":120,"early_stopping":True},
        "selection_input_max_date":"2014-12-31","selection_inputs_sha256":{k:v["sha256"] for k,v in manifest.items()},
        "selection_note":"Ridge/PCA/radius chosen on validation, LASSO/K chosen on 2000-2009. Nonlinear settings mirror earlier pilot and are not historically pristine."}
    payload=json.dumps(frozen,indent=2)+"\n"
    (HERE/"frozen_params.json").write_text(payload)
    (HERE/"frozen_params.sha256").write_text(hashlib.sha256(payload.encode()).hexdigest()+"\n")
    print(json.dumps({"frozen_params":frozen,"validation_mae":{k:v["mae"] for k,v in val_scores.items()}},indent=2))


if __name__=="__main__":
    raise SystemExit("This cap sensitivity reuses the 20%-cap experiment's frozen model choices. Run 02_test_evaluate.py; do not reselect parameters.")
