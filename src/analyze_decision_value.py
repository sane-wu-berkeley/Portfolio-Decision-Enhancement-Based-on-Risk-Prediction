"""Summarize the frozen forecast-input x decision-rule matrix and diagnostics."""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from decision_bridge import INDUSTRIES, by_date_vectors, load_rows
from decision_value_study import COSTS, CONFIDENCES, FORECASTS, OUT, ROOT, RULES, SETTING


N_BOOT = 1000
BOOT_BLOCK = 12
RNG = np.random.default_rng(2026)


def utility(x: np.ndarray, confidence: float) -> np.ndarray:
    """Works on a vector or a matrix of bootstrap paths."""
    n = x.shape[-1]
    tail = max(1, math.ceil((1 - confidence) * n))
    losses = -x
    worst = np.partition(losses, n - tail, axis=-1)[..., -tail:]
    return np.mean(x, axis=-1) - SETTING["risk_aversion"] * np.mean(worst, axis=-1)


def boot_indices(n: int, length: int = BOOT_BLOCK) -> np.ndarray:
    blocks = math.ceil(n / length)
    starts = RNG.integers(0, n - length + 1, size=(N_BOOT, blocks))
    return (starts[..., None] + np.arange(length)).reshape(N_BOOT, -1)[:, :n]


def interval(x: np.ndarray) -> list[float]:
    return np.quantile(x, [0.025, 0.975]).tolist()


def conditional_metrics(blocks: np.ndarray, excess: np.ndarray,
                        turnover: np.ndarray, confidence: float) -> dict:
    tail = max(1, math.ceil((1 - confidence) * len(blocks)))
    cvar_loss = float(np.mean(np.sort(-blocks)[-tail:]))
    wealth = np.cumprod(1 + blocks)
    peak = np.maximum.accumulate(np.r_[1.0, wealth])
    drawdown = float(np.min(np.r_[1.0, wealth] / peak - 1))
    std = float(np.std(excess, ddof=1)) if len(excess) > 1 else 0.0
    return {"n": len(blocks),
            "mean_net_five_day_return": float(np.mean(blocks)),
            "realized_cvar_loss": cvar_loss,
            "conditional_subsequence_max_drawdown": drawdown,
            "mean_l1_turnover": float(np.mean(turnover)),
            "mean_minus_lambda_cvar_utility": float(np.mean(blocks) - SETTING["risk_aversion"] * cvar_loss),
            "excess_return_sharpe_annualized": float(np.mean(excess) / std * math.sqrt(252 / 5)) if std else None}


def load_paths() -> dict:
    paths: dict[tuple, dict[tuple, dict[str, tuple[float, float, float]]]] = defaultdict(lambda: defaultdict(dict))
    with (OUT / "decision_rows.csv").open(newline="") as handle:
        for row in csv.DictReader(handle):
            cell = ("validation" if row["decision_date"] < "2015" else "test",
                    float(row["confidence"]), float(row["cost"]))
            policy = row["forecast"], row["rule"]
            day = row["decision_date"]
            if day in paths[cell][policy]:
                raise ValueError(f"Duplicate decision row {cell} {policy} {day}")
            paths[cell][policy][day] = (float(row["net_return"]),
                                        float(row["risk_free"]),
                                        float(row["turnover"]))
    for cell, policies in paths.items():
        for forecast in FORECASTS:
            policies[forecast, "zero_radius"] = policies[forecast, "nominal"]
        dates = sorted(policies["rolling_mean", "nominal"])
        if any(sorted(policies[p]) != dates for p in policies):
            raise ValueError(f"Different dates in cell {cell}")
    return paths


