"""Exploratory forecast-input x decision-rule study with validation-only shrinkage.

Run in order:
  .venv/bin/python src/decision_value_study.py calibrate
  .venv/bin/python src/decision_value_study.py matrix

The matrix stage reads a frozen validation choice. Original project files are
hash checked and never written. The already-inspected test period makes all
new test comparisons exploratory.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import cvxpy as cp
import numpy as np

from decision_bridge import INDUSTRIES, advance, by_date_vectors, cvar, load_rows
from dro_study import residual_bank


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "decision_value"
FROZEN = OUT / "shrinkage_choice_validation.json"
SETTING = json.loads((ROOT / "config" / "decision_diagnostic.json").read_text())
RADIUS = float(json.loads((ROOT / "config" / "controls_frozen_from_validation.json").read_text())
               ["reference_positive_dro_radius"])
CAP = float(json.loads((ROOT / "config" / "controls_frozen_from_validation.json").read_text())
            ["concentration_cap"])
BUDGET = float(json.loads((ROOT / "config" / "controls_frozen_from_validation.json").read_text())
               ["decision_time_l1_turnover_budget"])
COSTS = (0.0, 0.0005, 0.001, 0.0025)
CONFIDENCES = (0.90, 0.95)
SHRINK_GRID = (0.0, 0.25, 0.5, 0.75, 1.0)
FORECASTS = ("rolling_mean", "ridge", "random_forest", "mlp", "ml_average", "ml_shrunk")
RULES = ("equal_weight", "nominal", "zero_radius", "fixed_radius", "weight_cap", "turnover_budget")
SOLVED_RULES = ("nominal", "fixed_radius", "weight_cap", "turnover_budget")
ORIGINAL_FILES = [
    ROOT / "config" / "frozen_models.json",
    ROOT / "config" / "dro_frozen_choice.json",
    ROOT / "config" / "controls_frozen_from_validation.json",
    ROOT / "reports" / "test_forecast_metrics.json",
    ROOT / "reports" / "dro_test_comparison.json",
    ROOT / "reports" / "control_test_comparison.json",
    *[DATA / f"{name}_test_predictions.csv" for name in FORECASTS[:4]],
]


def hashes() -> dict[str, str]:
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in ORIGINAL_FILES}


class Optimizer:
    """Parameterized exact unrestricted-support W1 mean-CVaR reformulation."""

    def __init__(self, confidence: float, cost: float):
        n = int(SETTING["maximum_joint_residual_vectors"])
        self.scenarios = cp.Parameter((n, len(INDUSTRIES)))
        self.previous = cp.Parameter(len(INDUSTRIES))
        self.radius = cp.Parameter(nonneg=True)
        self.cap = cp.Parameter(nonneg=True)
        self.budget = cp.Parameter(nonneg=True)
        self.weights = cp.Variable(len(INDUSTRIES))
        threshold = cp.Variable()
        loss = -(self.scenarios @ self.weights)
        mean = cp.sum(loss) / n
        tail = threshold + cp.sum(cp.pos(loss - threshold)) / ((1 - confidence) * n)
        robust = self.radius * (1 + SETTING["risk_aversion"] / (1 - confidence)) * cp.norm2(self.weights)
        objective = mean + SETTING["risk_aversion"] * tail + robust
        objective += cost * cp.norm1(self.weights - self.previous)
        constraints = [self.weights >= 0, cp.sum(self.weights) == 1,
                       self.weights <= self.cap,
                       cp.norm1(self.weights - self.previous) <= self.budget]
        self.problem = cp.Problem(cp.Minimize(objective), constraints)
        if not self.problem.is_dpp():
            raise ValueError("Parameterized decision model is not DPP")

    def solve(self, scenarios: np.ndarray, previous: np.ndarray, rule: str) -> np.ndarray:
        self.scenarios.value = scenarios
        self.previous.value = previous
        self.radius.value = RADIUS if rule == "fixed_radius" else 0.0
        self.cap.value = CAP if rule == "weight_cap" else 1.0
        self.budget.value = BUDGET if rule == "turnover_budget" else 2.0
        self.problem.solve(solver=cp.CLARABEL, warm_start=True)
        if self.problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            raise ValueError(f"Solver status {self.problem.status} for {rule}")
        result = np.maximum(np.asarray(self.weights.value, dtype=float), 0.0)
        result /= result.sum()
        if not np.isfinite(result).all() or abs(result.sum() - 1) > 1e-8:
            raise ValueError("Invalid portfolio weights")
        return result


def read_forecasts(split: str, shrink: float | None = None) -> dict[str, dict[str, dict]]:
    base = {name: by_date_vectors(load_rows(DATA / f"{name}_{split}_predictions.csv"))
            for name in FORECASTS[:4]}
    days = sorted(base["rolling_mean"])
    if any(sorted(base[name]) != days for name in FORECASTS[:4]):
        raise ValueError("Forecast date grids differ")
    for name in FORECASTS[1:4]:
        for day in days:
            if any(base[name][day][industry]["exit_date"] !=
                   base["rolling_mean"][day][industry]["exit_date"]
                   for industry in INDUSTRIES):
                raise ValueError("Forecast exits differ")
    avg: dict[str, dict] = {}
    shrunk: dict[str, dict] = {}
    for day in days:
        avg[day], shrunk[day] = {}, {}
        for industry in INDUSTRIES:
            reference = base["rolling_mean"][day][industry]
            pure_ml = sum(float(base[name][day][industry]["predicted_return_5d"])
                          for name in FORECASTS[1:4]) / 3
            avg[day][industry] = dict(reference, predicted_return_5d=pure_ml)
            if shrink is not None:
                combined = (1 - shrink) * float(reference["predicted_return_5d"]) + shrink * pure_ml
                shrunk[day][industry] = dict(reference, predicted_return_5d=combined)
    base["ml_average"] = avg
    if shrink is not None:
        base["ml_shrunk"] = shrunk
    return base


def dates_and_scenarios(split: str, forecast: dict[str, dict[str, dict]]) -> tuple[list[str], list[np.ndarray]]:
    reference = forecast["rolling_mean"]
    if split == "validation":
        first = json.loads((ROOT / "reports" / "dro_validation_calibration.json").read_text())
        decisions = [day for day in sorted(reference) if day >= first["first_calibration_decision"]][::5]
        bank = residual_bank(reference)
    else:
        decisions = sorted(reference)[::5]
        previous = by_date_vectors(load_rows(DATA / "rolling_mean_validation_predictions.csv"))
        bank = residual_bank({**previous, **reference})
    for earlier, later in zip(decisions, decisions[1:]):
        if reference[earlier][INDUSTRIES[0]]["exit_date"] != reference[later][INDUSTRIES[0]]["execution_date"]:
            raise ValueError("Holding grid is not contiguous")
    scenarios = []
    cursor = 0
    available = []
    for day in decisions:
        while cursor < len(bank) and bank[cursor][0] <= day:
            available.append(bank[cursor][2]); cursor += 1
        if len(available) < SETTING["maximum_joint_residual_vectors"]:
            raise ValueError(f"Insufficient completed residuals at {day}")
        scenarios.append(np.asarray(available[-SETTING["maximum_joint_residual_vectors"]:]))
    return decisions, scenarios


def metric(blocks: np.ndarray, excess: np.ndarray, turnovers: np.ndarray,
           wealth_path: list[float], confidence: float) -> dict:
    losses = (-blocks).tolist()
    tail = cvar(losses, confidence)
    peak, drawdown = 1.0, 0.0
    for wealth in wealth_path:
        peak = max(peak, wealth)
        drawdown = min(drawdown, wealth / peak - 1)
    std = float(np.std(excess, ddof=1)) if len(excess) > 1 else 0.0
    return {"net_wealth": float(wealth_path[-1]),
            "excess_return_sharpe_annualized": float(np.mean(excess) / std * math.sqrt(252 / 5)) if std else None,
            "realized_cvar_loss": tail, "maximum_drawdown": drawdown,
            "mean_l1_turnover": float(np.mean(turnovers)),
            "mean_net_five_day_return": float(np.mean(blocks)),
            "mean_minus_lambda_cvar_utility": float(np.mean(blocks) - SETTING["risk_aversion"] * tail),
            "holdings": len(blocks)}


def run(split: str, forecast: dict[str, dict[str, dict]], cost: float,
        confidence: float, rules: tuple[str, ...] = RULES,
        forecast_names: tuple[str, ...] = FORECASTS,
        save_rows: bool = True) -> tuple[dict, list[dict]]:
    decisions, residuals = dates_and_scenarios(split, forecast)
    daily = load_rows(DATA / "industry_returns_daily.csv")
    trading_dates = [row["date"] for row in daily]
    date_index = {day: index for index, day in enumerate(trading_dates)}
    daily_returns = np.asarray([[float(row[industry]) for industry in INDUSTRIES] for row in daily])
    first_entry = forecast["rolling_mean"][decisions[0]][INDUSTRIES[0]]["execution_date"]
    first_index = date_index[first_entry]
    equal = np.full(len(INDUSTRIES), 1 / len(INDUSTRIES))
    names = [(name, rule) for name in forecast_names for rule in rules]
    states = {(name, rule): {"weights": equal.copy(), "wealth": 1.0,
                            "index": first_index, "daily_wealth": [(first_entry, 1.0)],
                            "blocks": [], "excess": [], "turnovers": []}
              for name, rule in names if rule != "zero_radius"}
    solver = Optimizer(confidence, cost)
    rows = []
    for number, day in enumerate(decisions):
        ref = forecast["rolling_mean"][day][INDUSTRIES[0]]
        entry, exit_day = ref["execution_date"], ref["exit_date"]
        decision_idx, entry_idx, exit_idx = (date_index[x] for x in (day, entry, exit_day))
        if entry_idx != decision_idx + 1 or exit_idx != entry_idx + 5:
            raise ValueError(f"Bad execution timing at {day}")
        actual = np.asarray([float(forecast["rolling_mean"][day][i]["actual_return_5d"])
                             for i in INDUSTRIES])
        risk_free = float(np.prod([1 + float(daily[j]["RF"])
                                   for j in range(entry_idx + 1, exit_idx + 1)]) - 1)
        for name in forecast_names:
            mu = np.asarray([float(forecast[name][day][i]["predicted_return_5d"])
                             for i in INDUSTRIES])
            scenario = mu + residuals[number]
            for rule in rules:
                if rule == "zero_radius":
                    continue
                state = states[name, rule]
                if number:
                    advance(state, decision_idx, trading_dates, daily_returns)
                if rule == "equal_weight":
                    target = equal.copy()
                else:
                    target = solver.solve(scenario, state["weights"], rule)
                if number:
                    advance(state, entry_idx, trading_dates, daily_returns)
                elif state["index"] != entry_idx:
                    raise ValueError("Initial state misaligned")
                turnover = float(np.sum(np.abs(target - state["weights"])))
                charged = cost * turnover
                state["wealth"] *= 1 - charged
                state["daily_wealth"][-1] = (entry, state["wealth"])
                state["weights"] = target
                gross = float(np.dot(target, actual))
                net = (1 - charged) * (1 + gross) - 1
                state["blocks"].append(net)
                state["excess"].append(net - risk_free)
                state["turnovers"].append(turnover)
                if save_rows:
                    rows.append({"decision_date": day, "execution_date": entry,
                                 "exit_date": exit_day, "forecast": name, "rule": rule,
                                 "cost": cost, "confidence": confidence, "net_return": net,
                                 "gross_return": gross, "risk_free": risk_free,
                                 "turnover": turnover,
                                 **{f"weight_{industry}": float(target[i]) for i, industry in enumerate(INDUSTRIES)}})
        if number % 100 == 0:
            print(f"{split} cost={cost} cvar={confidence}: decision {number + 1}/{len(decisions)}", flush=True)
    final_index = date_index[forecast["rolling_mean"][decisions[-1]][INDUSTRIES[0]]["exit_date"]]
    summary = {}
    for key, state in states.items():
        advance(state, final_index, trading_dates, daily_returns)
        summary[key] = metric(np.asarray(state["blocks"]), np.asarray(state["excess"]),
                              np.asarray(state["turnovers"]),
                              [wealth for _, wealth in state["daily_wealth"]], confidence)
        if abs(state["wealth"] - np.prod(1 + np.asarray(state["blocks"]))) > 1e-6:
            raise ValueError(f"Wealth arithmetic mismatch for {key}")
    for name in forecast_names:
        summary[name, "zero_radius"] = dict(summary[name, "nominal"])
    return ({f"{name}|{rule}": value for (name, rule), value in summary.items()}, rows)


def calibrate() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if FROZEN.exists():
        raise FileExistsError("Shrinkage is already frozen")
    original = hashes()
    candidates = {}
    for shrink in SHRINK_GRID:
        forecasts = read_forecasts("validation", shrink)
        result, _ = run("validation", forecasts, 0.001, 0.95,
                        rules=("nominal",), forecast_names=("ml_shrunk",), save_rows=False)
        candidates[str(shrink)] = result["ml_shrunk|nominal"]
    selected = max(SHRINK_GRID, key=lambda value: (
        candidates[str(value)]["mean_minus_lambda_cvar_utility"], -value))
    choice = {"pure_ml_definition": "equal arithmetic average of Ridge, forest, and MLP forecasts",
              "combined_forecast": "(1-shrinkage_weight)*rolling_mean + shrinkage_weight*pure_ml",
              "candidate_weights": list(SHRINK_GRID),
              "selection_period": "2012-2014, 150 nonoverlapping validation holdings",
              "selection_policy": "nominal mean-CVaR, cost=0.001, confidence=0.95, risk_aversion=0.5",
              "selection_metric": "realized mean net five-day return minus 0.5 times realized CVaR_0.95 loss",
              "candidate_metrics": candidates, "selected_shrinkage_weight": selected,
              "original_files_sha256": original,
              "caution": "Component model configurations were selected on 2010-2014 validation; shrinkage selection reuses validation outcomes and is exploratory."}
    FROZEN.write_text(json.dumps(choice, indent=2) + "\n")
    if hashes() != original:
        raise ValueError("Original files changed")
    print(f"Frozen shrinkage weight on ML average: {selected}")


def matrix() -> None:
    if not FROZEN.exists():
        raise FileNotFoundError("Run calibrate first")
    choice = json.loads(FROZEN.read_text())
    if hashes() != choice["original_files_sha256"]:
        raise ValueError("Original frozen files changed since shrinkage selection")
    shrink = float(choice["selected_shrinkage_weight"])
    metrics = {}
    destination = OUT / "decision_rows.csv"
    if destination.exists():
        raise FileExistsError(f"Matrix rows already exist: {destination}")
    for split in ("validation", "test"):
        forecasts = read_forecasts(split, shrink)
        for confidence in CONFIDENCES:
            for cost in COSTS:
                simulated_inputs = FORECASTS[:-1] if shrink == 0.0 else FORECASTS
                result, rows = run(split, forecasts, cost, confidence,
                                   forecast_names=simulated_inputs)
                if shrink == 0.0:
                    # The validation-selected combination is exactly the
                    # rolling mean. Copy its policy paths without extra solves.
                    for rule in RULES:
                        result[f"ml_shrunk|{rule}"] = dict(result[f"rolling_mean|{rule}"])
                    rows.extend(dict(row, forecast="ml_shrunk") for row in list(rows)
                                if row["forecast"] == "rolling_mean")
                metrics[f"{split}|{confidence}|{cost}"] = result
                with destination.open("a" if destination.exists() else "w", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                    if handle.tell() == 0:
                        writer.writeheader()
                    writer.writerows(rows)
                print(f"Completed matrix cell {split} {confidence} {cost}", flush=True)
    (OUT / "matrix_metrics.json").write_text(json.dumps({
        "scope": "All new test rows exploratory; original main analysis unchanged",
        "shrinkage_choice": shrink,
        "forecast_inputs": list(FORECASTS), "rules": list(RULES),
        "costs": list(COSTS), "confidences": list(CONFIDENCES),
        "metrics": metrics}, indent=2) + "\n")
    if hashes() != choice["original_files_sha256"]:
        raise ValueError("Original frozen files changed during matrix run")
    print("Matrix complete; original frozen files unchanged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("calibrate", "matrix"))
    args = parser.parse_args()
    if args.stage == "calibrate":
        calibrate()
    else:
        matrix()
