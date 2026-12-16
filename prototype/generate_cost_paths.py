"""Rebuild saved cost-sensitivity decision paths without altering source experiments.

Only the four policies in each saved cost-sensitivity summary are regenerated.
Every terminal-wealth, CVaR, and turnover figure is checked against the
original summary before its per-date CSV is kept. Run with the project venv:

    .venv/bin/python prototype/generate_cost_paths.py --universe 10
    .venv/bin/python prototype/generate_cost_paths.py --universe 17
    .venv/bin/python prototype/generate_cost_paths.py --universe 10+3
    .venv/bin/python prototype/generate_cost_paths.py --universe 17+3
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"
OUT = ROOT / "prototype" / "cost_paths"
COSTS = (0, 5, 25)
CAPS = ("10", "15", "20", "30", "none")
POLICIES = ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge")
PERIOD = "combined_2015_2026"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rows(path: Path) -> list[dict]:
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def folder(universe: str, cap: str) -> Path:
    if universe == "10":
        return EXP / ({"10": "industry10_cap10", "15": "clean_re_run",
                       "20": "industry10_cap_sensitivity/cap20",
                       "30": "industry10_cap_sensitivity/cap30",
                       "none": "industry10_cap_sensitivity/no_cap"}[cap])
    if universe == "17":
        return EXP / ("industry17_no_cap" if cap == "none" else f"industry17_cap{cap}")
    return EXP / f"cross_asset_{'10plus3' if universe == '10+3' else '17plus3'}" / (
        "no_cap" if cap == "none" else f"cap{cap}")


def reference(universe: str, cap: str, bp: int) -> dict:
    values = json.loads((folder(universe, cap) / "cost_sensitivity_results.json").read_text())
    return next(v for v in values if round(10000 * v["cost"]) == bp)["metrics"]


def check(result: dict, original: dict, path: Path) -> None:
    df = pd.read_csv(path)
    if set(df.policy) != set(POLICIES):
        raise ValueError(f"Missing policy in {path}")
    for policy in POLICIES:
        actual = result[policy]
        saved = original[policy]
        for key, tolerance in (("terminal_wealth", 2e-5),
                               ("cvar_95_net_loss", 2e-7),
                               ("mean_l1_turnover", 2e-7)):
            if abs(actual[key] - saved[key]) > tolerance:
                raise ValueError(f"{path}: {policy} {key}: {actual[key]} versus {saved[key]}")
        sub = df.loc[df.policy == policy].sort_values("exit_date")
        terminal = float(np.prod(1 + sub.net_five_day_return.to_numpy()))
        if abs(terminal - saved["terminal_wealth"]) > 2e-5:
            raise ValueError(f"Per-date path did not reproduce saved wealth: {path}: {policy}")


def exact_ten_cap(bp: int, path: Path) -> dict:
    """At 10% for ten assets the only feasible weights are 1/10 each."""
    base = pd.read_csv(folder("10", "10") / f"{PERIOD}_decisions.csv")
    base = base.loc[base.policy == "equal"].copy()
    gross = (1 + base.net_five_day_return) / (1 - .001 * base.turnover_l1)
    base["net_five_day_return"] = gross * (1 - bp / 10000 * base.turnover_l1) - 1
    base = pd.concat([base.assign(policy=p) for p in POLICIES], ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    base.to_csv(path, index=False)
    net = base.loc[base.policy == "equal", "net_five_day_return"].to_numpy()
    turnover = base.loc[base.policy == "equal", "turnover_l1"].to_numpy()
    tail = max(1, int(np.ceil(.05 * len(net))))
    metrics = {"terminal_wealth": float(np.prod(1 + net)),
               "cvar_95_net_loss": float(np.sort(-net)[-tail:].mean()),
               "mean_l1_turnover": float(turnover.mean())}
    return {p: metrics for p in POLICIES}


def run_ten(cap: str, bp: int, path: Path) -> dict:
    if cap == "10":
        return exact_ten_cap(bp, path)
    source = EXP / "clean_re_run"
    engine = load(EXP / "industry10_cap_sensitivity/run_cap_sensitivity.py", "ten_cost_engine")
    params = json.loads((source / "frozen_params.json").read_text())
    assets = ("NoDur", "Durbl", "Manuf", "Enrgy", "HiTec", "Telcm",
              "Shops", "Hlth", "Utils", "Other")
    daily = rows(engine.RETURNS)
    forecasts = engine.grouped_forecasts(rows(source / "validation_forecasts.csv") +
                                         rows(source / "test_forecasts.csv"), assets)
    bound = None if cap == "none" else int(cap) / 100
    result = engine.run_period(daily, forecasts, params, assets, PERIOD, bound,
                               bp / 10000, save_path=path, policies=POLICIES)
    return result["metrics"]


def run_seventeen(cap: str, bp: int, path: Path) -> dict:
    source = folder("17", cap)
    select = load(source / "01_fit_and_select.py", f"select17_{cap}")
    engine = load(EXP / "industry17_cap15/02_test_evaluate.py", "seventeen_cost_engine")
    params = json.loads((source / "frozen_params.json").read_text())
    panel = select.build_panel(select.read_daily(engine.FULL_RETURNS),
                               select.read_vix(engine.FULL_VIX))
    forecasts = rows(source / "validation_forecasts.csv") + rows(source / "test_forecasts.csv")
    result = engine.backtest(panel, forecasts, params, select, PERIOD, bp / 10000,
                             primary=False, save_path=path)
    return result["metrics"]


def run_mixed(universe: str, cap: str, bp: int, path: Path) -> dict:
    source = EXP / f"cross_asset_{'10plus3' if universe == '10+3' else '17plus3'}"
    select = load(source / "01_fit_and_select.py", f"select_{universe.replace('+', '_')}")
    engine = load(source / "decision_engine.py", f"decision_{universe.replace('+', '_')}")
    params = json.loads((source / "frozen_params.json").read_text())
    select.ASSET_CAP = 1.0 if cap == "none" else int(cap) / 100
    params = {**params, "asset_cap": select.ASSET_CAP}
    panel = select.build_panel(select.read_daily(source / "data/mixed_returns_through_2026_09.csv"),
                               select.read_vix(source / "data/VIXCLS_through_2026_09.csv"))
    forecasts = rows(source / "validation_forecasts.csv") + rows(source / "test_forecasts.csv")
    result = engine.backtest(panel, forecasts, params, select, PERIOD, bp / 10000,
                             primary=False, include_group=False, save_path=path)
    return result["metrics"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--universe", choices=("10", "17", "10+3", "17+3"), required=True)
    args = parser.parse_args()
    universe = args.universe
    audit = []
    for cap in CAPS:
        for bp in COSTS:
            path = OUT / universe / ("no_cap" if cap == "none" else f"cap{cap}") / f"{PERIOD}_{bp:02}bp_decisions.csv"
            if path.exists():
                print(f"Checking existing {path}", flush=True)
                # Existing files are only trusted after all saved-summary checks pass.
                df = pd.read_csv(path)
                report = {}
                for p in POLICIES:
                    x = df.loc[df.policy == p]
                    net = x.net_five_day_return.to_numpy()
                    tail = max(1, int(np.ceil(.05 * len(net))))
                    report[p] = {"terminal_wealth": float(np.prod(1 + net)),
                                 "cvar_95_net_loss": float(np.sort(-net)[-tail:].mean()),
                                 "mean_l1_turnover": float(x.turnover_l1.mean())}
            else:
                print(f"Building {universe} cap={cap} cost={bp}bp", flush=True)
                path.parent.mkdir(parents=True, exist_ok=True)
                try:
                    if universe == "10":
                        report = run_ten(cap, bp, path)
                    elif universe == "17":
                        report = run_seventeen(cap, bp, path)
                    else:
                        report = run_mixed(universe, cap, bp, path)
                except Exception:
                    path.unlink(missing_ok=True)
                    raise
            check(report, reference(universe, cap, bp), path)
            audit.append({"universe": universe, "cap": cap, "cost_bp": bp,
                          "rows": int(len(pd.read_csv(path))), "path": str(path.relative_to(ROOT)),
                          "status": "matched_saved_summary"})
            (OUT / universe / "AUDIT.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(f"Completed {len(audit)} cost paths for {universe}", flush=True)


if __name__ == "__main__":
    main()
