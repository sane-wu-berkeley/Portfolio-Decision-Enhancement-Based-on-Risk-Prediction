"""Compare matched nominal mean-CVaR portfolio decisions from frozen test forecasts.

Run: .venv/bin/python src/decision_bridge.py
This is a nominal, fixed-parameter diagnostic. It is not the final DRO study.
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import cvxpy as cp
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
CONFIG = json.loads((ROOT / "config" / "decision_diagnostic.json").read_text())
OUTPUT = DATA / "nominal_decision_bridge.csv"
REPORT = ROOT / "reports" / "nominal_decision_bridge_metrics.json"
INDUSTRIES = ("NoDur", "Durbl", "Manuf", "Enrgy", "HiTec", "Telcm", "Shops", "Hlth", "Utils", "Other")
MODELS = ("rolling_mean", "ridge", "random_forest", "mlp")


def load_rows(path: Path) -> list[dict]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def by_date_vectors(rows: list[dict]) -> dict[str, dict]:
    grouped: dict[str, dict] = defaultdict(dict)
    for row in rows:
        grouped[row["decision_date"]][row["industry"]] = row
    if any(set(items) != set(INDUSTRIES) for items in grouped.values()):
        raise ValueError("A decision date lacks a complete ten-industry vector")
    return dict(grouped)


def cvar(losses: list[float], confidence: float) -> float:
    if not losses:
        raise ValueError("Empty loss series")
    tail_count = max(1, math.ceil((1 - confidence) * len(losses)))
    return sum(sorted(losses, reverse=True)[:tail_count]) / tail_count


class Optimizer:
    def __init__(self, n_scenarios: int, risk_aversion: float, confidence: float, cost: float):
        self.scenarios = cp.Parameter((n_scenarios, len(INDUSTRIES)))
        self.previous = cp.Parameter(len(INDUSTRIES))
        self.weights = cp.Variable(len(INDUSTRIES))
        threshold = cp.Variable()
        losses = -(self.scenarios @ self.weights)
        expected_loss = cp.sum(losses) / n_scenarios
        tail_loss = threshold + cp.sum(cp.pos(losses - threshold)) / ((1 - confidence) * n_scenarios)
        objective = expected_loss + risk_aversion * tail_loss + cost * cp.norm1(self.weights - self.previous)
        self.problem = cp.Problem(cp.Minimize(objective), [self.weights >= 0, cp.sum(self.weights) == 1])
        if not self.problem.is_dpp():
            raise ValueError("The parameterized CVaR problem is not DPP")

    def solve(self, scenarios: np.ndarray, previous: np.ndarray) -> np.ndarray:
        self.scenarios.value = scenarios
        self.previous.value = previous
        self.problem.solve(solver=cp.CLARABEL, warm_start=True)
        if self.problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            raise ValueError(f"Portfolio solver status: {self.problem.status}")
        result = np.maximum(np.asarray(self.weights.value, dtype=float), 0)
        result /= result.sum()
        if not np.isfinite(result).all() or abs(result.sum() - 1) > 1e-9:
            raise ValueError("Invalid portfolio weights")
        return result


def advance(state: dict, to_index: int, dates: list[str], returns: np.ndarray) -> None:
    """Mark a buy-and-hold portfolio through each close, then drift its weights."""
    for index in range(state["index"] + 1, to_index + 1):
        industry_growth = 1 + returns[index]
        portfolio_growth = float(np.dot(state["weights"], industry_growth))
        if portfolio_growth <= 0:
            raise ValueError("Nonpositive portfolio growth")
        state["wealth"] *= portfolio_growth
        state["weights"] = state["weights"] * industry_growth / portfolio_growth
        state["daily_wealth"].append((dates[index], state["wealth"]))
    state["index"] = to_index


def main() -> None:
    daily = load_rows(DATA / "industry_returns_daily.csv")
    daily_dates = [row["date"] for row in daily]
    date_index = {day: i for i, day in enumerate(daily_dates)}
    daily_returns = np.array([[float(row[name]) for name in INDUSTRIES] for row in daily])
    forecast_rows = {name: by_date_vectors(load_rows(DATA / f"{name}_test_predictions.csv")) for name in MODELS}
    validation_baseline = by_date_vectors(load_rows(DATA / "rolling_mean_validation_predictions.csv"))
    test_baseline = forecast_rows["rolling_mean"]
    all_dates = sorted(test_baseline)
    if any(sorted(forecast_rows[name]) != all_dates for name in MODELS):
        raise ValueError("Model test dates differ")
    decisions = all_dates[::5]
    for earlier, later in zip(decisions, decisions[1:]):
        earlier_exit = test_baseline[earlier][INDUSTRIES[0]]["exit_date"]
        later_entry = test_baseline[later][INDUSTRIES[0]]["execution_date"]
        if earlier_exit != later_entry:
            raise ValueError(f"Selected five-day holdings are not contiguous: {earlier}, {later}")
    first_entry = test_baseline[decisions[0]][INDUSTRIES[0]]["execution_date"]
    first_entry_index = date_index[first_entry]

    # Whole residual vectors retain observed cross-industry dependence. A test
    # residual enters only after its five-day outcome has exited.
    residual_bank = []
    for source in (validation_baseline, test_baseline):
        for day, items in source.items():
            exits = {row["exit_date"] for row in items.values()}
            if len(exits) != 1:
                raise ValueError(f"Residual vector has differing exit dates: {day}")
            residual_bank.append((next(iter(exits)), day, np.array([
                float(items[name]["actual_return_5d"]) - float(items[name]["predicted_return_5d"])
                for name in INDUSTRIES
            ])))
    residual_bank.sort(key=lambda item: (item[0], item[1]))

    max_scenarios = int(CONFIG["maximum_joint_residual_vectors"])
    optimizer = Optimizer(max_scenarios, CONFIG["risk_aversion"], CONFIG["cvar_confidence"],
                          CONFIG["transaction_cost_per_absolute_weight_traded"])
    equal = np.ones(len(INDUSTRIES)) / len(INDUSTRIES)
    policy_names = ("equal_weight", *MODELS)
    states = {
        name: {"weights": equal.copy(), "wealth": 1.0, "index": first_entry_index,
               "daily_wealth": [(first_entry, 1.0)], "block_returns": [],
               "block_excess_returns": [], "turnovers": [], "costs": []}
        for name in policy_names
    }
    output_rows = []
    controlled_differences: dict[str, list[float]] = {name: [] for name in MODELS if name != "rolling_mean"}
    forecast_differences: dict[str, list[float]] = {name: [] for name in MODELS if name != "rolling_mean"}
    for number, day in enumerate(decisions):
        eligible_residuals = [vector for exit_day, _, vector in residual_bank if exit_day <= day]
        if len(eligible_residuals) < max_scenarios:
            raise ValueError(f"Only {len(eligible_residuals)} completed residual vectors at {day}")
        common_residuals = np.array(eligible_residuals[-max_scenarios:])
        entry = test_baseline[day][INDUSTRIES[0]]["execution_date"]
        exit_day = test_baseline[day][INDUSTRIES[0]]["exit_date"]
        entry_index = date_index[entry]
        decision_index = date_index[day]
        exit_index = date_index[exit_day]
        if entry_index != decision_index + 1 or exit_index != entry_index + 5:
            raise ValueError(f"Incorrect execution or five-day holding dates at {day}")
        actual = np.array([float(test_baseline[day][name]["actual_return_5d"]) for name in INDUSTRIES])
        rf_5d = float(np.prod([1 + float(daily[j]["RF"]) for j in range(entry_index + 1, exit_index + 1)]) - 1)

        # Fixed equal prior holdings and common residuals isolate the change in
        # weights caused by the model's forecast vector.
        controlled = {}
        forecast_vectors = {}
        for name in MODELS:
            mu = np.array([float(forecast_rows[name][day][industry]["predicted_return_5d"])
                           for industry in INDUSTRIES])
            forecast_vectors[name] = mu
            controlled[name] = optimizer.solve(mu + common_residuals, equal)
        controlled["equal_weight"] = equal.copy()
        for name in controlled_differences:
            controlled_differences[name].append(float(np.sum(np.abs(controlled[name] - controlled["rolling_mean"]))))
            forecast_differences[name].append(float(np.linalg.norm(forecast_vectors[name] - forecast_vectors["rolling_mean"])))

        for name in policy_names:
            state = states[name]
            if number:
                advance(state, decision_index, daily_dates, daily_returns)
            if name == "equal_weight":
                target = equal.copy()
            else:
                mu = np.array([float(forecast_rows[name][day][industry]["predicted_return_5d"])
                               for industry in INDUSTRIES])
                target = optimizer.solve(mu + common_residuals, state["weights"])
            if number:
                advance(state, entry_index, daily_dates, daily_returns)
            elif state["index"] != entry_index:
                raise ValueError("First entry state is not initialized at its close")
            turnover = float(np.sum(np.abs(target - state["weights"])))
            cost_rate = CONFIG["transaction_cost_per_absolute_weight_traded"] * turnover
            state["wealth"] *= 1 - cost_rate
            state["weights"] = target
            state["daily_wealth"][-1] = (entry, state["wealth"])
            gross_block = float(np.dot(target, actual))
            net_block = (1 - cost_rate) * (1 + gross_block) - 1
            state["block_returns"].append(net_block)
            state["block_excess_returns"].append(net_block - rf_5d)
            state["turnovers"].append(turnover)
            state["costs"].append(cost_rate)
            output_rows.append({
                "decision_date": day,
                "execution_date": entry,
                "exit_date": exit_day,
                "policy": name,
                "joint_residual_scenarios": len(common_residuals),
                "turnover_l1": turnover,
                "cost_fraction": cost_rate,
                "gross_five_day_return": gross_block,
                "net_five_day_return": net_block,
                "risk_free_five_day_return": rf_5d,
                "controlled_forecast_l2_difference_vs_rolling_mean": (
                    forecast_differences[name][-1] if name in forecast_differences else 0.0
                ),
                "controlled_weight_l1_difference_vs_rolling_mean": (
                    controlled_differences[name][-1] if name in controlled_differences else 0.0
                ),
                **{f"weight_{industry}": float(target[j]) for j, industry in enumerate(INDUSTRIES)},
                **({f"controlled_weight_{industry}": float(controlled[name][j])
                    for j, industry in enumerate(INDUSTRIES)} if name in controlled else {}),
            })
        if number % 100 == 0:
            print(f"Solved decision {number + 1}/{len(decisions)} at {day}", flush=True)
    final_exit_index = date_index[test_baseline[decisions[-1]][INDUSTRIES[0]]["exit_date"]]
    for state in states.values():
        advance(state, final_exit_index, daily_dates, daily_returns)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)
    elapsed_trading_days = final_exit_index - first_entry_index
    results = {}
    for name, state in states.items():
        blocks = state["block_returns"]
        excess = state["block_excess_returns"]
        wealths = [1.0] + [value for _, value in state["daily_wealth"]]
        peak = -math.inf
        drawdowns = []
        for wealth in wealths:
            peak = max(peak, wealth)
            drawdowns.append(wealth / peak - 1)
        excess_std = float(np.std(excess, ddof=1))
        tail_loss = cvar([-value for value in blocks], .95)
        mean_net = float(np.mean(blocks))
        results[name] = {
            "final_wealth_per_initial_dollar": state["wealth"],
            "annualized_growth_over_evaluated_trading_days": state["wealth"] ** (252 / elapsed_trading_days) - 1,
            "mean_net_five_day_return": mean_net,
            "five_day_excess_sharpe_annualized": float(np.mean(excess) / excess_std * math.sqrt(252 / 5)) if excess_std else None,
            "realized_cvar_95_five_day_loss": tail_loss,
            "realized_mean_minus_lambda_cvar_95": mean_net - CONFIG["risk_aversion"] * tail_loss,
            "max_daily_close_drawdown": min(drawdowns),
            "mean_l1_turnover_per_rebalance": float(np.mean(state["turnovers"])),
            "total_l1_turnover": sum(state["turnovers"]),
            "total_assumed_cost_fractions": sum(state["costs"]),
        }
    report = {
        "scope": "Matched, fixed-parameter nominal mean-CVaR decision diagnostic; no DRO radii or validation-calibrated portfolio parameter search",
        "settings": CONFIG,
        "decision_count": len(decisions),
        "first_decision_date": decisions[0],
        "first_execution_date": first_entry,
        "last_decision_date": decisions[-1],
        "last_exit_date": daily_dates[final_exit_index],
        "evaluated_trading_returns": elapsed_trading_days,
        "scenario_rule": "For each decision, current model forecast vector plus the same latest 500 completed rolling-mean out-of-sample residual vectors; no future exits",
        "controlled_equal_start_l1_weight_difference_vs_rolling_mean": {
            name: {"mean": float(np.mean(values)), "median": float(np.median(values))}
            for name, values in controlled_differences.items()
        },
        "controlled_forecast_l2_difference_vs_rolling_mean": {
            name: {"mean": float(np.mean(values)), "median": float(np.median(values))}
            for name, values in forecast_differences.items()
        },
        "policy_results": results,
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"decision_count": report["decision_count"],
                      "controlled_weight_differences": report["controlled_equal_start_l1_weight_difference_vs_rolling_mean"],
                      "policy_results": results}, indent=2))


if __name__ == "__main__":
    main()
