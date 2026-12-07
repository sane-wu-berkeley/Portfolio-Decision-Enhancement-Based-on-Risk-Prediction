"""Exploratory CVaR confidence sensitivity at the representative 20% cap."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def module(file, name):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def read(file):
    with file.open(newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    mod = module("01_fit_and_select.py", "risk_select")
    engine = module("decision_engine.py", "risk_backtest")
    params = json.loads((HERE / "frozen_params.json").read_text())
    mod.ASSET_CAP = .20
    panel = mod.build_panel(mod.read_daily(HERE / "data/mixed_returns_through_2026_09.csv"),
                            mod.read_vix(HERE / "data/VIXCLS_through_2026_09.csv"))
    forecasts = read(HERE / "validation_forecasts.csv") + read(HERE / "test_forecasts.csv")
    results = {}
    for alpha in (.90, .99):
        mod.CVaR_ALPHA = alpha
        adjusted = {**params, "asset_cap": .20, "cvar_alpha": alpha}
        results[str(alpha)] = engine.backtest(panel, forecasts, adjusted, mod,
            "combined_2015_2026", params["base_cost"], primary=False, include_group=False)
    base = json.loads((HERE / "cap20/decision_results.json").read_text())["combined_2015_2026"]
    results["0.95"] = {"metrics": {key: base["metrics"][key] for key in
        ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge")},
        "decision_count": base["decision_count"], "cost": base["cost"]}
    (HERE / "CVaR_SENSITIVITY.json").write_text(json.dumps({
        "scope": "20% single-asset cap, combined 2015-2026, 10 bp, four core policies",
        "alpha_0_95": "Main run", "alpha_0_90_and_0_99": "Exploratory, no retuning of forecast or DRO radius",
        "results": results}, indent=2) + "\n")
    lines = ["# CVaR confidence sensitivity at the 20% cap", "",
        "The forecast paths, dates, 10 bp cost, 20% cap, and validation-selected DRO radius stay fixed. Only the optimizer's CVaR confidence changes. The 0.90 and 0.99 settings are exploratory; 0.95 is the main run. Observed CVaR in the table is measured at the same level as the corresponding optimizer, so compare within a row when assessing tail loss.", "",
        "| CVaR confidence | Equal wealth | Nominal Ridge wealth | DRO Ridge wealth | Nominal observed CVaR | DRO observed CVaR |",
        "|---:|---:|---:|---:|---:|---:|"]
    for alpha in (.90,.95,.99):
        item = results[str(alpha)]["metrics"]
        lines.append(f"| {alpha:.2f} | {item['equal']['terminal_wealth']:.3f} | {item['nominal_ridge']['terminal_wealth']:.3f} | {item['dro_ridge']['terminal_wealth']:.3f} | {100*item['nominal_ridge']['cvar_95_net_loss']:.3f}% | {100*item['dro_ridge']['cvar_95_net_loss']:.3f}% |")
    lines += ["", "The 0.99 tail estimate uses very few decisions and is especially noisy. The 1Y/10Y Treasury return series are approximations, so the sensitivity is not evidence of executable bond performance.", ""]
    (HERE / "CVaR_SENSITIVITY.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
