"""Paired moving-block bootstrap intervals for saved DRO test decisions.

Run: .venv/bin/python src/dro_uncertainty.py
Uses the already saved policies; never changes a model or portfolio setting.
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DECISIONS = ROOT / "data" / "processed" / "dro_test_decisions.csv"
COMPARISON = ROOT / "reports" / "dro_test_comparison.json"
OUTPUT = ROOT / "reports" / "dro_paired_bootstrap_intervals.json"
N_REPLICATIONS = 2000
BLOCK_LENGTH = 12  # 12 nonoverlapping five-day holdings, about one quarter
SEED = 2026
CONFIDENCE = 0.95
RISK_AVERSION = 0.5


def realized_utility(returns: np.ndarray) -> np.ndarray:
    """Mean net return minus lambda times mean of worst ceil(5% n) losses."""
    size = returns.shape[-1]
    tail_size = max(1, math.ceil((1 - CONFIDENCE) * size))
    losses = -returns
    worst = np.partition(losses, size - tail_size, axis=-1)[..., -tail_size:]
    return np.mean(returns, axis=-1) - RISK_AVERSION * np.mean(worst, axis=-1)


def main() -> None:
    with DECISIONS.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    by_policy: dict[str, dict[str, float]] = defaultdict(dict)
    for row in rows:
        by_policy[row["policy"]][row["decision_date"]] = float(row["net_five_day_return"])
    dates = sorted(by_policy["equal_weight"])
    if any(sorted(items) != dates for items in by_policy.values()):
        raise ValueError("Policies have different decision dates")
    count = len(dates)
    rng = np.random.default_rng(SEED)
    blocks_needed = math.ceil(count / BLOCK_LENGTH)
    starts = rng.integers(0, count - BLOCK_LENGTH + 1, size=(N_REPLICATIONS, blocks_needed))
    indices = (starts[..., None] + np.arange(BLOCK_LENGTH)).reshape(N_REPLICATIONS, -1)[:, :count]
    arrays = {name: np.array([items[day] for day in dates]) for name, items in by_policy.items()}
    report = {
        "method": "Paired moving-block bootstrap over the same chronological five-day decisions for every policy",
        "replications": N_REPLICATIONS,
        "block_length_decisions": BLOCK_LENGTH,
        "seed": SEED,
        "confidence_interval": "2.5th and 97.5th percentiles; descriptive, no multiple-comparison adjustment",
        "utility": "Mean net five-day return minus 0.5 times mean worst-ceil(5% of n) five-day losses",
        "decision_count": count,
        "comparisons": {},
    }
    comparisons = []
    for model in ("rolling_mean", "ridge", "random_forest", "mlp"):
        nominal = f"{model}_nominal"
        for grid_index in (1, 2, 3, 4):
            fixed = f"{model}_fixed_grid_{grid_index}"
            adaptive = f"{model}_adaptive_grid_{grid_index}"
            comparisons.extend([(fixed, nominal), (adaptive, nominal), (adaptive, fixed)])
    for candidate, reference in comparisons:
        a, b = arrays[candidate], arrays[reference]
        paired_diff = a[indices] - b[indices]
        mean_samples = np.mean(paired_diff, axis=1)
        utility_samples = realized_utility(a[indices]) - realized_utility(b[indices])
        report["comparisons"][f"{candidate}__vs__{reference}"] = {
            "mean_net_five_day_return_difference": float(np.mean(a - b)),
            "mean_difference_95_percent_interval": np.quantile(mean_samples, [.025, .975]).tolist(),
            "realized_utility_difference": float(realized_utility(a) - realized_utility(b)),
            "utility_difference_95_percent_interval": np.quantile(utility_samples, [.025, .975]).tolist(),
        }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"decision_count": count, "comparisons": len(comparisons),
                      "rolling_mean_fixed_grid_1_vs_nominal":
                      report["comparisons"]["rolling_mean_fixed_grid_1__vs__rolling_mean_nominal"]}, indent=2))


if __name__ == "__main__":
    main()
