"""Calibrate a fixed Wasserstein radius on validation, then compare DRO on test.

Run in order:
  .venv/bin/python src/dro_study.py calibrate
  .venv/bin/python src/dro_study.py test

The test command reads a previously frozen radius. It does not tune parameters.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import cvxpy as cp
import numpy as np

from decision_bridge import INDUSTRIES, MODELS, advance, by_date_vectors, cvar, load_rows


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
PLAN = json.loads((ROOT / "config" / "dro_validation_plan.json").read_text())
BASE_SETTING = json.loads((ROOT / "config" / "decision_diagnostic.json").read_text())
FROZEN = ROOT / "config" / "dro_frozen_choice.json"
CALIBRATION_REPORT = ROOT / "reports" / "dro_validation_calibration.json"
TEST_REPORT = ROOT / "reports" / "dro_test_comparison.json"
TEST_DECISIONS = DATA / "dro_test_decisions.csv"


class DROOptimizer:
    """Exact unrestricted-support W1 reformulation for mean plus CVaR loss.

    With Euclidean transport ground norm, the dual regularizer is
    epsilon * (1 + lambda/(1-alpha)) * ||w||_2.
    """

    def __init__(self, n_scenarios: int, risk_aversion: float, confidence: float, cost: float):
        self.scenarios = cp.Parameter((n_scenarios, len(INDUSTRIES)))
        self.previous = cp.Parameter(len(INDUSTRIES))
        self.radius = cp.Parameter(nonneg=True)
        self.weights = cp.Variable(len(INDUSTRIES))
        threshold = cp.Variable()
        losses = -(self.scenarios @ self.weights)
        empirical_mean_loss = cp.sum(losses) / n_scenarios
        empirical_cvar_loss = threshold + cp.sum(cp.pos(losses - threshold)) / ((1 - confidence) * n_scenarios)
        robust_penalty = self.radius * (1 + risk_aversion / (1 - confidence)) * cp.norm2(self.weights)
        objective = empirical_mean_loss + risk_aversion * empirical_cvar_loss + robust_penalty
        objective += cost * cp.norm1(self.weights - self.previous)
        self.problem = cp.Problem(cp.Minimize(objective), [self.weights >= 0, cp.sum(self.weights) == 1])
        if not self.problem.is_dpp():
            raise ValueError("Parameterized DRO formulation is not DPP")

    def solve(self, scenarios: np.ndarray, previous: np.ndarray, radius: float) -> np.ndarray:
        if radius < 0:
            raise ValueError("Negative Wasserstein radius")
        self.scenarios.value = scenarios
        self.previous.value = previous
        self.radius.value = radius
        self.problem.solve(solver=cp.CLARABEL, warm_start=True)
        if self.problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            raise ValueError(f"DRO solver status: {self.problem.status}")
        result = np.maximum(np.asarray(self.weights.value, dtype=float), 0)
        result /= result.sum()
        if not np.isfinite(result).all() or abs(result.sum() - 1) > 1e-9:
            raise ValueError("Invalid DRO portfolio weights")
        return result


def residual_bank(source: dict[str, dict]) -> list[tuple[str, str, np.ndarray]]:
    output = []
    for day, items in source.items():
        exits = {row["exit_date"] for row in items.values()}
        if len(exits) != 1:
            raise ValueError(f"Industry outcomes disagree on exit date: {day}")
        output.append((next(iter(exits)), day, np.array([
            float(items[industry]["actual_return_5d"]) - float(items[industry]["predicted_return_5d"])
            for industry in INDUSTRIES
        ])))
    output.sort(key=lambda item: (item[0], item[1]))
    return output


def radius_at_day(mode: str, base_radius: float, eligible_vectors: np.ndarray) -> float:
    if mode == "nominal":
        return 0.0
    if mode == "fixed":
        return base_radius
    if mode == "adaptive":
        norms = np.linalg.norm(eligible_vectors, axis=1)
        current = float(np.mean(norms[-20:]))
        reference = float(np.median(norms[-252:]))
        factor = min(2.0, max(0.5, current / max(reference, 1e-8)))
        return base_radius * factor
    raise ValueError(f"Unknown radius mode: {mode}")


def simulate(
    decision_dates: list[str],
    forecasts: dict[str, dict[str, dict]],
    residuals: list[tuple[str, str, np.ndarray]],
    policies: dict[str, tuple[str | None, str, float]],
    save_rows: bool = False,
) -> tuple[dict, list[dict]]:
    daily = load_rows(DATA / "industry_returns_daily.csv")
    trading_dates = [row["date"] for row in daily]
    date_index = {day: index for index, day in enumerate(trading_dates)}
    returns = np.array([[float(row[industry]) for industry in INDUSTRIES] for row in daily])
    n_scenarios = int(BASE_SETTING["maximum_joint_residual_vectors"])
    optimizer = DROOptimizer(n_scenarios, BASE_SETTING["risk_aversion"],
                             BASE_SETTING["cvar_confidence"],
                             BASE_SETTING["transaction_cost_per_absolute_weight_traded"])
    reference_model = next(model for model, _, _ in policies.values() if model is not None)
    reference = forecasts[reference_model]
    for earlier, later in zip(decision_dates, decision_dates[1:]):
        if reference[earlier][INDUSTRIES[0]]["exit_date"] != reference[later][INDUSTRIES[0]]["execution_date"]:
            raise ValueError(f"Five-day holdings do not meet at their execution close: {earlier}, {later}")
    first_entry = reference[decision_dates[0]][INDUSTRIES[0]]["execution_date"]
    first_entry_index = date_index[first_entry]
    equal = np.ones(len(INDUSTRIES)) / len(INDUSTRIES)
    states = {name: {"weights": equal.copy(), "wealth": 1.0, "index": first_entry_index,
                     "daily_wealth": [(first_entry, 1.0)], "block_returns": [],
                     "block_excess_returns": [], "turnovers": [], "costs": []}
              for name in policies}
    decisions_out = []
    residual_index = 0
    available: list[np.ndarray] = []
    for number, day in enumerate(decision_dates):
        while residual_index < len(residuals) and residuals[residual_index][0] <= day:
            available.append(residuals[residual_index][2])
            residual_index += 1
        if len(available) < n_scenarios:
            raise ValueError(f"Only {len(available)} completed residual vectors at {day}")
        historical = np.array(available)
        current_residuals = historical[-n_scenarios:]
        entry = reference[day][INDUSTRIES[0]]["execution_date"]
        exit_day = reference[day][INDUSTRIES[0]]["exit_date"]
        decision_index, entry_index, exit_index = (date_index[value] for value in (day, entry, exit_day))
        if entry_index != decision_index + 1 or exit_index != entry_index + 5:
            raise ValueError(f"Decision or holding date misaligned: {day}")
        actual = np.array([float(reference[day][industry]["actual_return_5d"]) for industry in INDUSTRIES])
        rf_5d = float(np.prod([1 + float(daily[index]["RF"])
                               for index in range(entry_index + 1, exit_index + 1)]) - 1)
        for name, (model, mode, base_radius) in policies.items():
            state = states[name]
            if number:
                advance(state, decision_index, trading_dates, returns)
            if model is None:
                target = equal.copy()
                radius = 0.0
            else:
                mu = np.array([float(forecasts[model][day][industry]["predicted_return_5d"])
                               for industry in INDUSTRIES])
                radius = radius_at_day(mode, base_radius, historical)
                target = optimizer.solve(mu + current_residuals, state["weights"], radius)
            if number:
                advance(state, entry_index, trading_dates, returns)
            elif state["index"] != entry_index:
                raise ValueError("Initial execution state is misaligned")
            turnover = float(np.sum(np.abs(target - state["weights"])))
            cost_rate = BASE_SETTING["transaction_cost_per_absolute_weight_traded"] * turnover
            state["wealth"] *= 1 - cost_rate
            state["weights"] = target
            state["daily_wealth"][-1] = (entry, state["wealth"])
            gross = float(np.dot(target, actual))
            net = (1 - cost_rate) * (1 + gross) - 1
            state["block_returns"].append(net)
            state["block_excess_returns"].append(net - rf_5d)
            state["turnovers"].append(turnover)
            state["costs"].append(cost_rate)
            if save_rows:
                decisions_out.append({
                    "decision_date": day, "execution_date": entry, "exit_date": exit_day,
                    "policy": name, "predictor": model or "none", "radius_mode": mode,
                    "radius": radius, "completed_residual_vectors_available": len(available),
                    "scenarios_used": n_scenarios, "turnover_l1": turnover,
                    "cost_fraction": cost_rate, "gross_five_day_return": gross,
                    "net_five_day_return": net, "risk_free_five_day_return": rf_5d,
                    **{f"weight_{industry}": float(target[j]) for j, industry in enumerate(INDUSTRIES)},
                })
        if number % 100 == 0:
            print(f"Evaluated decision {number + 1}/{len(decision_dates)}: {day}", flush=True)
    last_exit = reference[decision_dates[-1]][INDUSTRIES[0]]["exit_date"]
    last_exit_index = date_index[last_exit]
    for state in states.values():
        advance(state, last_exit_index, trading_dates, returns)
    elapsed = last_exit_index - first_entry_index
    result = {}
    for name, state in states.items():
        blocks = state["block_returns"]
        excess = state["block_excess_returns"]
        tail_loss = cvar([-value for value in blocks], BASE_SETTING["cvar_confidence"])
        peak = 1.0
        drawdown = 0.0
        for _, wealth in state["daily_wealth"]:
            peak = max(peak, wealth)
            drawdown = min(drawdown, wealth / peak - 1)
        mean_net = float(np.mean(blocks))
        excess_std = float(np.std(excess, ddof=1))
        result[name] = {
            "final_wealth_per_initial_dollar": state["wealth"],
            "annualized_growth_over_evaluated_trading_days": state["wealth"] ** (252 / elapsed) - 1,
            "mean_net_five_day_return": mean_net,
            "realized_cvar_95_five_day_loss": tail_loss,
            "realized_mean_minus_lambda_cvar_95": mean_net - BASE_SETTING["risk_aversion"] * tail_loss,
            "five_day_excess_sharpe_annualized": float(np.mean(excess) / excess_std * math.sqrt(252 / 5)) if excess_std else None,
            "max_daily_close_drawdown": drawdown,
            "mean_l1_turnover_per_rebalance": float(np.mean(state["turnovers"])),
            "total_l1_turnover": sum(state["turnovers"]),
        }
    return {"first_execution_date": first_entry, "last_exit_date": last_exit,
            "decision_count": len(decision_dates), "results": result}, decisions_out


def calibrate() -> None:
    if FROZEN.exists():
        raise FileExistsError(f"Calibration is already frozen: {FROZEN}")
    validation = by_date_vectors(load_rows(DATA / "rolling_mean_validation_predictions.csv"))
    residuals = residual_bank(validation)
    dates = sorted(validation)
    first = next(day for day in dates if day >= "2012-01-01" and
                 sum(exit_day <= day for exit_day, _, _ in residuals) >= BASE_SETTING["maximum_joint_residual_vectors"])
    decisions = [day for day in dates if day >= first][::5]
    available_first = np.array([vector for exit_day, _, vector in residuals if exit_day <= first])
    scale = float(np.median(np.linalg.norm(available_first[-252:], axis=1)))
    radii = [scale * multiplier for multiplier in PLAN["fixed_radius_scale_multipliers"]]
    policies = {f"radius_{i}": ("rolling_mean", "fixed", value) for i, value in enumerate(radii)}
    simulation, _ = simulate(decisions, {"rolling_mean": validation}, residuals, policies)
    scored = []
    for index, radius in enumerate(radii):
        metric = simulation["results"][f"radius_{index}"]
        scored.append({"multiplier": PLAN["fixed_radius_scale_multipliers"][index],
                       "radius": radius, "metrics": metric})
    selected_index = max(range(len(scored)), key=lambda index: (
        scored[index]["metrics"]["realized_mean_minus_lambda_cvar_95"], -scored[index]["radius"]
    ))
    selected = scored[selected_index]
    report = {"scope": "Rolling-mean validation-only fixed-radius calibration",
              "plan": PLAN, "first_calibration_decision": first,
              "last_calibration_decision": decisions[-1], "decision_count": len(decisions),
              "first_decision_residual_vectors_available": len(available_first),
              "radius_scale_at_first_calibration_decision": scale,
              "candidate_results": scored, "selected_candidate_index": selected_index}
    CALIBRATION_REPORT.write_text(json.dumps(report, indent=2) + "\n")
    frozen = {"selected_epsilon_0": selected["radius"],
              "selected_scale_multiplier": selected["multiplier"],
              "selection_source": "2012-2014 rolling-mean validation only",
              "selection_metric": PLAN["selection"],
              "unchanged_test_setting_source": PLAN["unchanged_test_setting_source"],
              "adaptive_radius_rule": PLAN["adaptive_radius_rule"],
              "calibration_report": str(CALIBRATION_REPORT.relative_to(ROOT))}
    FROZEN.write_text(json.dumps(frozen, indent=2) + "\n")
    print(json.dumps({"first": first, "decisions": len(decisions), "scale": scale,
                      "selected": selected, "all_candidates": scored}, indent=2))


def test() -> None:
    if not FROZEN.exists():
        raise FileNotFoundError("Run validation calibration before test comparison")
    frozen = json.loads(FROZEN.read_text())
    base_radius = float(frozen["selected_epsilon_0"])
    calibration = json.loads(CALIBRATION_REPORT.read_text())
    validation = by_date_vectors(load_rows(DATA / "rolling_mean_validation_predictions.csv"))
    forecasts = {model: by_date_vectors(load_rows(DATA / f"{model}_test_predictions.csv")) for model in MODELS}
    test_dates = sorted(forecasts["rolling_mean"])
    if any(sorted(forecasts[model]) != test_dates for model in MODELS):
        raise ValueError("Frozen predictors have differing test dates")
    decisions = test_dates[::5]
    residuals = residual_bank({**validation, **forecasts["rolling_mean"]})
    policies: dict[str, tuple[str | None, str, float]] = {"equal_weight": (None, "equal", 0.0)}
    for model in MODELS:
        for mode in ("nominal", "fixed", "adaptive"):
            policies[f"{model}_{mode}"] = (model, mode, base_radius)
        for index, candidate in enumerate(calibration["candidate_results"]):
            if candidate["radius"] <= 0:
                continue
            for mode in ("fixed", "adaptive"):
                policies[f"{model}_{mode}_grid_{index}"] = (model, mode, float(candidate["radius"]))
    simulation, rows = simulate(decisions, forecasts, residuals, policies, save_rows=True)
    TEST_DECISIONS.parent.mkdir(parents=True, exist_ok=True)
    with TEST_DECISIONS.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    report = {"scope": "Test comparison at unchanged diagnostic risk, cost, scenario count, and decision grid",
              "validation_frozen_radius": frozen, "test_setting": BASE_SETTING,
              "predeclared_positive_radius_sensitivity": [
                  {"grid_index": index, "multiplier": candidate["multiplier"], "radius": candidate["radius"]}
                  for index, candidate in enumerate(calibration["candidate_results"])
                  if candidate["radius"] > 0
              ],
              "policy_results": simulation,
              "scenario_rule": "Common latest 500 rolling-mean residual vectors completed by each decision close",
              "adaptive_rule": PLAN["adaptive_radius_rule"]}
    TEST_REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"radius": base_radius,
                      "decision_count": simulation["decision_count"],
                      "results": simulation["results"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("calibrate", "test"))
    args = parser.parse_args()
    if args.stage == "calibrate":
        calibrate()
    else:
        test()
