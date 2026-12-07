"""Matched portfolio feasibility backtest using completed risk forecasts.

This is an illustrative decision check, not a validation-selected DRO policy.
The fixed positive radius is shown as a sensitivity; its value was not tuned
using the test period. The previously inspected 2015--2025 period is exploratory.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import cvxpy as cp
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INDUSTRIES = ("NoDur", "Durbl", "Manuf", "Enrgy", "HiTec", "Telcm",
              "Shops", "Hlth", "Utils", "Other")
CONFIDENCE = 0.95
COST = 0.001
RADIUS = 0.0005
SCENARIOS = 500
POLICIES = ("equal", "inverse_trailing", "inverse_ridge",
            "cvar_trailing", "cvar_ridge", "cvar_gradient_boosting",
            "cvar_mlp", "dro_ridge", "cvar_ridge_cap15")


def read_grouped(path: Path) -> dict[str, dict[str, dict]]:
    result: dict[str, dict[str, dict]] = {}
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            result.setdefault(row["decision_date"], {})[row["industry"]] = row
    if any(set(row) != set(INDUSTRIES) for row in result.values()):
        raise ValueError(f"Incomplete ten-industry date in {path}")
    return result


def vec(rows: dict[str, dict], key: str) -> np.ndarray:
    return np.array([float(rows[name][key]) for name in INDUSTRIES], dtype=float)


def tail_mean(losses: list[float], confidence: float = CONFIDENCE) -> float:
    count = max(1, math.ceil((1 - confidence) * len(losses)))
    return float(np.mean(sorted(losses, reverse=True)[:count]))


class Optimizer:
    def __init__(self, cap: float | None = None):
        self.scenarios = cp.Parameter((SCENARIOS, len(INDUSTRIES)))
        self.previous = cp.Parameter(len(INDUSTRIES))
        self.radius = cp.Parameter(nonneg=True)
        self.weights = cp.Variable(len(INDUSTRIES))
        threshold = cp.Variable()
        losses = -(self.scenarios @ self.weights)
        cvar = threshold + cp.sum(cp.pos(losses - threshold)) / ((1 - CONFIDENCE) * SCENARIOS)
        # Exact unrestricted-support Euclidean W1 penalty for this CVaR loss.
        objective = cvar + self.radius / (1 - CONFIDENCE) * cp.norm2(self.weights)
        objective += COST * cp.norm1(self.weights - self.previous)
        constraints = [self.weights >= 0, cp.sum(self.weights) == 1]
        if cap is not None:
            constraints.append(self.weights <= cap)
        self.problem = cp.Problem(cp.Minimize(objective), constraints)
        if not self.problem.is_dpp():
            raise ValueError("Optimizer is not DPP")

    def solve(self, scenarios: np.ndarray, previous: np.ndarray, radius: float) -> np.ndarray:
        self.scenarios.value = scenarios
        self.previous.value = previous
        self.radius.value = radius
        self.problem.solve(solver=cp.CLARABEL, warm_start=True)
        if self.problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            raise ValueError(f"Solver status: {self.problem.status}")
        weight = np.maximum(np.asarray(self.weights.value).reshape(-1), 0)
        weight /= weight.sum()
        return weight


def paired_interval(left: list[float], right: list[float], seed: int = 42) -> tuple[float, float, float]:
    difference = np.asarray(right) - np.asarray(left)
    n = len(difference)
    rng = np.random.default_rng(seed)
    samples = []
    block = 12
    for _ in range(2000):
        starts = rng.integers(0, n, size=(n + block - 1) // block)
        index = np.concatenate([np.arange(start, start + block) % n for start in starts])[:n]
        samples.append(float(np.mean(difference[index])))
    return (float(difference.mean()), *np.quantile(samples, (0.025, 0.975)).tolist())


def main(period: str) -> None:
    if period not in ("validation", "test"):
        raise ValueError("Use validation or test")
    risk = {}
    returns = {}
    for part in ("validation", "test"):
        risk.update(read_grouped(HERE / f"{part}_forecasts.csv"))
        returns.update(read_grouped(ROOT / f"data/processed/rolling_mean_{part}_predictions.csv"))
    if set(risk) != set(returns):
        raise ValueError("Risk and return dates differ")
    for day in risk:
        if any(risk[day][name]["exit_date"] != returns[day][name]["exit_date"]
               for name in INDUSTRIES):
            raise ValueError(f"Return and risk outcome timing differs at {day}")
    bank = []
    for day in risk:
        r = returns[day]
        b = risk[day]
        standardized = ((vec(r, "actual_return_5d") - vec(r, "predicted_return_5d")) /
                        np.maximum(vec(b, "trailing_5d"), 1e-6))
        bank.append((next(iter(b.values()))["exit_date"], day, standardized))
    bank.sort(key=lambda x: (x[0], x[1]))
    period_dates = sorted(day for day in risk if
                          ("2012-01-01" <= day < "2015-01-01" if period == "validation"
                           else "2015-01-01" <= day <= "2025-12-31"))
    start = next(day for day in period_dates if sum(item[0] <= day for item in bank) >= SCENARIOS)
    decisions = [day for day in period_dates if day >= start][::5]
    for first, second in zip(decisions, decisions[1:]):
        if risk[first][INDUSTRIES[0]]["exit_date"] != risk[second][INDUSTRIES[0]]["execution_date"]:
            raise ValueError("Noncontiguous five-day holdings")
    optimizer = Optimizer()
    capped = Optimizer(cap=0.15)
    equal = np.full(len(INDUSTRIES), 0.1)
    state = {name: {"weights": equal.copy(), "wealth": 1.0, "net": [],
                    "turnover": [], "path": [1.0], "weights_history": []}
             for name in POLICIES}
    output_rows = []
    position = 0
    available = []
    for number, day in enumerate(decisions):
        while position < len(bank) and bank[position][0] <= day:
            available.append(bank[position][2])
            position += 1
        if len(available) < SCENARIOS:
            raise ValueError(f"Fewer than {SCENARIOS} completed scenarios")
        shocks = np.asarray(available[-SCENARIOS:])
        mu = vec(returns[day], "predicted_return_5d")
        actual = vec(returns[day], "actual_return_5d")
        risk_now = {name: vec(risk[day], name)
                    for name in ("trailing_5d", "ridge", "gradient_boosting", "mlp")}
        for name in POLICIES:
            s = state[name]
            if name == "equal":
                target = equal.copy()
            elif name.startswith("inverse_"):
                model = name.removeprefix("inverse_")
                forecast = risk_now["trailing_5d" if model == "trailing" else model]
                target = 1 / np.maximum(forecast, 1e-6)
                target /= target.sum()
            else:
                model = ("ridge" if name in ("dro_ridge", "cvar_ridge_cap15")
                         else name.removeprefix("cvar_"))
                if model == "trailing":
                    model = "trailing_5d"
                scenarios = mu + shocks * risk_now[model]
                target = (capped if name == "cvar_ridge_cap15" else optimizer).solve(
                    scenarios, s["weights"], RADIUS if name == "dro_ridge" else 0.0)
            turnover = float(np.abs(target - s["weights"]).sum())
            cost = COST * turnover
            gross = float(target @ actual)
            net = (1 - cost) * (1 + gross) - 1
            s["wealth"] *= 1 + net
            s["path"].append(s["wealth"])
            s["net"].append(net)
            s["turnover"].append(turnover)
            s["weights_history"].append(target)
            # Buy-and-hold drift across the earned five daily returns.
            s["weights"] = target * (1 + actual) / (1 + gross)
            output_rows.append({"decision_date": day, "execution_date": risk[day][INDUSTRIES[0]]["execution_date"],
                                "exit_date": risk[day][INDUSTRIES[0]]["exit_date"],
                                "policy": name, "net_five_day_return": net,
                                "turnover_l1": turnover,
                                **{f"weight_{asset}": float(target[i]) for i, asset in enumerate(INDUSTRIES)}})
        if number % 50 == 0 or number + 1 == len(decisions):
            print(f"{period}: decision {number + 1}/{len(decisions)} at {day}", flush=True)
    results = {}
    for name, s in state.items():
        path = np.asarray(s["path"])
        drawdown = float(np.min(path / np.maximum.accumulate(path) - 1))
        results[name] = {"final_wealth": float(s["wealth"]),
                         "mean_net_5d_return": float(np.mean(s["net"])),
                         "cvar_95_net_5d_loss": tail_mean([-x for x in s["net"]]),
                         "max_block_close_drawdown": drawdown,
                         "mean_l1_turnover": float(np.mean(s["turnover"])),
                         "mean_max_weight": float(np.mean([np.max(w) for w in s["weights_history"]]))}
    intervals = {f"{name}_vs_cvar_trailing_mean_return": paired_interval(
        state["cvar_trailing"]["net"], state[name]["net"])
        for name in ("cvar_ridge", "cvar_gradient_boosting", "cvar_mlp", "dro_ridge")}
    report = {"period": period, "status": "exploratory" if period == "test" else "validation",
              "scenario_definition": "Current rolling-mean return plus 500 completed joint historical rolling-mean residual vectors divided by causal trailing volatility at their origin and multiplied by current model risk forecasts",
              "decision_count": len(decisions), "first_decision": decisions[0],
              "last_exit": risk[decisions[-1]][INDUSTRIES[0]]["exit_date"],
              "parameters": {"cvar_confidence": CONFIDENCE, "proportional_cost": COST,
                             "illustrative_dro_radius": RADIUS, "scenario_count": SCENARIOS},
              "limits": ["DRO radius is illustrative, not selected on independent validation.",
                         "2015-2025 was already inspected in the previous project.",
                         "The drawdown uses five-day block closes, not intrablock daily closes.",
                         "Historical industry returns are research constructs; execution costs are assumed."],
              "metrics": results, "paired_intervals": intervals}
    (HERE / f"{period}_decision_metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    with (HERE / f"{period}_decisions.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)
    print(json.dumps({"period": period, "decisions": len(decisions),
                      "metrics": results, "paired_intervals": intervals}, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
