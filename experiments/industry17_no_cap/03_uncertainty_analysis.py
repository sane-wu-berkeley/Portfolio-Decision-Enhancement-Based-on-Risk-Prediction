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
    if any(len(by_date[d]) != 17 for d in dates):
        raise ValueError("Each forecast date must contain seventeen industries")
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
    lines=["# No-cap uncertainty tables", "",
           "Paired circular moving-block bootstrap: 5,000 percentile draws, 12 portfolio decisions per block, 60 daily forecast origins per forecast block. All 17 industries are resampled together by date. Wealth starts at 1. The intervals condition on saved return paths and do not repeat model selection.", ""]
    for period in PERIODS:
        item=results["forecast"][period]
        lines += [f"## Forecast: {period}", "",
                  "| Model | MAE minus trailing-5d, pp [95% interval] | QLIKE minus Ridge [95% interval] |",
                  "|---|---:|---:|"]
        for model in MODELS:
            lines.append(f"| {model} | {fmt(item['mae_minus_trailing_5d'][model],100,' pp')} | {fmt(item['qlike_minus_ridge'][model])} |")
        lines += ["", f"LASSO minus Ridge MAE: {fmt(item['lasso_minus_ridge_mae'],100,' pp')}", ""]
    lines += ["## Decision policies at 10 bp: combined 2015-2026", "",
              "Positive wealth difference favors the first policy; negative CVaR difference means lower tail loss.", "",
              "| First policy minus second | Wealth difference [95% interval] | CVaR difference, pp [95% interval] |",
              "|---|---:|---:|"]
    for key,label in (("equal_minus_nominal_ridge","Equal - nominal Ridge"),
                      ("nominal_ridge_minus_dro_ridge","Nominal Ridge - DRO Ridge"),
                      ("nominal_ridge_minus_nominal_trailing","Nominal Ridge - nominal trailing")):
        item=results["decision_at_10bp"][key]
        lines.append(f"| {label} | {fmt(item['wealth_difference'])} | {fmt(item['cvar_difference'],100,' pp')} |")
    lines += ["", "## Cost sensitivity: nominal Ridge minus DRO Ridge", "",
              "| Cost | Wealth difference [95% interval] |", "|---|---:|"]
    for cost,item in results["cost_sensitivity"].items():
        lines.append(f"| {cost} bp | {fmt(item['wealth_difference'])} |")
    lines += ["", "There are no single-industry or cluster upper-weight caps in any listed no-cap policy.", ""]
    (HERE/"final_tables.md").write_text("\n".join(lines))


def write_interpretation(results: dict, saved_forecast: dict, saved_decision: dict) -> None:
    f=saved_forecast["periods"]["combined_2015_2026"]
    d=saved_decision["combined_2015_2026"]["metrics"]
    l=results["forecast"]["combined_2015_2026"]["lasso_minus_ridge_mae"]
    n=results["decision_at_10bp"]["nominal_ridge_minus_dro_ridge"]
    lines=["# Interpretation of the 17-industry no-cap sensitivity", "",
           "## Prediction", "",
           f"Forecasts are unchanged from the capped runs: Ridge MAE {100*f['ridge']['mae']:.3f}%, LASSO {100*f['lasso']['mae']:.3f}%, and trailing risk {100*f['trailing_5d']['mae']:.3f}%. LASSO minus Ridge MAE is {fmt(l,100,' percentage points')}.", "",
           "## Portfolio decision", "",
           f"At 10 bp, equal-weight wealth is {d['equal']['terminal_wealth']:.3f}, nominal Ridge {d['nominal_ridge']['terminal_wealth']:.3f}, and DRO Ridge {d['dro_ridge']['terminal_wealth']:.3f}. Nominal Ridge minus DRO Ridge wealth is {fmt(n['wealth_difference'])}; CVaR difference is {fmt(n['cvar_difference'],100,' percentage points')}. Compare the no-cap policies directly against 20% and 30% in `CAP_COMPARISON.md`.", "",
           "## Limits", "",
           "There is no per-industry or cluster upper-weight cap. We retain nonnegative weights summing to one. The DRO radius was selected under the 20% cap and not recalibrated here. This no-cap sensitivity was requested after viewing capped results and remains exploratory. The 2026 segment ends September 30. French industry portfolios are research constructs and transaction costs are assumed.", ""]
    (HERE/"FINAL_INTERPRETATION.md").write_text("\n".join(lines))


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
        "nominal_ridge_minus_nominal_trailing": policy_pair(policies["nominal_ridge"], policies["nominal_trailing"], idx)}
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
                      "cap": "none"}, indent=2))


if __name__ == "__main__":
    main()