def write_table(matrix: dict, paths: dict) -> None:
    table = []
    attributions = []
    for confidence in CONFIDENCES:
        for cost in COSTS:
            val = matrix["metrics"][f"validation|{confidence}|{cost}"]
            tst = matrix["metrics"][f"test|{confidence}|{cost}"]
            cell = ("test", confidence, cost)
            dates = sorted(paths[cell]["rolling_mean", "nominal"])
            indices = boot_indices(len(dates))
            for forecast in FORECASTS:
                for rule in RULES:
                    name = f"{forecast}|{rule}"
                    row = {"forecast": forecast, "rule": rule,
                           "cost_bp": cost * 10000, "cvar_confidence": confidence,
                           "status": "exploratory test; original main analysis unchanged"}
                    for prefix, obj in (("validation", val[name]), ("test", tst[name])):
                        for key, value in obj.items():
                            row[f"{prefix}_{key}"] = value
                    a = np.asarray([paths[cell][forecast, rule][day][0] for day in dates])
                    b = np.asarray([paths[cell]["rolling_mean", rule][day][0] for day in dates])
                    net_diff = np.mean(a[indices] - b[indices], axis=1)
                    util_diff = utility(a[indices], confidence) - utility(b[indices], confidence)
                    row["mean_net_return_difference_vs_rolling_same_rule"] = float(np.mean(a - b))
                    row["mean_net_difference_95pct_interval"] = json.dumps(interval(net_diff))
                    row["utility_difference_vs_rolling_same_rule"] = float(utility(a, confidence) - utility(b, confidence))
                    row["utility_difference_95pct_interval"] = json.dumps(interval(util_diff))
                    table.append(row)
                    # Exact descriptive decomposition relative to rolling-mean nominal.
                    base = tst["rolling_mean|nominal"]["mean_minus_lambda_cvar_utility"]
                    forecast_main = tst[f"{forecast}|nominal"]["mean_minus_lambda_cvar_utility"] - base
                    rule_main = tst[f"rolling_mean|{rule}"]["mean_minus_lambda_cvar_utility"] - base
                    total = tst[name]["mean_minus_lambda_cvar_utility"] - base
                    attributions.append({"forecast": forecast, "rule": rule, "cost_bp": cost * 10000,
                                         "cvar_confidence": confidence,
                                         "forecast_effect_at_nominal": forecast_main,
                                         "rule_effect_at_rolling_mean": rule_main,
                                         "interaction": total - forecast_main - rule_main,
                                         "total_utility_difference_vs_rolling_nominal": total})
    for name, rows in (("full_matrix_validation_test.csv", table),
                       ("utility_attribution.csv", attributions)):
        with (OUT / name).open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)


