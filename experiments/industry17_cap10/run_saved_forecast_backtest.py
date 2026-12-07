"""Run 17-industry 10% cap decisions using byte-identical saved forecasts.

This sensitivity does not refit forecasting models or reselect any parameter.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "industry17_cap20"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    select = load(HERE / "01_fit_and_select.py", "cap10_select")
    test = load(HERE / "02_test_evaluate.py", "cap10_test")
    params_file = HERE / "frozen_params.json"
    assert digest(params_file) == (HERE / "frozen_params.sha256").read_text().strip()
    params = json.loads(params_file.read_text())
    assert params["asset_cap"] == select.ASSET_CAP == .10
    assert params["dro_radius"] == json.loads((PARENT / "frozen_params.json").read_text())["dro_radius"]
    for name, expected in params["selection_inputs_sha256"].items():
        assert digest(HERE / "data" / name) == expected
    assert digest(HERE / "test_forecasts.csv") == digest(PARENT / "test_forecasts.csv")
    assert digest(HERE / "validation_forecasts.csv") == digest(PARENT / "validation_forecasts.csv")

    panel = select.build_panel(select.read_daily(test.FULL_RETURNS), select.read_vix(test.FULL_VIX))
    assert panel["daily_dates"][-1] == "2026-09-30"
    forecasts = json.loads((HERE / "test_forecast_results.json").read_text())["periods"]
    import csv
    def read_csv(path):
        with path.open(newline="") as stream:
            return list(csv.DictReader(stream))
    all_rows = read_csv(HERE / "validation_forecasts.csv") + read_csv(HERE / "test_forecasts.csv")
    decision = {}
    for period in ("combined_2015_2026", "historical_2015_2025", "short_2026"):
        decision[period] = test.backtest(panel, all_rows, params, select, period,
                                         params["base_cost"], primary=True)
    (HERE / "test_decision_results.json").write_text(json.dumps(decision, indent=2) + "\n")
    costs = []
    for cost in (0, .0005, .001, .0025):
        costs.append(test.backtest(panel, all_rows, params, select,
                                   "combined_2015_2026", cost, primary=False))
    (HERE / "cost_sensitivity_results.json").write_text(json.dumps(costs, indent=2) + "\n")
    comparison = test.compare_to_ten(forecasts, decision)
    (HERE / "comparison_to_10industry.json").write_text(json.dumps(comparison, indent=2) + "\n")
    test.write_report(params, forecasts, decision, costs, comparison)
    assert digest(HERE / "test_forecasts.csv") == digest(PARENT / "test_forecasts.csv")
    print(json.dumps({"decisions": {p: x["decision_count"] for p, x in decision.items()},
                      "group_relaxations": decision["combined_2015_2026"]["group_cap_relaxations"]},
                     indent=2), flush=True)


if __name__ == "__main__":
    main()
