"""Matched 10/15/20/30% and no-cap decisions using frozen mixed forecasts."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAPS = {"cap10": .10, "cap15": .15, "cap20": .20, "cap30": .30, "no_cap": None}
PERIODS = ("combined_2015_2026", "historical_2015_2025", "short_2026")
COSTS = (0, .0005, .001, .0025)


def load(filename, name):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    mod = load("01_fit_and_select.py", "mixed_select")
    engine = load("decision_engine.py", "mixed_decision")
    frozen_path = HERE / "frozen_params.json"
    if sha(frozen_path) != (HERE / "frozen_params.sha256").read_text().strip():
        raise ValueError("Frozen settings changed")
    frozen = json.loads(frozen_path.read_text())
    if frozen["asset_count"] != mod.N_ASSETS:
        raise ValueError("Asset count mismatch")
    for name, expected in frozen["selection_inputs_sha256"].items():
        if sha(HERE / "data" / name) != expected:
            raise ValueError("Restricted source changed")
    inputs = {name: sha(HERE / name) for name in ("validation_forecasts.csv", "test_forecasts.csv")}
    panel = mod.build_panel(mod.read_daily(HERE / "data/mixed_returns_through_2026_09.csv"),
                            mod.read_vix(HERE / "data/VIXCLS_through_2026_09.csv"))
    forecasts = rows(HERE / "validation_forecasts.csv") + rows(HERE / "test_forecasts.csv")
    grouped = mod.read_grouped(forecasts)
    assert all(len(group) == mod.N_ASSETS for group in grouped.values())
    for label, cap in CAPS.items():
        folder = HERE / label
        folder.mkdir(exist_ok=True)
        mod.ASSET_CAP = 1.0 if cap is None else cap
        params = {**frozen, "asset_cap": cap,
                  "cap_note": "Single-asset cap applies to every industry, Cash1Y, Bond10Y, and Gold. Model choices and radius held fixed across caps.",
                  "group_constraint": label != "no_cap"}
        (folder / "params.json").write_text(json.dumps(params, indent=2) + "\n")
        decision = {}
        for period in PERIODS:
            decision[period] = engine.backtest(panel, forecasts, {**params, "asset_cap": mod.ASSET_CAP},
                mod, period, frozen["base_cost"], primary=True, include_group=label != "no_cap")
            (HERE / f"{period}_decisions.csv").replace(folder / f"{period}_decisions.csv")
        (folder / "decision_results.json").write_text(json.dumps(decision, indent=2) + "\n")
        sensitivity = []
        for cost in COSTS:
            if cost == frozen["base_cost"]:
                baseline = decision["combined_2015_2026"]
                sensitivity.append({**baseline, "metrics": {key: baseline["metrics"][key]
                    for key in ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge")}})
            else:
                sensitivity.append(engine.backtest(panel, forecasts, {**params, "asset_cap": mod.ASSET_CAP},
                    mod, "combined_2015_2026", cost, primary=False, include_group=False))
        (folder / "cost_sensitivity_results.json").write_text(json.dumps(sensitivity, indent=2) + "\n")
        assert {name: sha(HERE / name) for name in inputs} == inputs
        print(f"Completed {label} for {mod.N_ASSETS} assets", flush=True)
    (HERE / "CAP_RUN_MANIFEST.json").write_text(json.dumps({"forecast_input_sha256": inputs,
        "caps": CAPS, "base_cost": frozen["base_cost"], "cost_grid": COSTS,
        "radius_selected_at_cap": .20, "selected_radius": frozen["dro_radius"],
        "common_dates": True, "no_cap_group_constraint": False,
        "source_data_caveat": "Bond returns are yield approximations; gold price source changes around 2015."}, indent=2) + "\n")


if __name__ == "__main__":
    main()
