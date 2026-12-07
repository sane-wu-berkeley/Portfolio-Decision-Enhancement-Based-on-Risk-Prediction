"""Small isolated feasibility test for a return--CVaR objective.

This imports the existing saved forecast/return construction but writes only to
experiments/multiobjective_feasibility. It does not alter the main pipeline.
"""
from __future__ import annotations

import csv, json, math, sys
from pathlib import Path
import cvxpy as cp
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments/risk_forecast_final"))
import run_decisions as base

CAP = 0.15
COST = 0.001
ALPHA = 0.95
SCENARIOS = 500
# The objective is CVaR - gamma * predicted return + cost.  Gamma is
# dimensionless only after recognizing that both terms are decimal returns.
GAMMAS = (0.0, 5.0, 10.0, 25.0, 50.0, 100.0)


class ReturnRiskOptimizer:
    def __init__(self, gamma: float):
        self.scenario = cp.Parameter((SCENARIOS, 10))
        self.mu = cp.Parameter(10)
        self.previous = cp.Parameter(10)
        self.w = cp.Variable(10)
        self.eta = cp.Variable()
        loss = -(self.scenario @ self.w)
        cvar = self.eta + cp.sum(cp.pos(loss - self.eta)) / ((1-ALPHA)*SCENARIOS)
        objective = cvar - gamma * self.mu @ self.w + COST * cp.norm1(self.w-self.previous)
        self.problem = cp.Problem(cp.Minimize(objective), [self.w >= 0,
                              cp.sum(self.w) == 1, self.w <= CAP])

    def solve(self, scenarios: np.ndarray, mu: np.ndarray, previous: np.ndarray) -> np.ndarray:
        self.scenario.value = scenarios
        self.mu.value = mu
        self.previous.value = previous
        self.problem.solve(solver=cp.CLARABEL, warm_start=True)
        if self.problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            raise RuntimeError(self.problem.status)
        w = np.maximum(np.asarray(self.w.value).reshape(-1), 0)
        return w / w.sum()


def cvar(x: np.ndarray) -> float:
    n = max(1, math.ceil((1-ALPHA)*len(x)))
    return float(np.sort(-x)[-n:].mean())


def block_ci(delta: np.ndarray, block: int = 12, seed: int = 42) -> list[float]:
    """Paired moving-block interval for a date-level mean difference."""
    rng = np.random.default_rng(seed)
    n = len(delta); draws = []
    for _ in range(2000):
        starts = rng.integers(0, n, size=math.ceil(n/block))
        ix = np.concatenate([(np.arange(block)+s) % n for s in starts])[:n]
        draws.append(float(delta[ix].mean()))
    return [float(delta.mean()), *[float(x) for x in np.quantile(draws, (.025,.975))]]


def run(period: str, risk: dict, returns: dict, daily: dict, rf: dict) -> dict:
    if period == "validation":
        eligible = sorted(d for d in risk if "2012-01-01" <= d < "2015-01-01")
    elif period == "test":
        eligible = sorted(d for d in risk if "2015-01-01" <= d < "2026-01-01")
    else:
        raise ValueError(period)

    bank = []
    for d in risk:
        shock = ((base.vec(returns[d], "actual_return_5d") -
                  base.vec(returns[d], "predicted_return_5d")) /
                 np.maximum(base.vec(risk[d], "trailing_5d"), 1e-6))
        bank.append((risk[d][base.INDUSTRIES[0]]["exit_date"], d, shock))
    bank.sort(key=lambda z: (z[0], z[1]))
    first = next(d for d in eligible if sum(z[0] <= d for z in bank) >= SCENARIOS)
    decisions = [d for d in eligible if d >= first][::5]
    dates = sorted(daily)
    loc = {d:i for i,d in enumerate(dates)}
    completed, pos = [], 0
    states = {g:{"w":np.full(10, .1), "net":[], "rf":[], "turn":[], "wealth":[1.0]}
              for g in GAMMAS}
    opt = {g: ReturnRiskOptimizer(g) for g in GAMMAS}

    for d in decisions:
        while pos < len(bank) and bank[pos][0] <= d:
            completed.append(bank[pos][2]); pos += 1
        shocks = np.asarray(completed[-SCENARIOS:])
        if shocks.shape != (SCENARIOS, 10):
            raise RuntimeError("incomplete scenario bank")
        mu = base.vec(returns[d], "predicted_return_5d")
        risk_now = base.vec(risk[d], "ridge")
        scenarios = mu + shocks * risk_now
        ex = risk[d][base.INDUSTRIES[0]]
        earned_dates = dates[loc[ex["execution_date"]]+1:loc[ex["exit_date"]]+1]
        realized = np.asarray([daily[x] for x in earned_dates], dtype=float)
        block = np.prod(1+realized, axis=0)-1
        rf_block = float(np.prod([1+rf[x] for x in earned_dates])-1)
        for gamma in GAMMAS:
            st = states[gamma]; prev = st["w"]
            w = opt[gamma].solve(scenarios, mu, prev)
            trade = float(np.abs(w-prev).sum())
            net = float(np.prod(1 + realized @ w) * (1-COST*trade) - 1)
            st["w"] = w; st["net"].append(net); st["rf"].append(rf_block)
            st["turn"].append(trade); st["wealth"].append(st["wealth"][-1]*(1+net))

    out = {}
    for gamma, st in states.items():
        net=np.asarray(st["net"]); wealth=np.asarray(st["wealth"])
        excess=net-np.asarray(st["rf"])
        tail=cvar(net)
        utility=float(net.mean()-.5*tail)
        out[str(gamma)]={"decisions":len(net), "terminal_wealth":float(wealth[-1]),
            "mean_net_5d":float(net.mean()), "annualized_excess_sharpe":float(np.sqrt(252/5)*excess.mean()/excess.std(ddof=1)),
            "cvar_95_net_loss":tail, "max_drawdown":float(np.min(wealth/np.maximum.accumulate(wealth)-1)),
            "mean_l1_turnover":float(np.mean(st["turn"])), "utility_mean_minus_half_cvar":utility,
            "final_weight":np.asarray(st["w"]).round(8).tolist(),
            "net_path":net.tolist()}
    return out


