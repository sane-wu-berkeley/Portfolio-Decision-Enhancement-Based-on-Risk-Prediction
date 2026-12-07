"""Match simple portfolio controls on validation and compare on frozen test dates.

Run in order:
  .venv/bin/python src/control_study.py calibrate
  .venv/bin/python src/control_study.py test
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import cvxpy as cp
import numpy as np

from decision_bridge import INDUSTRIES, MODELS, advance, by_date_vectors, cvar, load_rows
from dro_study import residual_bank, simulate as simulate_dro


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
PLAN = json.loads((ROOT / "config" / "control_plan.json").read_text())
SETTING = json.loads((ROOT / "config" / "decision_diagnostic.json").read_text())
CALIBRATION = json.loads((ROOT / "reports" / "dro_validation_calibration.json").read_text())
FROZEN = ROOT / "config" / "controls_frozen_from_validation.json"
CAL_REPORT = ROOT / "reports" / "control_validation_matching.json"
TEST_REPORT = ROOT / "reports" / "control_test_comparison.json"
TEST_ROWS = DATA / "control_test_decisions.csv"


class ControlOptimizer:
    def __init__(self):
        n = int(SETTING["maximum_joint_residual_vectors"])
        self.scenarios = cp.Parameter((n, len(INDUSTRIES)))
        self.previous = cp.Parameter(len(INDUSTRIES))
        self.cap = cp.Parameter(nonneg=True)
        self.budget = cp.Parameter(nonneg=True)
        self.weights = cp.Variable(len(INDUSTRIES))
        threshold = cp.Variable()
        loss = -(self.scenarios @ self.weights)
        tail = threshold + cp.sum(cp.pos(loss - threshold)) / ((1 - SETTING["cvar_confidence"]) * n)
        objective = cp.sum(loss) / n + SETTING["risk_aversion"] * tail
        objective += SETTING["transaction_cost_per_absolute_weight_traded"] * cp.norm1(self.weights - self.previous)
        constraints = [self.weights >= 0, cp.sum(self.weights) == 1,
                       self.weights <= self.cap, cp.norm1(self.weights - self.previous) <= self.budget]
        self.problem = cp.Problem(cp.Minimize(objective), constraints)
        if not self.problem.is_dpp():
            raise ValueError("Control optimizer is not DPP")

    def solve(self, scenarios: np.ndarray, previous: np.ndarray, cap: float, budget: float) -> np.ndarray:
        self.scenarios.value = scenarios
        self.previous.value = previous
        self.cap.value = cap
        self.budget.value = budget
        self.problem.solve(solver=cp.CLARABEL, warm_start=True)
        if self.problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            raise ValueError(f"Control solver status: {self.problem.status}")
        answer = np.maximum(np.asarray(self.weights.value, dtype=float), 0)
        answer /= answer.sum()
        if np.max(answer) > cap + 1e-5 or np.sum(np.abs(answer - previous)) > budget + 1e-5:
            raise ValueError("Control constraint violated")
        return answer


def simulate_controls(
    decisions: list[str],
    forecasts: dict[str, dict[str, dict]],
    residuals: list[tuple[str, str, np.ndarray]],
    policies: dict[str, tuple[str, float, float]],
) -> tuple[dict, list[dict]]:
    daily = load_rows(DATA / "industry_returns_daily.csv")
    dates = [row["date"] for row in daily]
    index = {day: i for i, day in enumerate(dates)}
    returns = np.array([[float(row[industry]) for industry in INDUSTRIES] for row in daily])
    reference = forecasts[next(iter(forecasts))]
    for earlier, later in zip(decisions, decisions[1:]):
        if reference[earlier][INDUSTRIES[0]]["exit_date"] != reference[later][INDUSTRIES[0]]["execution_date"]:
            raise ValueError("Decision grid has overlapping or gapped holdings")
    first_entry = reference[decisions[0]][INDUSTRIES[0]]["execution_date"]
    first_index = index[first_entry]
    equal = np.ones(len(INDUSTRIES)) / len(INDUSTRIES)
    states = {name: {"weights": equal.copy(), "wealth": 1.0, "index": first_index,
                     "daily_wealth": [(first_entry, 1.0)], "block_returns": [],
                     "turnovers": [], "concentrations": []}
              for name in policies}
    solver = ControlOptimizer()
    pointer = 0
    available: list[np.ndarray] = []
    output = []
    for number, day in enumerate(decisions):
        while pointer < len(residuals) and residuals[pointer][0] <= day:
            available.append(residuals[pointer][2]); pointer += 1
        if len(available) < SETTING["maximum_joint_residual_vectors"]:
            raise ValueError(f"Insufficient completed residuals at {day}")
        common = np.array(available[-SETTING["maximum_joint_residual_vectors"]:])
        entry = reference[day][INDUSTRIES[0]]["execution_date"]
        exit_day = reference[day][INDUSTRIES[0]]["exit_date"]
        decision_index, entry_index, exit_index = [index[x] for x in (day, entry, exit_day)]
        if entry_index != decision_index + 1 or exit_index != entry_index + 5:
            raise ValueError(f"Five-day target misaligned at {day}")
        actual = np.array([float(reference[day][industry]["actual_return_5d"]) for industry in INDUSTRIES])
        for name, (model, cap, budget) in policies.items():
            state = states[name]
            if number:
                advance(state, decision_index, dates, returns)
            mu = np.array([float(forecasts[model][day][industry]["predicted_return_5d"])
                           for industry in INDUSTRIES])
            target = solver.solve(mu + common, state["weights"], cap, budget)
            if number:
                advance(state, entry_index, dates, returns)
            turnover = float(np.sum(np.abs(target - state["weights"])))
            cost = SETTING["transaction_cost_per_absolute_weight_traded"] * turnover
            state["wealth"] *= 1 - cost
            state["weights"] = target
            state["daily_wealth"][-1] = (entry, state["wealth"])
            gross = float(np.dot(target, actual))
            net = (1 - cost) * (1 + gross) - 1
            concentration = float(np.sum(target * target))
            state["block_returns"].append(net)
            state["turnovers"].append(turnover)
            state["concentrations"].append(concentration)
            output.append({"decision_date": day, "execution_date": entry, "exit_date": exit_day,
                           "policy": name, "predictor": model, "cap": cap, "decision_time_turnover_budget": budget,
                           "turnover_l1": turnover, "cost_fraction": cost, "concentration_hhi": concentration,
                           "gross_five_day_return": gross, "net_five_day_return": net,
                           **{f"weight_{industry}": float(target[j]) for j, industry in enumerate(INDUSTRIES)}})
        if number % 100 == 0:
            print(f"Evaluated control decision {number + 1}/{len(decisions)}: {day}", flush=True)
    final_exit = reference[decisions[-1]][INDUSTRIES[0]]["exit_date"]
    for state in states.values():
        advance(state, index[final_exit], dates, returns)
    results = {}
    for name, state in states.items():
        blocks = state["block_returns"]
        tail = cvar([-x for x in blocks], SETTING["cvar_confidence"])
        mean_net = float(np.mean(blocks))
        results[name] = {"final_wealth_per_initial_dollar": state["wealth"],
                         "mean_net_five_day_return": mean_net,
                         "realized_cvar_95_five_day_loss": tail,
                         "realized_mean_minus_lambda_cvar_95": mean_net - SETTING["risk_aversion"] * tail,
                         "mean_l1_turnover_per_rebalance": float(np.mean(state["turnovers"])),
                         "mean_concentration_hhi": float(np.mean(state["concentrations"]))}
    return {"decision_count": len(decisions), "first_execution_date": first_entry,
            "last_exit_date": final_exit, "results": results}, output


def calibrate() -> None:
    if FROZEN.exists():
        raise FileExistsError(f"Controls already frozen: {FROZEN}")
    validation = by_date_vectors(load_rows(DATA / "rolling_mean_validation_predictions.csv"))
    dates = [day for day in sorted(validation) if day >= CALIBRATION["first_calibration_decision"]][::5]
    residuals = residual_bank(validation)
    radius = float(CALIBRATION["candidate_results"][PLAN["reference_positive_radius_grid_index"]]["radius"])
    reference, ref_rows = simulate_dro(dates, {"rolling_mean": validation}, residuals,
                                       {"reference_dro": ("rolling_mean", "fixed", radius)}, save_rows=True)
    target_concentration = float(np.mean([sum(float(row[f"weight_{industry}"]) ** 2 for industry in INDUSTRIES)
                                          for row in ref_rows]))
    target_turnover = float(np.mean([float(row["turnover_l1"]) for row in ref_rows]))
    policies = {f"cap_{index}": ("rolling_mean", value, 2.0)
                for index, value in enumerate(PLAN["concentration_cap_candidates"])}
    policies.update({f"budget_{index}": ("rolling_mean", 1.0, value)
                     for index, value in enumerate(PLAN["decision_time_l1_turnover_budget_candidates"])})
    controls, _ = simulate_controls(dates, {"rolling_mean": validation}, residuals, policies)
    cap_index = min(range(len(PLAN["concentration_cap_candidates"])), key=lambda i: (
        abs(controls["results"][f"cap_{i}"]["mean_concentration_hhi"] - target_concentration),
        -PLAN["concentration_cap_candidates"][i]
    ))
    budget_index = min(range(len(PLAN["decision_time_l1_turnover_budget_candidates"])), key=lambda i: (
        abs(controls["results"][f"budget_{i}"]["mean_l1_turnover_per_rebalance"] - target_turnover),
        -PLAN["decision_time_l1_turnover_budget_candidates"][i]
    ))
    report = {"scope": "Validation-only mechanism strength matching",
              "plan": PLAN, "reference_radius": radius,
              "reference_validation_result": reference,
              "target_concentration_hhi": target_concentration,
              "target_mean_l1_turnover": target_turnover,
              "candidate_control_results": controls,
              "selected_cap_index": cap_index, "selected_turnover_budget_index": budget_index}
    CAL_REPORT.write_text(json.dumps(report, indent=2) + "\n")
    frozen = {"concentration_cap": PLAN["concentration_cap_candidates"][cap_index],
              "decision_time_l1_turnover_budget": PLAN["decision_time_l1_turnover_budget_candidates"][budget_index],
              "matching_source": "2012-2014 rolling-mean validation; no test data used for control strength",
              "reference_positive_dro_radius": radius,
              "reference_radius_grid_index": PLAN["reference_positive_radius_grid_index"],
              "calibration_report": str(CAL_REPORT.relative_to(ROOT))}
    FROZEN.write_text(json.dumps(frozen, indent=2) + "\n")
    print(json.dumps({"target_concentration_hhi": target_concentration,
                      "target_mean_l1_turnover": target_turnover,
                      "selected": frozen,
                      "selected_cap_validation_result": controls["results"][f"cap_{cap_index}"],
                      "selected_budget_validation_result": controls["results"][f"budget_{budget_index}"]}, indent=2))


def test() -> None:
    if not FROZEN.exists():
        raise FileNotFoundError("Run validation matching first")
    frozen = json.loads(FROZEN.read_text())
    forecasts = {model: by_date_vectors(load_rows(DATA / f"{model}_test_predictions.csv")) for model in MODELS}
    validation = by_date_vectors(load_rows(DATA / "rolling_mean_validation_predictions.csv"))
    decisions = sorted(forecasts["rolling_mean"])[::5]
    residuals = residual_bank({**validation, **forecasts["rolling_mean"]})
    policies = {}
    for model in MODELS:
        policies[f"{model}_nominal_control"] = (model, 1.0, 2.0)
        policies[f"{model}_cap_control"] = (model, float(frozen["concentration_cap"]), 2.0)
        policies[f"{model}_turnover_control"] = (model, 1.0, float(frozen["decision_time_l1_turnover_budget"]))
    results, rows = simulate_controls(decisions, forecasts, residuals, policies)
    with TEST_ROWS.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    report = {"scope": "Exploratory test mechanism controls at unchanged scenario, risk, cost, and decision dates",
              "frozen_validation_matched_controls": frozen,
              "reference_dro_policy_name": f"{{model}}_fixed_grid_{frozen['reference_radius_grid_index']}",
              "test_results": results}
    TEST_REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"selected_controls": frozen, "test_results": results["results"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("calibrate", "test"))
    args = parser.parse_args()
    if args.stage == "calibrate":
        calibrate()
    else:
        test()
