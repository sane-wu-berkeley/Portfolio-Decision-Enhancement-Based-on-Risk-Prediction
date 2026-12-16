"""Matched decision-close sensitivity for the published ten-industry experiment.

Run with the project environment from any working directory. No model fitting.
The only change to the allocation rule is the portfolio used in its L1 penalty.
"""
from pathlib import Path
import hashlib
import importlib.util
import json

import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "clean_re_run"
PERIOD = "combined_2015_2026"


def load(name):
    spec = importlib.util.spec_from_file_location(name, BASE / (name + ".py"))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


evaluation = load("02_test_evaluate")
model = evaluation.load_selection_module()
bootstrap = load("03_uncertainty_analysis")
assets = model.INDUSTRIES


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def simulate(decisions, groups, params, daily, date_index, scenarios, saved, timing):
    """Each target uses its own path. Drift to the decision and execution closes separately."""
    cost = params["base_cost"]
    policies = {"equal": None, "nominal_trailing": "trailing_5d", "nominal_ridge": "ridge",
                "dro_ridge": "ridge", "nominal_gradient_boosting": "gradient_boosting",
                "nominal_mlp": "mlp", "nominal_lasso": "lasso",
                "nominal_pca": f"pca{params['pca_components']}"}
    optimizer = model.Optimizer(cost=cost)
    equal = np.full(len(assets), 1 / len(assets))
    states = {p: dict(at_decision=equal, at_execution=equal, net=[], rf=[],
                      turnover=[], daily_wealth=[1.0]) for p in policies}
    rows = []
    max_weight_error = 0.0
    for number, day in enumerate(decisions):
        group = groups[day]
        execution = group[assets[0]]["execution_date"]
        exit_date = group[assets[0]]["exit_date"]
        start, end = date_index[execution], date_index[exit_date]
        assert start == date_index[day] + 1 and end == start + 5
        if number:
            assert groups[decisions[number-1]][assets[0]]["exit_date"] == execution
        shocks, last_exit = scenarios[day]
        assert last_exit <= day
        mean = model.vec(group, "return_mean")
        for policy, feature in policies.items():
            state = states[policy]
            if feature is None:
                target = equal.copy()
            else:
                matrix = mean + shocks * model.vec(group, feature)
                radius = params["dro_radius"] if policy == "dro_ridge" else 0.0
                target = optimizer.solve(matrix, state[timing], radius)
            assert abs(target.sum() - 1) < 1e-8 and min(target) >= 0
            assert max(target) < params["asset_cap"] + 1e-6
            turnover = float(np.abs(target - state["at_execution"]).sum())
            before = state["daily_wealth"][-1]
            wealth = before * (1 - cost * turnover)
            state["daily_wealth"].append(wealth)
            weights = target.copy()
            rf_growth = 1.0
            for j in range(start + 1, end + 1):
                returns = daily[j, :-1]
                gross = float(weights @ returns)
                wealth *= 1 + gross
                state["daily_wealth"].append(wealth)
                rf_growth *= 1 + daily[j, -1]
                weights = weights * (1 + returns) / (1 + gross)
                if j == end - 1:
                    # Next decision sees exactly the first four earned returns.
                    state["at_decision"] = weights.copy()
            state["at_execution"] = weights
            net = wealth / before - 1
            state["net"].append(net)
            state["turnover"].append(turnover)
            state["rf"].append(rf_growth - 1)
            reference = saved[day, policy]
            assert (reference["execution_date"], reference["exit_date"]) == (execution, exit_date)
            if timing == "at_execution" or number == 0 or policy == "equal":
                original = np.array([float(reference["weight_" + a]) for a in assets])
                error = float(np.max(np.abs(target - original)))
                max_weight_error = max(max_weight_error, error)
                assert error < 1e-5, (day, policy, error)
                assert abs(net - float(reference["net_five_day_return"])) < 1e-6
                assert abs(turnover - float(reference["turnover_l1"])) < 1e-5
            rows.append(dict(decision_date=day, execution_date=execution, exit_date=exit_date,
                             latest_shock_exit=last_exit, policy=policy, net_five_day_return=net,
                             turnover_l1=turnover, **dict(zip(("weight_" + a for a in assets), target))))
        if (number + 1) % 100 == 0:
            print(timing, number+1, "of", len(decisions), flush=True)
    metrics = {p: evaluation.score(s, params["cvar_alpha"], model) for p, s in states.items()}
    for p, s in states.items():
        metrics[p]["fixed_trade_gross_wealth"] = float(
            metrics[p]["terminal_wealth"] / np.prod(1 - cost * np.array(s["turnover"])))
    return metrics, states, rows, max_weight_error