def main():
    risk, returns, daily, rf = base.inputs()
    result={"design":{"objective":"CVaR_0.95 - gamma * predicted 5-day return + 10bp L1 cost",
        "cap":CAP,"cost":COST,"scenarios":SCENARIOS,"gammas":list(GAMMAS),
        "validation":"2012-2014 matched decisions; gamma selected by validation utility",
        "test":"2015-2025 exploratory; gamma frozen from validation"},
        "validation":run("validation",risk,returns,daily,rf)}
    best=max(result["validation"], key=lambda g: result["validation"][g]["utility_mean_minus_half_cvar"])
    result["selected_gamma"]=float(best)
    result["test"]=run("test",risk,returns,daily,rf)
    base_path=np.asarray(result["test"]["0.0"]["net_path"])
    result["test_paired_intervals_vs_gamma0"]={}
    for g,z in result["test"].items():
        if g != "0.0":
            result["test_paired_intervals_vs_gamma0"][g] = block_ci(np.asarray(z["net_path"])-base_path)
    (HERE/"multiobjective_results.json").write_text(json.dumps(result,indent=2)+"\n")
    lines=["# Multi-objective return--risk feasibility test","",
      "Objective: minimize empirical 95% CVaR minus gamma times the trailing-window predicted five-day return plus 10 bp proportional L1 turnover cost. All policies use a 15% per-industry cap, 500 completed scenarios, and the existing timing rule.","",
      f"Validation selected gamma = **{best}** using mean realized five-day net return minus one-half realized CVaR. Test results are exploratory because the period was previously inspected.","",
      "| gamma | period | wealth | Sharpe | CVaR | drawdown | turnover | utility |", "|---:|---|---:|---:|---:|---:|---:|---:|"]
    for period in ("validation","test"):
      for g,z in result[period].items():
        lines.append(f"| {g} | {period} | {z['terminal_wealth']:.3f} | {z['annualized_excess_sharpe']:.3f} | {100*z['cvar_95_net_loss']:.2f}% | {100*z['max_drawdown']:.1f}% | {z['mean_l1_turnover']:.3f} | {100*z['utility_mean_minus_half_cvar']:.3f}% |")
    lines += ["", "Paired interval format is mean net-return difference versus gamma=0, followed by the 95% moving-block interval."]
    for g,ci in result["test_paired_intervals_vs_gamma0"].items():
        lines.append(f"Gamma {g} versus 0: {ci[0]:.6f} [{ci[1]:.6f}, {ci[2]:.6f}]")
    lines += ["", "Interpretation: gamma=0 reproduces the nominal risk-only objective. A positive gamma is feasible computationally, but it should be promoted only if its validation utility is better and its frozen test improvement is economically meaningful and uncertainty-robust. The return forecast is a trailing mean, not a validated ML return forecast; this experiment therefore tests a new decision objective, not a new return-prediction claim."]
    (HERE/"SUMMARY.md").write_text("\n".join(lines)+"\n")
    print(json.dumps({"selected_gamma":result["selected_gamma"],"validation":result["validation"],"test":result["test"]},indent=2))

if __name__ == "__main__": main()
