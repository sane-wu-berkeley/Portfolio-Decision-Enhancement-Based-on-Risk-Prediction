"""Matched risk-input and capped nominal/DRO backtests; no prototype code."""
from __future__ import annotations

import csv
import json
import math
from datetime import date
from pathlib import Path

import cvxpy as cp
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PILOT = ROOT / "experiments/risk_forecast_pilot"
INDUSTRIES = ("NoDur", "Durbl", "Manuf", "Enrgy", "HiTec", "Telcm", "Shops", "Hlth", "Utils", "Other")
RADIUS_GRID = (0.0, 0.0001, 0.00025, 0.0005, 0.001)
SCENARIOS = 500
CAP = 0.15


def read_grouped(path: Path) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = {}
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            out.setdefault(row["decision_date"], {})[row["industry"]] = row
    if any(set(group) != set(INDUSTRIES) for group in out.values()):
        raise ValueError(f"Incomplete industry panel: {path}")
    return out


def vec(group: dict[str, dict], field: str) -> np.ndarray:
    return np.array([float(group[i][field]) for i in INDUSTRIES])


def five_years(day: date) -> date:
    try:
        return day.replace(year=day.year - 5)
    except ValueError:
        return day.replace(year=day.year - 5, day=28)


def make_holdout_returns(risk_dates: list[str]) -> dict[str, dict[str, dict]]:
    with (HERE / "data/industry_returns_through_2026_09.csv").open(newline="") as handle:
        daily = list(csv.DictReader(handle))
    dates = [row["date"] for row in daily]
    loc = {d: j for j, d in enumerate(dates)}
    matrix = np.array([[float(row[a]) for a in INDUSTRIES] for row in daily])
    out: dict[str, dict[str, dict]] = {}
    months = sorted(set(d[:7] for d in risk_dates))
    for month in months:
        current = sorted(d for d in risk_dates if d.startswith(month))
        first = current[0]
        start = five_years(date.fromisoformat(first)).isoformat()
        eligible = [j for j, d in enumerate(dates) if start <= d < first and j + 6 < len(dates)
                    and dates[j + 6] <= first]
        if len(eligible) < 500:
            raise ValueError(f"Insufficient completed return labels at {first}")
        label = np.array([np.prod(1 + matrix[j + 2:j + 7], axis=0) - 1 for j in eligible])
        mu = label.mean(axis=0)
        for d in current:
            j = loc[d]
            actual = np.prod(1 + matrix[j + 2:j + 7], axis=0) - 1
            out[d] = {a: {"decision_date": d, "execution_date": dates[j + 1],
                          "exit_date": dates[j + 6], "industry": a,
                          "predicted_return_5d": float(mu[k]),
                          "actual_return_5d": float(actual[k])}
                      for k, a in enumerate(INDUSTRIES)}
    with (HERE / "holdout_return_forecasts.csv").open("w", newline="") as handle:
        fields = list(next(iter(out.values()))[INDUSTRIES[0]])
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(row for d in sorted(out) for row in out[d].values())
    return out


def inputs() -> tuple[dict, dict, dict, dict]:
    risk, returns = {}, {}
    for part in ("validation", "test"):
        risk.update(read_grouped(PILOT / f"{part}_forecasts.csv"))
        returns.update(read_grouped(ROOT / f"data/processed/rolling_mean_{part}_predictions.csv"))
    holdout = read_grouped(HERE / "holdout_forecasts.csv")
    risk.update(holdout)
    returns.update(make_holdout_returns(sorted(holdout)))
    if set(risk) != set(returns):
        raise ValueError("Risk/return dates differ")
    for d in risk:
        if risk[d][INDUSTRIES[0]]["exit_date"] != returns[d][INDUSTRIES[0]]["exit_date"]:
            raise ValueError(f"Risk/return timing mismatch: {d}")
    with (HERE / "data/industry_returns_through_2026_09.csv").open(newline="") as handle:
        daily_rows = list(csv.DictReader(handle))
    daily = {row["date"]: np.array([float(row[a]) for a in INDUSTRIES]) for row in daily_rows}
    rf = {row["date"]: float(row["RF"]) for row in daily_rows}
    return risk, returns, daily, rf