def comparisons(old, new, n):
    idx = bootstrap.draw_indices(n, bootstrap.BLOCK_DECISIONS, np.arange(n), bootstrap.SEED + 100)
    stats = {}
    for name, states in [("execution", old), ("decision", new)]:
        for policy in ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge"):
            y = np.asarray(states[policy]["net"])
            amounts = np.asarray(states[policy]["turnover"])
            stats[name, policy] = {
                "wealth": (bootstrap.wealth(y), bootstrap.wealth(y[idx])),
                "cvar": (bootstrap.cvar(y), bootstrap.cvar(y[idx])),
                "turnover": (amounts.mean(), amounts[idx].mean(axis=1))}
    def contrast(terms):
        result = {}
        for metric in ("wealth", "cvar", "turnover"):
            point, draws = [sum(sign * stats[t, p][metric][k] for sign, t, p in terms)
                            for k in (0, 1)]
            result[metric] = bootstrap.interval(point, draws)
        return result
    pairs = {}
    for a, b in [("nominal_ridge", "nominal_trailing"), ("equal", "nominal_ridge"),
                 ("nominal_ridge", "dro_ridge")]:
        key = a + "_minus_" + b
        terms = {t: [(1, t, a), (-1, t, b)] for t in ("decision", "execution")}
        pairs[key] = {t: contrast(v) for t, v in terms.items()}
        pairs[key]["decision_minus_execution_gap"] = contrast(
            terms["decision"] + [(-s, t, p) for s, t, p in terms["execution"]])
    for p in ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge"):
        pairs[p + "_timing_change"] = contrast([(1, "decision", p), (-1, "execution", p)])
    return pairs


def main():
    params_file = BASE / "frozen_params.json"
    assert sha256(params_file) == (BASE / "frozen_params.sha256").read_text().strip()
    params = json.loads(params_file.read_text())
    assert (params["scenario_count"], params["asset_cap"], params["cvar_alpha"], params["base_cost"]) == (
        model.SCENARIO_COUNT, model.ASSET_CAP, model.CVaR_ALPHA, model.BASE_COST)
    daily_rows = model.read_daily(evaluation.FULL_RETURNS)
    daily = np.array([[float(row[a]) for a in (*assets, "RF")] for row in daily_rows])
    dates = {r["date"]: i for i, r in enumerate(daily_rows)}
    files = [BASE / "validation_forecasts.csv", BASE / "test_forecasts.csv"]
    groups = model.read_grouped([r for path in files for r in bootstrap.read_csv(path)])
    saved_file = BASE / (PERIOD + "_decisions.csv")
    saved = {(r["decision_date"], r["policy"]): r for r in bootstrap.read_csv(saved_file)}
    decisions = sorted(day for day, policy in saved if policy == "equal")
    assert len(decisions) == 590
    bank = sorted((group[assets[0]]["exit_date"], d) for d, group in groups.items())
    scenarios = {}
    offset = 0
    shocks = []
    for day in decisions:
        while offset < len(bank) and bank[offset][0] <= day:
            group = groups[bank[offset][1]]
            realized = model.vec(group, "actual_return_5d")
            scale = np.maximum(model.vec(group, "trailing_5d"), 1e-6)
            shocks.append((realized - model.vec(group, "return_mean")) / scale)
            offset += 1
        assert offset >= model.SCENARIO_COUNT
        scenarios[day] = (np.asarray(shocks[-model.SCENARIO_COUNT:]), bank[offset-1][0])
    args = decisions, groups, params, daily, dates, scenarios, saved
    old_metrics, old, _, error = simulate(*args, "at_execution")
    print("Reference replay maximum weight deviation", error, flush=True)
    new_metrics, new, rows, _ = simulate(*args, "at_decision")
    summary = dict(exploratory=True, decisions=len(decisions), max_replay_weight_error=error,
                   frozen_inputs={p.name:sha256(p) for p in [params_file, *files, saved_file, evaluation.FULL_RETURNS]},
                   bootstrap=dict(draws=bootstrap.N_BOOT, block=bootstrap.BLOCK_DECISIONS, seed=bootstrap.SEED+100),
                   execution_close=old_metrics, decision_close=new_metrics,
                   paired=comparisons(old, new, len(decisions)))
    model.save_csv(HERE / "decision_close.csv", rows)
    (HERE / "results.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print("Matched timing check complete.", flush=True)


if __name__ == "__main__":
    main()
