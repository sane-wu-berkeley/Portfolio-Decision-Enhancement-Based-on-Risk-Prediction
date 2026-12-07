"""Stratify existing frozen test decisions by a prior-error uncertainty signal.

Run: .venv/bin/python src/uncertainty_regimes.py
The signal uses only fully completed residual vectors before each decision.
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from decision_bridge import INDUSTRIES, cvar, load_rows
from dro_study import residual_bank
from decision_bridge import by_date_vectors
from dro_uncertainty import realized_utility


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUTPUT_DATES = DATA / "uncertainty_regime_by_date.csv"
REPORT = ROOT / "reports" / "uncertainty_regime_analysis.json"
MODELS = ("rolling_mean", "ridge", "random_forest", "mlp")
BLOCK_LENGTH = 12
BOOTSTRAP_REPLICATIONS = 2000
SEED = 2026


def indexed_rows(path: Path) -> dict[str, dict[str, dict]]:
    indexed: dict[str, dict[str, dict]] = defaultdict(dict)
    for row in load_rows(path):
        indexed[row["policy"]][row["decision_date"]] = row
    return dict(indexed)


def metrics(rows: list[dict]) -> dict:
    returns = [float(row["net_five_day_return"]) for row in rows]
    tail = cvar([-value for value in returns], .95)
    concentration = [sum(float(row[f"weight_{industry}"]) ** 2 for industry in INDUSTRIES)
                     for row in rows]
    return {"n": len(rows), "mean_net_five_day_return": float(np.mean(returns)),
            "realized_cvar_95_five_day_loss": tail,
            "realized_mean_minus_0p5_cvar_95": float(np.mean(returns)) - .5 * tail,
            "mean_l1_turnover": float(np.mean([float(row["turnover_l1"]) for row in rows])),
            "mean_concentration_hhi": float(np.mean(concentration))}


def main() -> None:
    validation = by_date_vectors(load_rows(DATA / "rolling_mean_validation_predictions.csv"))
    test = by_date_vectors(load_rows(DATA / "rolling_mean_test_predictions.csv"))
    bank = residual_bank({**validation, **test})
    dro = indexed_rows(DATA / "dro_test_decisions.csv")
    controls = indexed_rows(DATA / "control_test_decisions.csv")
    bridge = indexed_rows(DATA / "nominal_decision_bridge.csv")
    dates = sorted(dro["equal_weight"])
    regime_rows = []
    pointer = 0
    available: list[np.ndarray] = []
    for day in dates:
        while pointer < len(bank) and bank[pointer][0] <= day:
            available.append(bank[pointer][2]); pointer += 1
        if len(available) < 500:
            raise ValueError(f"Fewer than 500 completed residual vectors at {day}")
        norms = np.linalg.norm(np.array(available), axis=1)
        ratio = float(np.mean(norms[-20:]) / max(float(np.median(norms[-252:])), 1e-8))
        regime_rows.append({"decision_date": day, "available_completed_residual_vectors": len(available),
                            "latest_completed_residual_decision_date": bank[pointer - 1][1],
                            "recent_error_norm_ratio": ratio,
                            "regime": "high" if ratio > 1 else "low"})
    with OUTPUT_DATES.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(regime_rows[0]))
        writer.writeheader(); writer.writerows(regime_rows)
    regime_for = {row["decision_date"]: row["regime"] for row in regime_rows}
    if len(regime_for) != 552:
        raise ValueError("Regime analysis does not match the 552 test decisions")

    selected_policies = {"equal_weight": dro["equal_weight"]}
    for model in MODELS:
        for suffix in ("nominal", "fixed_grid_3", "adaptive_grid_3"):
            name = f"{model}_{suffix}"
            selected_policies[name] = dro[name]
        for suffix in ("cap_control", "turnover_control"):
            name = f"{model}_{suffix}"
            selected_policies[name] = controls[name]
    if any(sorted(items) != dates for items in selected_policies.values()):
        raise ValueError("A policy does not match the frozen test decision dates")

    by_regime: dict[str, dict[str, dict]] = {"high": {}, "low": {}}
    for regime in ("high", "low"):
        regime_dates = [day for day in dates if regime_for[day] == regime]
        for name, items in selected_policies.items():
            by_regime[regime][name] = metrics([items[day] for day in regime_dates])

    amplification = {}
    for model in ("ridge", "random_forest", "mlp"):
        amplification[model] = {}
        for regime in ("high", "low"):
            chosen = [day for day in dates if regime_for[day] == regime]
            values = [float(bridge[model][day]["controlled_weight_l1_difference_vs_rolling_mean"])
                      for day in chosen]
            forecast_distances = [float(bridge[model][day]["controlled_forecast_l2_difference_vs_rolling_mean"])
                                  for day in chosen]
            response_ratios = [weight / forecast for weight, forecast in zip(values, forecast_distances)
                               if forecast > 1e-12]
            amplification[model][regime] = {"mean": float(np.mean(values)),
                                            "median": float(np.median(values)), "n": len(values),
                                            "mean_forecast_vector_l2_distance": float(np.mean(forecast_distances)),
                                            "median_weight_l1_over_forecast_l2": float(np.median(response_ratios))}

    # Paired moving-block intervals resample the complete chronological grid,
    # then retain high/low dates within each sampled draw.
    rng = np.random.default_rng(SEED)
    n = len(dates)
    starts = rng.integers(0, n - BLOCK_LENGTH + 1,
                          size=(BOOTSTRAP_REPLICATIONS, math.ceil(n / BLOCK_LENGTH)))
    indices = (starts[..., None] + np.arange(BLOCK_LENGTH)).reshape(BOOTSTRAP_REPLICATIONS, -1)[:, :n]
    amplification_high_minus_low = {}
    high_mask = np.array([regime_for[day] == "high" for day in dates], dtype=float)
    low_mask = 1 - high_mask
    for model in ("ridge", "random_forest", "mlp"):
        values = np.array([float(bridge[model][day]["controlled_weight_l1_difference_vs_rolling_mean"])
                           for day in dates])
        sampled = values[indices]
        sampled_high = high_mask[indices]
        sampled_low = low_mask[indices]
        differences = ((sampled * sampled_high).sum(axis=1) / sampled_high.sum(axis=1)
                       - (sampled * sampled_low).sum(axis=1) / sampled_low.sum(axis=1))
        amplification_high_minus_low[model] = {
            "observed_mean_difference": amplification[model]["high"]["mean"] - amplification[model]["low"]["mean"],
            "paired_block_95_percent_interval": np.quantile(differences, [.025, .975]).tolist(),
        }
    bootstrapped_differences = {}
    for model in MODELS:
        base = selected_policies[f"{model}_nominal"]
        base_returns = np.array([float(base[day]["net_five_day_return"]) for day in dates])
        for alternative in (f"{model}_fixed_grid_3", f"{model}_adaptive_grid_3",
                            f"{model}_cap_control", f"{model}_turnover_control"):
            current = np.array([float(selected_policies[alternative][day]["net_five_day_return"]) for day in dates])
            difference = current - base_returns
            bootstrapped_differences[alternative] = {}
            for regime in ("high", "low"):
                mask = np.array([regime_for[day] == regime for day in dates], dtype=float)
                selected = mask[indices]
                sample_counts = selected.sum(axis=1)
                if np.any(sample_counts == 0):
                    raise ValueError("A bootstrap draw omitted an uncertainty regime")
                samples = (difference[indices] * selected).sum(axis=1) / sample_counts
                bootstrapped_differences[alternative][regime] = {
                    "mean_net_return_difference_vs_same_model_nominal": float(np.mean(difference[mask.astype(bool)])),
                    "paired_95_percent_interval": np.quantile(samples, [.025, .975]).tolist(),
                }

    overall_paired_comparisons = {}
    for model in MODELS:
        nominal = f"{model}_nominal"
        reference_dro = f"{model}_fixed_grid_3"
        cap = f"{model}_cap_control"
        budget = f"{model}_turnover_control"
        for candidate, reference_name in ((reference_dro, nominal), (cap, nominal),
                                          (budget, nominal), (cap, reference_dro),
                                          (budget, reference_dro)):
            a = np.array([float(selected_policies[candidate][day]["net_five_day_return"]) for day in dates])
            b = np.array([float(selected_policies[reference_name][day]["net_five_day_return"]) for day in dates])
            sampled_mean_difference = np.mean(a[indices] - b[indices], axis=1)
            sampled_utility_difference = realized_utility(a[indices]) - realized_utility(b[indices])
            overall_paired_comparisons[f"{candidate}__vs__{reference_name}"] = {
                "mean_net_return_difference": float(np.mean(a - b)),
                "mean_difference_95_percent_interval": np.quantile(sampled_mean_difference, [.025, .975]).tolist(),
                "realized_utility_difference": float(realized_utility(a) - realized_utility(b)),
                "utility_difference_95_percent_interval": np.quantile(sampled_utility_difference, [.025, .975]).tolist(),
            }

    report = {
        "status": "Exploratory test-period stratification, not a new parameter selection",
        "signal": "High if mean latest 20 completed rolling-mean residual L2 norms / median latest 252 > 1 at the decision close; low otherwise",
        "regime_counts": {regime: sum(row["regime"] == regime for row in regime_rows) for regime in ("high", "low")},
        "selected_policies": list(selected_policies),
        "policy_metrics_by_regime": by_regime,
        "controlled_forecast_to_weight_amplification_by_regime": amplification,
        "amplification_high_minus_low": amplification_high_minus_low,
        "paired_moving_block_mean_return_differences": bootstrapped_differences,
        "overall_paired_policy_comparisons": overall_paired_comparisons,
        "bootstrap": {"replications": BOOTSTRAP_REPLICATIONS, "block_length_decisions": BLOCK_LENGTH,
                      "seed": SEED, "multiple_comparison_adjustment": "none"},
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"regime_counts": report["regime_counts"],
                      "amplification": amplification,
                      "rolling_mean_results": {regime: {
                          name: by_regime[regime][name]
                          for name in ("rolling_mean_nominal", "rolling_mean_fixed_grid_3",
                                       "rolling_mean_adaptive_grid_3", "rolling_mean_cap_control",
                                       "rolling_mean_turnover_control")}
                          for regime in ("high", "low")}}, indent=2))


if __name__ == "__main__":
    main()