class Optimizer:
    def __init__(self, alpha: float, cap: float | None, scenario_count: int = SCENARIOS):
        self.scenarios = cp.Parameter((scenario_count, 10))
        self.previous = cp.Parameter(10)
        self.radius = cp.Parameter(nonneg=True)
        self.cost = cp.Parameter(nonneg=True)
        self.w = cp.Variable(10)
        eta = cp.Variable()
        loss = -self.scenarios @ self.w
        cvar = eta + cp.sum(cp.pos(loss - eta)) / ((1 - alpha) * scenario_count)
        obj = cvar + self.radius / (1 - alpha) * cp.norm2(self.w)
        obj += self.cost * cp.norm1(self.w - self.previous)
        constraints = [self.w >= 0, cp.sum(self.w) == 1]
        if cap is not None:
            constraints.append(self.w <= cap)
        self.problem = cp.Problem(cp.Minimize(obj), constraints)

    def solve(self, scenarios: np.ndarray, previous: np.ndarray,
              radius: float, cost: float) -> np.ndarray:
        self.scenarios.value = scenarios
        self.previous.value = previous
        self.radius.value = radius
        self.cost.value = cost
        self.problem.solve(solver=cp.CLARABEL, warm_start=True)
        if self.problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            raise RuntimeError(self.problem.status)
        w = np.maximum(np.asarray(self.w.value).reshape(-1), 0)
        return w / w.sum()


def cvar_loss(net: np.ndarray, alpha: float) -> float:
    tail = max(1, math.ceil((1 - alpha) * len(net)))
    return float(np.sort(-net)[-tail:].mean())


def score(s: dict, alpha: float) -> dict:
    net = np.asarray(s["net"])
    excess = net - np.asarray(s["rf"])
    wealth = np.asarray(s["daily_wealth"])
    tail = cvar_loss(net, alpha)
    mean = float(net.mean())
    return {"decisions": len(net), "final_wealth": float(wealth[-1]),
            "mean_net_5d_return": mean,
            "annualized_excess_sharpe": float(np.sqrt(252 / 5) * excess.mean() / excess.std(ddof=1)),
            "cvar_net_5d_loss": tail,
            "daily_max_drawdown": float(np.min(wealth / np.maximum.accumulate(wealth) - 1)),
            "mean_l1_turnover": float(np.mean(s["turnover"])),
            "mean_minus_half_cvar": mean - 0.5 * tail}


def paired_ci(left: np.ndarray, right: np.ndarray, seed: int = 42) -> list[float]:
    delta = right - left
    n = len(delta)
    rng = np.random.default_rng(seed)
    boot = np.empty(2000)
    for b in range(len(boot)):
        starts = rng.integers(n, size=math.ceil(n / 12))
        ix = np.concatenate([(np.arange(12) + x) % n for x in starts])[:n]
        boot[b] = delta[ix].mean()
    return [float(delta.mean()), *[float(x) for x in np.quantile(boot, (0.025, 0.975))]]


