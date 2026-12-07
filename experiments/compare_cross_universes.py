"""Descriptive comparison of the completed 13- and 20-asset experiments."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = {"10 industries + 3": HERE / "cross_asset_10plus3/RESULTS.json",
         "17 industries + 3": HERE / "cross_asset_17plus3/RESULTS.json"}
CAPS = ("cap10", "cap15", "cap20", "cap30", "no_cap")
EQUITY = {
    "10 industries + 3": {
        "cap10": HERE / "industry10_cap10/decision_results.json",
        "cap15": HERE / "clean_re_run/test_decision_results.json",
        "cap20": HERE / "industry10_cap_sensitivity/cap20/decision_results.json",
        "cap30": HERE / "industry10_cap_sensitivity/cap30/decision_results.json",
        "no_cap": HERE / "industry10_cap_sensitivity/no_cap/decision_results.json"},
    "17 industries + 3": {
        "cap10": HERE / "industry17_cap10/test_decision_results.json",
        "cap15": HERE / "industry17_cap15/test_decision_results.json",
        "cap20": HERE / "industry17_cap20/test_decision_results.json",
        "cap30": HERE / "industry17_cap30/test_decision_results.json",
        "no_cap": HERE / "industry17_no_cap/test_decision_results.json"}}


def main():
    results = {name: json.loads(path.read_text()) for name, path in CASES.items()}
    lines = ["# Exploratory cross-asset universe comparison", "",
        "Both experiments add the same approximate 1-year and 10-year Treasury returns and gold spot price returns to different Kenneth French industry partitions. They use the same 6,725 aligned source dates, temporal protocol, cost grid, CVaR level, scenario count, model families, and per-asset cap choices. Each universe selected its own forecast settings and 20%-cap DRO radius on pre-2015 training/validation data. Because the equity partitions and fitted models differ, the rows below are descriptive and do not isolate a causal effect of adding industries.", "",
        "## Forecasts", "",
        "| Universe | Trailing-5d test MAE | Ridge test MAE | Best test MAE | Validation-selected DRO radius |",
        "|---|---:|---:|---:|---:|"]
    for name, result in results.items():
        f = result["forecast"]["combined_2015_2026"]["metrics"]["all"]
        best = min(f, key=lambda model: f[model]["mae"])
        lines.append(f"| {name} | {100*f['trailing_5d']['mae']:.3f}% | {100*f['ridge']['mae']:.3f}% | {best}: {100*f[best]['mae']:.3f}% | {result['validation_selected_parameters']['dro_radius']} |")
    lines += ["", "The lowest test MAE in this table is descriptive only; it was not used to reselect a forecast model.", "", "## Combined 2015–September 2026 at 10 bp", "",
              "Wealth starts at one; CVaR is observed worst-5% five-day net loss.", "",
              "| Universe | Cap | Equal wealth | Nominal Ridge wealth | DRO Ridge wealth | Nominal CVaR | DRO CVaR |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for name, result in results.items():
        for cap in CAPS:
            m = result["decision"][cap]["combined_2015_2026"]["metrics"]
            lines.append(f"| {name} | {cap} | {m['equal']['terminal_wealth']:.3f} | {m['nominal_ridge']['terminal_wealth']:.3f} | {m['dro_ridge']['terminal_wealth']:.3f} | {100*m['nominal_ridge']['cvar_95_net_loss']:.3f}% | {100*m['dro_ridge']['cvar_95_net_loss']:.3f}% |")
    lines += ["", "## Equity-only references at the same nominal cap", "",
              "These are earlier saved equity-only runs. Assets, fitted models, scenarios, and in some cases selected DRO radii differ, so the table is descriptive. Equal-weight portfolios also differ because they average a different number of assets.", "",
              "| Equity partition | Cap | Equity-only nominal Ridge wealth | Mixed nominal Ridge wealth | Equity-only nominal CVaR | Mixed nominal CVaR |",
              "|---|---|---:|---:|---:|---:|"]
    for name, result in results.items():
        for cap in CAPS:
            old = json.loads(EQUITY[name][cap].read_text())["combined_2015_2026"]["metrics"]["nominal_ridge"]
            new = result["decision"][cap]["combined_2015_2026"]["metrics"]["nominal_ridge"]
            lines.append(f"| {name.split(' + ')[0]} | {cap} | {old['terminal_wealth']:.3f} | {new['terminal_wealth']:.3f} | {100*old['cvar_95_net_loss']:.3f}% | {100*new['cvar_95_net_loss']:.3f}% |")
    lines += ["", "Read the [13-asset details](cross_asset_10plus3/CAP_COMPARISON.md), [20-asset details](cross_asset_17plus3/CAP_COMPARISON.md), and [source audit](cross_asset_feasibility/cross_asset_audit.json). The Treasury returns are yield approximations, the gold price source changes around 2015, costs are assumed, and later-period results remain exploratory. No existing equity-only experiment was modified.", ""]
    (HERE / "CROSS_ASSET_UNIVERSE_COMPARISON.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
