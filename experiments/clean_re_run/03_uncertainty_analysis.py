"""Read-only uncertainty analysis of the frozen clean rerun.

Run with the project virtual environment after 01_fit_and_select.py and
02_test_evaluate.py. No fitted setting or existing result is changed.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

import importlib.util

HERE = Path(__file__).resolve().parent
N_BOOT = 5000
BLOCK_DECISIONS = 12
SEED = 20261204
MODELS = ("trailing_5d", "ridge", "gradient_boosting", "mlp", "lasso", "pca2", "pca3")
PERIODS = ("combined_2015_2026", "historical_2015_2025", "short_2026")


def module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def circular_blocks(n: int, length: int, starts: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """One paired resample index array, preserving local time order."""
    count = math.ceil(n / length)
    anchors = rng.choice(starts, size=count)
    return ((anchors[:, None] + np.arange(length)) % n).reshape(-1)[:n]


def draw_indices(n: int, length: int, starts: np.ndarray, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return np.stack([circular_blocks(n, length, starts, rng) for _ in range(N_BOOT)])


def interval(point: float, draws: np.ndarray) -> dict:
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return {"estimate": float(point), "lower_95": float(lo), "upper_95": float(hi),
            "excludes_zero": bool(lo > 0 or hi < 0)}


def forecast_arrays(rows: list[dict]) -> tuple[list[str], dict[str, np.ndarray], dict[str, np.ndarray]]:
    dates = sorted({r["decision_date"] for r in rows})
    by_date = {}
    for row in rows:
        by_date.setdefault(row["decision_date"], []).append(row)
    if any(len(by_date[d]) != 10 for d in dates):
        raise ValueError("Each forecast date must contain ten industries")
    mae, qlike = {}, {}
    for model in MODELS:
        mae[model] = np.array([np.mean([abs(float(r[model]) - float(r["actual_volatility"]))
                                      for r in by_date[d]]) for d in dates])
        qlike[model] = np.array([np.mean([math.log(max(float(r[model]), 1e-6) ** 2) +
                                               float(r["actual_volatility"]) ** 2 /
                                               max(float(r[model]), 1e-6) ** 2
                                               for r in by_date[d]]) for d in dates])
    return dates, mae, qlike


def forecast_intervals(rows: list[dict]) -> dict:
    subsets = {"combined_2015_2026": rows,
               "historical_2015_2025": [r for r in rows if r["decision_date"] < "2026-01-01"],
               "short_2026": [r for r in rows if r["decision_date"] >= "2026-01-01"]}
    result = {}
    for pidx, period in enumerate(PERIODS):
        dates, mae, qlike = forecast_arrays(subsets[period])
        # Five daily forecast origins make one nonoverlapping portfolio-decision cycle.
        # Twelve such cycles preserve the overlapping five-day forecast labels.
        idx = draw_indices(len(dates), BLOCK_DECISIONS * 5,
                           np.arange(0, len(dates), 5), SEED + pidx)
        item = {"forecast_dates": len(dates), "industry_rows": len(subsets[period]),
                "mae_minus_trailing_5d": {}, "lasso_minus_ridge_mae": None,
                "qlike_minus_ridge": {}}
        for model in MODELS:
            delta = mae[model] - mae["trailing_5d"]
            item["mae_minus_trailing_5d"][model] = interval(delta.mean(), delta[idx].mean(axis=1))
            delta_q = qlike[model] - qlike["ridge"]
            item["qlike_minus_ridge"][model] = interval(delta_q.mean(), delta_q[idx].mean(axis=1))
        delta = mae["lasso"] - mae["ridge"]
        item["lasso_minus_ridge_mae"] = interval(delta.mean(), delta[idx].mean(axis=1))
        result[period] = item
    return result


def read_policy_returns(path: Path) -> tuple[list[str], dict[str, np.ndarray]]:
    rows = read_csv(path)
    dates = sorted({r["decision_date"] for r in rows})
    grouped = {}
    for r in rows:
        grouped.setdefault(r["policy"], {})[r["decision_date"]] = float(r["net_five_day_return"])
    if any(set(v) != set(dates) for v in grouped.values()):
        raise ValueError("Unpaired decision dates")
    return dates, {name: np.array([values[d] for d in dates]) for name, values in grouped.items()}


def wealth(r: np.ndarray) -> np.ndarray:
    return np.exp(np.log1p(r).sum(axis=-1))


def cvar(r: np.ndarray) -> np.ndarray:
    losses = -r
    tail = math.ceil(0.05 * r.shape[-1])
    return np.partition(losses, -tail, axis=-1)[..., -tail:].mean(axis=-1)


def policy_pair(a: np.ndarray, b: np.ndarray, idx: np.ndarray) -> dict:
    return {"wealth_difference": interval(wealth(a) - wealth(b), wealth(a[idx]) - wealth(b[idx])),
            "cvar_difference": interval(cvar(a) - cvar(b), cvar(a[idx]) - cvar(b[idx]))}


def captured_cost_returns(test_module, selection_module, params: dict,
                          saved_costs: list[dict]) -> dict[str, dict[str, np.ndarray]]:
    """Instrument the existing read-only backtest to collect its net paths.

    This runs the same frozen policy at fixed costs. It does not write decision
    files or alter the optimization or model-selection pipeline.
    """
    daily = selection_module.read_daily(test_module.FULL_RETURNS)
    vix = selection_module.read_vix(test_module.FULL_VIX)
    panel = selection_module.build_panel(daily, vix)
    rows = read_csv(HERE / "validation_forecasts.csv") + read_csv(HERE / "test_forecasts.csv")
    original_score = test_module.score
    output = {}
    try:
        for cost in (0.0, 0.0005, 0.0025):
            capture = {}
            def record(state, alpha, mod):
                metric = original_score(state, alpha, mod)
                capture[id(state)] = np.array(state["net"], dtype=float)
                return metric
            test_module.score = record
            # score receives one state per policy; order matches the metrics map.
            result = test_module.backtest(panel, rows, params, selection_module,
                                          "combined_2015_2026", cost, primary=False)
            names = list(result["metrics"])
            if len(capture) != len(names):
                raise ValueError("Could not capture all cost-policy return paths")
            paths = dict(zip(names, capture.values()))
            old = next(item for item in saved_costs if abs(item["cost"] - cost) < 1e-12)
            for name in ("nominal_ridge", "dro_ridge"):
                if not np.isclose(wealth(paths[name]), old["metrics"][name]["terminal_wealth"],
                                  rtol=0, atol=1e-8):
                    raise ValueError(f"Cost path fails saved-wealth check: {cost} {name}")
            output[str(int(cost * 10000))] = paths
    finally:
        test_module.score = original_score
    return output


def signed(x: float, scale: float = 1, suffix: str = "") -> str:
    return f"{x * scale:+.3f}{suffix}"


def fmt(obj: dict, scale: float = 1, suffix: str = "") -> str:
    return f"{signed(obj['estimate'], scale, suffix)} [{signed(obj['lower_95'], scale, suffix)}, {signed(obj['upper_95'], scale, suffix)}]"


def write_tables(results: dict, saved_decision: dict) -> None:
    lines = ["# Final uncertainty tables", "",
             "Paired circular moving-block bootstrap, 5,000 draws, fixed seed 20261204. "
             "A block contains 12 portfolio decisions; forecast blocks contain the corresponding "
             "60 consecutive daily forecast dates. All ten industries move together within each date. "
             "Intervals are percentile 95% intervals. A negative loss difference favors the first model. "
             "Wealth starts at 1; differences use compounded five-day net returns. "
             "Forecast block starts are anchored every five daily dates. The resampling conditions "
             "on the already fitted policy return paths and does not repeat model selection. "
             "The 2026 segment has only about three 12-decision blocks, so its intervals are especially fragile.", ""]
    for period in PERIODS:
        f = results["forecast"][period]
        lines.extend([f"## Forecast: {period}", "",
                      f"{f['forecast_dates']} daily forecast dates; {f['industry_rows']} industry rows.", "",
                      "| Model | MAE minus trailing-5d, percentage points [95% interval] | QLIKE minus Ridge [95% interval] |",
                      "|---|---:|---:|"])
        for model in MODELS:
            lines.append(f"| {model} | {fmt(f['mae_minus_trailing_5d'][model],100,' pp')} | {fmt(f['qlike_minus_ridge'][model])} |")
        lines.extend(["", f"LASSO minus Ridge MAE: **{fmt(f['lasso_minus_ridge_mae'],100,' pp')}**.", ""])
    d = results["decision_at_10bp"]
    lines.extend(["## Decision policies at 10 bp: combined 2015-2026", "",
                  "Positive wealth difference favors the first policy; negative CVaR difference means lower tail loss.", "",
                  "| First policy minus second | Wealth difference [95% interval] | CVaR difference, percentage points [95% interval] |",
                  "|---|---:|---:|"])
    for key, label in (("equal_minus_nominal_ridge", "Equal weights - nominal Ridge"),
                       ("nominal_ridge_minus_dro_ridge", "Nominal Ridge - DRO Ridge"),
                       ("nominal_ridge_minus_nominal_trailing", "Nominal Ridge - nominal trailing"),
                       ("group_nominal_minus_nominal_ridge", "Variable-cap group nominal - nominal Ridge (exploratory)")):
        v = d[key]
        lines.append(f"| {label} | {fmt(v['wealth_difference'])} | {fmt(v['cvar_difference'],100,' pp')} |")
    lines.extend(["", "## Cost sensitivity: nominal Ridge minus DRO Ridge", "",
                  "Each cost policy was reoptimized using the frozen settings. The recomputed wealth values matched the saved cost table.", "",
                  "| Cost | Wealth difference [95% interval] |", "|---|---:|"])
    for cost, v in results["cost_sensitivity"].items():
        lines.append(f"| {cost} bp | {fmt(v['wealth_difference'])} |")
    g = saved_decision["combined_2015_2026"]
    lines.extend(["", "## Variable group cap", "",
                  f"The requested 40% cap was relaxed in **{g['group_cap_relaxations']}/{g['decision_count']}** "
                  f"combined decisions; maximum effective cap **{g['max_group_cap_used']:.0%}**. "
                  "The group-policy interval above is exploratory and does not estimate the effect of a fixed 40% cap.", ""])
    (HERE / "final_tables.md").write_text("\n".join(lines))


def write_interpretation(results: dict, saved_forecast: dict, saved_decision: dict) -> None:
    f = saved_forecast["periods"]["combined_2015_2026"]
    d = saved_decision["combined_2015_2026"]["metrics"]
    lasso = results["forecast"]["combined_2015_2026"]["lasso_minus_ridge_mae"]
    nr_dro = results["decision_at_10bp"]["nominal_ridge_minus_dro_ridge"]
    nr_trailing = results["decision_at_10bp"]["nominal_ridge_minus_nominal_trailing"]
    group_pair = results["decision_at_10bp"]["group_nominal_minus_nominal_ridge"]
    group = saved_decision["combined_2015_2026"]
    advantage = ("The paired 95% interval excludes zero, so this run supports a LASSO MAE advantage over Ridge. "
                 "Because these later-period results have already been examined in earlier project work, "
                 "we treat that advantage as exploratory and retain Ridge as the prespecified main policy input."
                 if lasso["excludes_zero"] else
                 "The paired 95% interval includes zero, so the apparent LASSO advantage over Ridge is not robust by this check. "
                 "Keep Ridge as the main policy input and LASSO as a robustness check.")
    dro = ("The paired intervals include zero for both nominal-minus-DRO wealth and CVaR; "
           "DRO Ridge therefore shows no robust advantage over nominal Ridge at the default 10 bp cost."
           if not nr_dro["wealth_difference"]["excludes_zero"] and not nr_dro["cvar_difference"]["excludes_zero"] else
           "The paired intervals do not support a joint robust wealth and CVaR advantage for DRO Ridge over nominal Ridge; see the separate estimates in `final_tables.md`.")
    lines = ["# Final interpretation of the clean rerun", "",
             "## Prediction", "",
             f"Combined 2015-2026 MAE is **{100*f['lasso']['mae']:.3f}% for LASSO**, "
             f"**{100*f['ridge']['mae']:.3f}% for Ridge**, and "
             f"**{100*f['trailing_5d']['mae']:.3f}% for trailing-5d risk**. "
             f"LASSO minus Ridge MAE is {fmt(lasso,100,' percentage points')}. {advantage}", "",
             "## Portfolio decision", "",
             f"At 10 bp, Ridge risk forecasts have lower turnover than trailing risk "
             f"({d['nominal_ridge']['mean_l1_turnover']:.3f} versus {d['nominal_trailing']['mean_l1_turnover']:.3f}) "
             f"and slightly lower observed CVaR ({100*d['nominal_ridge']['cvar_95_net_loss']:.3f}% "
             f"versus {100*d['nominal_trailing']['cvar_95_net_loss']:.3f}%). "
             f"Nominal Ridge minus nominal trailing wealth is {fmt(nr_trailing['wealth_difference'])}, "
             f"while their CVaR difference is {fmt(nr_trailing['cvar_difference'],100,' percentage points')}; "
             "the wealth interval excludes zero but the CVaR interval does not. "
             f"Among the four core policies (equal, nominal trailing, nominal Ridge, DRO Ridge), "
             f"equal weights have the highest combined wealth ({d['equal']['terminal_wealth']:.3f}); "
             f"nominal Ridge reaches {d['nominal_ridge']['terminal_wealth']:.3f} and DRO Ridge "
             f"{d['dro_ridge']['terminal_wealth']:.3f}. {dro} "
             "At 5 bp, the paired wealth interval favors DRO Ridge; the direction changes across "
             "the 0/5/10/25 bp sensitivity grid, so this is a cost-specific exploratory finding "
             "rather than a stable DRO advantage. "
             "The exploratory PCA and variable-cap group policies have higher point-estimate wealth "
             "than equal weights, so the equal-weight claim applies only to the four core policies.", "",
             "## Group cap", "",
             f"The group policy is an **exploratory variable-cap policy**. The requested 40% cap was "
             f"relaxed in **{group['group_cap_relaxations']}/{group['decision_count']}** decisions, "
             f"and the maximum effective cap was **{group['max_group_cap_used']:.0%}**. "
             f"Relative to nominal Ridge, its CVaR difference is "
             f"{fmt(group_pair['cvar_difference'],100,' percentage points')}, indicating higher "
             "tail loss under this bootstrap even though its wealth point estimate is higher. "
             "Its wealth interval is reported separately; these results do not show "
             "that a fixed 40% cap succeeds.", "",
             "## Limits", "",
             "The restricted-input boundary and monthly date audit support code-level time isolation. "
             "Some model settings came from earlier work that inspected later periods, so 2015-2026 "
             "remains exploratory in the broader study. Available 2026 data end September 30 and "
             "form a short check. Kenneth French industries are research portfolios, not executable "
             "securities; proportional costs are assumptions. Bootstrap intervals describe sampling "
             "uncertainty conditional on the already fitted policy paths; they do not repeat model "
             "selection or undo earlier test inspection. The 2026-only intervals are especially "
             "fragile because the short check spans about three 12-decision blocks.", "",
             "See `final_tables.md` for every paired interval and `bootstrap_intervals.json` for exact values.", ""]
    (HERE / "FINAL_INTERPRETATION.md").write_text("\n".join(lines))


def main() -> None:
    selection_module = module(HERE / "01_fit_and_select.py", "clean_selection")
    test_module = module(HERE / "02_test_evaluate.py", "clean_test")
    params = json.loads((HERE / "frozen_params.json").read_text())
    saved_forecast = json.loads((HERE / "test_forecast_results.json").read_text())
    saved_decision = json.loads((HERE / "test_decision_results.json").read_text())
    saved_costs = json.loads((HERE / "cost_sensitivity_results.json").read_text())
    forecasts = read_csv(HERE / "test_forecasts.csv")
    result = {"method": {"bootstrap": "paired circular moving block, percentile interval",
                          "replicates": N_BOOT, "seed": SEED,
                          "block_length_portfolio_decisions": BLOCK_DECISIONS,
                          "forecast_block_length_daily_origins": BLOCK_DECISIONS * 5,
                          "forecast_block_start_stride_daily_origins": 5,
                          "pairing": "same sampled date/decision indices for both models or policies",
                          "wealth_statistic": "difference in compounded terminal wealth from 1",
                          "cvar_statistic": "difference in mean worst 5% five-day net losses"},
              "forecast": forecast_intervals(forecasts)}
    dates, policies = read_policy_returns(HERE / "combined_2015_2026_decisions.csv")
    if len(dates) != saved_decision["combined_2015_2026"]["decision_count"]:
        raise ValueError("Decision count changed")
    for name, values in policies.items():
        expected = saved_decision["combined_2015_2026"]["metrics"][name]["terminal_wealth"]
        if not np.isclose(wealth(values), expected, rtol=0, atol=1e-8):
            raise ValueError(f"Saved policy return path does not match wealth: {name}")
    idx = draw_indices(len(dates), BLOCK_DECISIONS, np.arange(len(dates)), SEED + 100)
    result["decision_at_10bp"] = {
        "equal_minus_nominal_ridge": policy_pair(policies["equal"], policies["nominal_ridge"], idx),
        "nominal_ridge_minus_dro_ridge": policy_pair(policies["nominal_ridge"], policies["dro_ridge"], idx),
        "nominal_ridge_minus_nominal_trailing": policy_pair(policies["nominal_ridge"], policies["nominal_trailing"], idx),
        "group_nominal_minus_nominal_ridge": policy_pair(policies["group_nominal"], policies["nominal_ridge"], idx)}
    result["group_cap"] = {"label": "exploratory variable-cap policy",
                           "requested_cap": 0.4,
                           "relaxations": saved_decision["combined_2015_2026"]["group_cap_relaxations"],
                           "decisions": len(dates),
                           "maximum_effective_cap": saved_decision["combined_2015_2026"]["max_group_cap_used"]}
    # The saved 10-bp CSV supplies its path. Recompute only the other fixed-cost
    # paths, using the frozen backtest unchanged and checking saved totals.
    cost_paths = captured_cost_returns(test_module, selection_module, params, saved_costs)
    cost_paths["10"] = policies
    result["cost_sensitivity"] = {}
    for cost in ("0", "5", "10", "25"):
        pair = cost_paths[cost]
        result["cost_sensitivity"][cost] = {
            "wealth_difference": policy_pair(pair["nominal_ridge"], pair["dro_ridge"], idx)["wealth_difference"]}
    (HERE / "bootstrap_intervals.json").write_text(json.dumps(result, indent=2) + "\n")
    write_tables(result, saved_decision)
    write_interpretation(result, saved_forecast, saved_decision)
    print(json.dumps({"lasso_minus_ridge": result["forecast"]["combined_2015_2026"]["lasso_minus_ridge_mae"],
                      "nominal_minus_dro": result["decision_at_10bp"]["nominal_ridge_minus_dro_ridge"],
                      "group_cap": result["group_cap"]}, indent=2))


if __name__ == "__main__":
    main()
