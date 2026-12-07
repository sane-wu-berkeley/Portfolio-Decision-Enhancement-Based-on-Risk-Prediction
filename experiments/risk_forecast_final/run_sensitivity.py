"""Re-optimize fixed nominal and selected-radius DRO across prespecified settings."""
from __future__ import annotations

import json
from pathlib import Path

from run_decisions import backtest, inputs

HERE = Path(__file__).resolve().parent


def main() -> None:
    selected = json.loads((HERE / "validation_decision_results.json").read_text())["selected_radius"]
    risk, returns, daily, rf = inputs()
    rows = []
    settings = [(0.95, x) for x in (0.0, 0.0005, 0.001, 0.0025)] + [(0.90, 0.001)]
    for alpha, cost in settings:
        for period in ("test", "holdout"):
            report = backtest(period, risk, returns, daily, rf, alpha=alpha, cost=cost,
                              focused_radius=selected)
            for policy, metrics in report["metrics"].items():
                rows.append({"period": period, "alpha": alpha, "cost": cost,
                             "policy": policy, **metrics})
    (HERE / "sensitivity_results.json").write_text(json.dumps(
        {"selected_radius": selected, "results": rows,
         "note": "These are reoptimized matched runs, not policy changes selected on test outcomes."},
        indent=2) + "\n")
    print(f"Wrote {len(rows)} sensitivity rows")


if __name__ == "__main__":
    main()