def backtest(period: str, risk: dict, returns: dict, daily: dict, rf: dict,
             alpha: float = 0.95, cost: float = 0.001,
             focused_radius: float | None = None,
             scenario_count: int = SCENARIOS) -> dict:
    if period == "validation":
        dates = sorted(d for d in risk if "2012-01-01" <= d < "2015-01-01")
    elif period == "test":
        dates = sorted(d for d in risk if "2015-01-01" <= d < "2026-01-01")
    else:
        dates = sorted(d for d in risk if d >= "2026-01-01")
    bank = []
    for d in risk:
        residual = ((vec(returns[d], "actual_return_5d") - vec(returns[d], "predicted_return_5d")) /
                    np.maximum(vec(risk[d], "trailing_5d"), 1e-6))
        bank.append((risk[d][INDUSTRIES[0]]["exit_date"], d, residual))
    bank.sort(key=lambda x: (x[0], x[1]))
    start = next(d for d in dates if sum(x[0] <= d for x in bank) >= scenario_count)
    decisions = [d for d in dates if d >= start][::5]
    # Exclude any holdout decision that would leave its five-day horizon incomplete.
    for a, b in zip(decisions, decisions[1:]):
        if risk[a][INDUSTRIES[0]]["exit_date"] != risk[b][INDUSTRIES[0]]["execution_date"]:
            raise ValueError(f"Noncontiguous holdings: {a}, {b}")
    if focused_radius is None:
        policies = ["equal", "inverse_ridge", "uncapped_nominal_ridge",
                    "cap_nominal_trailing", "cap_nominal_ridge",
                    "cap_nominal_gradient_boosting", "cap_nominal_mlp"]
        policies += [f"cap_dro_ridge_{radius:g}" for radius in RADIUS_GRID[1:]]
    else:
        policies = ["equal", "cap_nominal_ridge"]
        if focused_radius > 0:
            policies.append(f"cap_dro_ridge_{focused_radius:g}")
    state = {name: {"w": np.full(10, 0.1), "net": [], "rf": [], "turnover": [],
                    "daily_wealth": [1.0]} for name in policies}
    cap_opt = Optimizer(alpha, CAP, scenario_count)
    free_opt = Optimizer(alpha, None, scenario_count)
    sorted_daily = sorted(daily)
    loc = {d: j for j, d in enumerate(sorted_daily)}
    completed = []
    position = 0
    output = []
    for count, d in enumerate(decisions):
        while position < len(bank) and bank[position][0] <= d:
            completed.append(bank[position][2]); position += 1
        shocks = np.asarray(completed[-scenario_count:])
        if shocks.shape != (scenario_count, 10):
            raise ValueError("Missing completed scenarios")
        mu = vec(returns[d], "predicted_return_5d")
        risk_now = {model: vec(risk[d], model) for model in
                    ("trailing_5d", "ridge", "gradient_boosting", "mlp")}
        scenario = {model: mu + shocks * p for model, p in risk_now.items()}
        j0 = loc[risk[d][INDUSTRIES[0]]["execution_date"]]
        j1 = loc[risk[d][INDUSTRIES[0]]["exit_date"]]
        assert j1 - j0 == 5
        earned_dates = sorted_daily[j0 + 1:j1 + 1]
        block_rf = float(np.prod([1 + rf[x] for x in earned_dates]) - 1)
        for name, s in state.items():
            previous = s["w"]
            if name == "equal":
                target = np.full(10, 0.1)
            elif name == "inverse_ridge":
                target = 1 / np.maximum(risk_now["ridge"], 1e-6)
                target = target / target.sum()
            else:
                model = ("trailing_5d" if name == "cap_nominal_trailing" else
                         "gradient_boosting" if name == "cap_nominal_gradient_boosting" else
                         "mlp" if name == "cap_nominal_mlp" else "ridge")
                radius = float(name.rsplit("_", 1)[-1]) if name.startswith("cap_dro") else 0.0
                opt = free_opt if name == "uncapped_nominal_ridge" else cap_opt
                target = opt.solve(scenario[model], previous, radius, cost)
            turnover = float(np.abs(target - previous).sum())
            before = s["daily_wealth"][-1]
            wealth = before * (1 - cost * turnover)
            s["daily_wealth"].append(wealth)  # execution-cost drawdown
            w = target.copy()
            for day in earned_dates:
                gross = float(w @ daily[day])
                wealth *= 1 + gross
                s["daily_wealth"].append(wealth)
                w = w * (1 + daily[day]) / (1 + gross)
            s["w"] = w
            s["net"].append(wealth / before - 1)
            s["rf"].append(block_rf)
            s["turnover"].append(turnover)
            output.append({"period": period, "decision_date": d, "execution_date": sorted_daily[j0],
                           "exit_date": sorted_daily[j1], "policy": name,
                           "net_five_day_return": s["net"][-1], "turnover_l1": turnover,
                           **{f"weight_{a}": float(target[k]) for k, a in enumerate(INDUSTRIES)}})
        if count % 50 == 0 or count == len(decisions)-1:
            print(f"{period} alpha={alpha} cost={cost}: {count+1}/{len(decisions)}", flush=True)
    results = {name: score(s, alpha) for name, s in state.items()}
    intervals = {}
    for name in ("cap_nominal_ridge", "cap_nominal_trailing", "cap_nominal_gradient_boosting",
                 "cap_nominal_mlp", "cap_dro_ridge_0.0005"):
        if name not in state:
            continue
        intervals[f"{name}_minus_equal_mean_net"] = paired_ci(np.asarray(state["equal"]["net"]),
                                                                 np.asarray(state[name]["net"]))
    for name in policies:
        if name.startswith("cap_dro"):
            intervals[f"{name}_minus_capped_nominal_ridge_mean_net"] = paired_ci(
                np.asarray(state["cap_nominal_ridge"]["net"]), np.asarray(state[name]["net"]))
    if alpha == .95 and cost == .001 and focused_radius is None and scenario_count == SCENARIOS:
        with (HERE / f"{period}_decisions.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(output[0]))
            writer.writeheader(); writer.writerows(output)
    return {"period": period, "status": "validation" if period == "validation" else
            ("short later check" if period == "holdout" else "previously inspected exploratory"),
            "alpha": alpha, "cost": cost, "decision_count": len(decisions),
            "scenario_count": scenario_count,
            "first_decision": decisions[0], "last_exit": risk[decisions[-1]][INDUSTRIES[0]]["exit_date"],
            "metrics": results, "paired_intervals": intervals}


def main() -> None:
    risk, returns, daily, rf = inputs()
    validation = backtest("validation", risk, returns, daily, rf)
    selection = min(RADIUS_GRID, key=lambda x: (-validation["metrics"]["cap_nominal_ridge" if x == 0
                              else f"cap_dro_ridge_{x:g}"]["mean_minus_half_cvar"], x))
    (HERE / "validation_decision_results.json").write_text(json.dumps(
        {**validation, "selected_radius": selection, "selection_criterion": "max mean net 5d return minus 0.5 times net-loss CVaR95"}, indent=2) + "\n")
    print(f"Validation-selected radius: {selection}", flush=True)
    for period in ("test", "holdout"):
        result = backtest(period, risk, returns, daily, rf)
        result["selected_radius"] = selection
        (HERE / f"{period}_decision_results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