def regime_analysis(paths: dict) -> dict:
    with (ROOT / "data" / "processed" / "uncertainty_regime_by_date.csv").open(newline="") as handle:
        labels = {row["decision_date"]: row["regime"] for row in csv.DictReader(handle)}
    report = {"interpretation": "Existing ex-ante completed-residual ratio; split was inspected after test outcomes, so conditional results are exploratory. Conditional drawdown compounds only holdings in that group, not a continuous investable wealth path.",
              "signal_source": "data/processed/uncertainty_regime_by_date.csv",
              "counts": defaultdict(int), "policy_metrics": {}, "high_minus_low_effect": {}}
    cell = ("test", 0.95, 0.001)
    policies = paths[cell]
    dates = sorted(policies["rolling_mean", "nominal"])
    if set(dates) != set(labels):
        raise ValueError("Uncertainty-regime labels do not match decision dates")
    groups = np.asarray([labels[day] for day in dates])
    for label in groups:
        report["counts"][label] += 1
    indices = boot_indices(len(dates))
    for forecast in FORECASTS:
        for rule in RULES:
            values = np.asarray([policies[forecast, rule][day] for day in dates])
            reference = np.asarray([policies["rolling_mean", rule][day] for day in dates])
            per_group = {}
            for state in ("high", "low"):
                mask = groups == state
                a = values[mask]
                b = reference[mask]
                per_group[state] = conditional_metrics(a[:, 0], a[:, 0] - a[:, 1], a[:, 2], 0.95)
                per_group[state]["utility_difference_vs_rolling_same_rule"] = (
                    float(utility(a[:, 0], 0.95) - utility(b[:, 0], 0.95)))
            report["policy_metrics"][f"{forecast}|{rule}"] = per_group
            if forecast == "rolling_mean":
                continue
            samples = []
            for sampled in indices:
                sampled_group = groups[sampled]
                aa, bb = values[sampled, 0], reference[sampled, 0]
                high = sampled_group == "high"
                low = ~high
                if not high.any() or not low.any():
                    continue
                effect_high = utility(aa[high], 0.95) - utility(bb[high], 0.95)
                effect_low = utility(aa[low], 0.95) - utility(bb[low], 0.95)
                samples.append(float(effect_high - effect_low))
            observed = per_group["high"]["utility_difference_vs_rolling_same_rule"] - per_group["low"]["utility_difference_vs_rolling_same_rule"]
            report["high_minus_low_effect"][f"{forecast}|{rule}"] = {
                "utility_advantage_high_minus_low": observed,
                "paired_calendar_block_95pct_interval": interval(np.asarray(samples))}
    report["counts"] = dict(report["counts"])
    (OUT / "uncertainty_regime_results.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def error_diagnostics(paths: dict) -> dict:
    prediction = {name: by_date_vectors(load_rows(ROOT / "data" / "processed" /
                                              f"{name}_test_predictions.csv"))
                  for name in FORECASTS[:4]}
    dates = sorted(paths["test", 0.95, 0.001]["rolling_mean", "nominal"])
    signal = {row["decision_date"]: row["regime"] for row in
              load_rows(ROOT / "data" / "processed" / "uncertainty_regime_by_date.csv")}
    actual = np.asarray([[float(prediction["rolling_mean"][day][industry]["actual_return_5d"])
                          for industry in INDUSTRIES] for day in dates])
    means = {name: np.asarray([[float(prediction[name][day][industry]["predicted_return_5d"])
                                for industry in INDUSTRIES] for day in dates])
             for name in FORECASTS[:4]}
    means["ml_average"] = np.mean(np.stack([means[name] for name in FORECASTS[1:4]]), axis=0)
    shrink = float(json.loads((OUT / "shrinkage_choice_validation.json").read_text())["selected_shrinkage_weight"])
    means["ml_shrunk"] = (1 - shrink) * means["rolling_mean"] + shrink * means["ml_average"]
    base_err = np.abs(actual - means["rolling_mean"])
    scenarios = {}
    # Date-level realized cross-industry dispersion and rolling-mean policy loss.
    date_dispersion = np.std(actual, axis=1)
    roll_net = np.asarray([paths["test", 0.95, 0.001]["rolling_mean", "nominal"][day][0]
                           for day in dates])
    roll_turnover = np.asarray([paths["test", 0.95, 0.001]["rolling_mean", "nominal"][day][2]
                               for day in dates])
    for label, variable in (("realized_cross_industry_dispersion", date_dispersion),
                            ("rolling_nominal_loss", -roll_net),
                            ("rolling_nominal_turnover", roll_turnover)):
        cuts = np.quantile(variable, [0.25, 0.75])
        scenarios[label] = {"low": variable <= cuts[0], "high": variable >= cuts[1],
                            "cutoffs": cuts.tolist()}
    scenarios["prior_error_state"] = {"low": np.asarray([signal[day] == "low" for day in dates]),
                                      "high": np.asarray([signal[day] == "high" for day in dates]),
                                      "cutoffs": None}
    # Industry groups fixed using training-period target volatility only.
    panel = load_rows(ROOT / "data" / "processed" / "modeling_panel.csv")
    train = defaultdict(list)
    for row in panel:
        if row["split"] == "train":
            train[row["industry"]].append(float(row["target_return_5d"]))
    volatility = sorted((float(np.std(train[industry])), industry) for industry in INDUSTRIES)
    low_ind = {name for _, name in volatility[:5]}
    high_ind = {name for _, name in volatility[5:]}
    index_low = np.asarray([industry in low_ind for industry in INDUSTRIES])
    index_high = ~index_low
    report = {"scope": "Exploratory decision-relevant forecast-error diagnostics on 552 common test decisions",
              "date_groups": {}, "industry_groups": {},
              "industry_training_volatility_order": volatility,
              "cautions": "Realized return dispersion and tail losses are ex-post descriptive groups, not decision-time signals. Rolling-policy turnover is measured at execution. Group analyses and unadjusted intervals were explored after test inspection."}
    indices = boot_indices(len(dates))
    for group_name, spec in scenarios.items():
        report["date_groups"][group_name] = {"cutoffs": spec["cutoffs"], "models": {}}
        for name in FORECASTS:
            difference = np.mean(base_err - np.abs(actual - means[name]), axis=1)
            result = {}
            for state in ("low", "high"):
                mask = spec[state]
                observed = float(np.mean(difference[mask]))
                samples = []
                for sampled in indices:
                    selected = mask[sampled]
                    if selected.any():
                        samples.append(float(np.mean(difference[sampled][selected])))
                result[state] = {"date_count": int(mask.sum()),
                                 "mae_improvement_vs_rolling": observed,
                                 "paired_calendar_block_95pct_interval": interval(np.asarray(samples))}
            report["date_groups"][group_name]["models"][name] = result
    for group_name, col_mask in (("low_training_volatility", index_low),
                                 ("high_training_volatility", index_high)):
        report["industry_groups"][group_name] = {"industries": [INDUSTRIES[i] for i in np.where(col_mask)[0]],
                                                  "models": {}}
        for name in FORECASTS:
            daily = np.mean((base_err - np.abs(actual - means[name]))[:, col_mask], axis=1)
            samples = np.mean(daily[indices], axis=1)
            report["industry_groups"][group_name]["models"][name] = {
                "mae_improvement_vs_rolling": float(np.mean(daily)),
                "paired_calendar_block_95pct_interval": interval(samples)}
    (OUT / "decision_relevant_errors.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main() -> None:
    matrix = json.loads((OUT / "matrix_metrics.json").read_text())
    paths = load_paths()
    write_table(matrix, paths)
    regime = regime_analysis(paths)
    errors = error_diagnostics(paths)
    print(json.dumps({"matrix_cells": len(paths), "regimes": regime["counts"],
                      "diagnostic_groups": list(errors["date_groups"])}, indent=2))


if __name__ == "__main__":
    main()
