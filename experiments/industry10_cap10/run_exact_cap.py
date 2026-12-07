"""Exact 10-industry 10% cap result and matched exploratory comparisons."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCE = ROOT / "clean_re_run"
OTHER = ROOT / "industry10_cap_sensitivity"
POLICIES = ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge",
            "nominal_gradient_boosting", "nominal_mlp", "nominal_lasso", "nominal_pca")
PERIODS = ("combined_2015_2026", "historical_2015_2025", "short_2026")


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wealth(x):
    return np.exp(np.log1p(x).sum(axis=-1))


def cvar(x):
    tail = math.ceil(.05 * x.shape[-1])
    return np.partition(-x, -tail, axis=-1)[..., -tail:].mean(axis=-1)


def interval(point, draws):
    low, high = np.quantile(draws, [.025, .975])
    return {"estimate": float(point), "lower_95": float(low), "upper_95": float(high),
            "excludes_zero": bool(low > 0 or high < 0)}


def main():
    params = json.loads((SOURCE / "frozen_params.json").read_text())
    assert params["asset_cap"] == .15
    params["asset_cap"] = .10
    params["cap_sensitivity_note"] = "Exact feasible-set identity: ten weights <=10% summing to one are all 10%."
    (HERE / "params.json").write_text(json.dumps(params, indent=2) + "\n")
    saved = json.loads((SOURCE / "test_decision_results.json").read_text())
    decision = {}
    for period in PERIODS:
        equal = saved[period]["metrics"]["equal"]
        decision[period] = {"period": period, "cap": .10, "cost": .001,
                            "first_decision": saved[period]["first_decision"],
                            "last_exit": saved[period]["last_exit"],
                            "decision_count": saved[period]["decision_count"],
                            "metrics": {policy: dict(equal) for policy in POLICIES}}
        base = [row for row in read_csv(SOURCE / f"{period}_decisions.csv")
                if row["policy"] == "equal"]
        assert len(base) == saved[period]["decision_count"]
        rows = []
        for row in base:
            for policy in POLICIES:
                copy = dict(row)
                copy["policy"] = policy
                copy["group_cap_used"] = ""
                rows.append(copy)
        write_csv(HERE / f"{period}_decisions.csv", rows)
    (HERE / "decision_results.json").write_text(json.dumps(decision, indent=2) + "\n")
    source_costs = json.loads((SOURCE / "cost_sensitivity_results.json").read_text())
    costs = [{**item, "cap": .10, "metrics": {policy: dict(item["metrics"]["equal"])
              for policy in POLICIES}} for item in source_costs]
    (HERE / "cost_sensitivity_results.json").write_text(json.dumps(costs, indent=2) + "\n")

    cases = {"10%": HERE, "15%": SOURCE,
             "20%": OTHER / "cap20", "30%": OTHER / "cap30", "none": OTHER / "no_cap"}
    summaries = {case: decision if case == "10%" else json.loads(
        (folder / ("test_decision_results.json" if case == "15%" else "decision_results.json")).read_text())
        for case, folder in cases.items()}
    paths = {}
    dates = None
    for case, folder in cases.items():
        raw = read_csv(folder / "combined_2015_2026_decisions.csv")
        by = {policy: {} for policy in POLICIES}
        for row in raw:
            if row["policy"] in by:
                by[row["policy"]][row["decision_date"]] = row
        current = sorted(by["equal"])
        if dates is not None:
            assert current == dates
        dates = current
        assert all(set(group) == set(dates) for group in by.values())
        paths[case] = {policy: np.array([float(by[policy][day]["net_five_day_return"])
                                          for day in dates]) for policy in POLICIES}
        for policy in POLICIES:
            assert np.isclose(wealth(paths[case][policy]),
                summaries[case]["combined_2015_2026"]["metrics"][policy]["terminal_wealth"], atol=1e-8)
    assert len(dates) == 590
    rng = np.random.default_rng(20261207)
    starts = rng.integers(0, len(dates), size=(5000, math.ceil(len(dates)/12)))
    idx = ((starts[:, :, None] + np.arange(12)) % len(dates)).reshape(5000, -1)[:, :len(dates)]
    comparisons = {}
    for second in ("15%", "20%", "30%", "none"):
        comparisons["10%_minus_" + second] = {}
        for policy in POLICIES:
            a, b = paths["10%"][policy], paths[second][policy]
            comparisons["10%_minus_" + second][policy] = {
                "wealth_difference": interval(wealth(a)-wealth(b), wealth(a[idx])-wealth(b[idx])),
                "cvar_difference": interval(cvar(a)-cvar(b), cvar(a[idx])-cvar(b[idx]))}
    out = {"method": {"identity": "The feasible portfolio is uniquely w_i=0.10 for all 10 industries; no optimizer or forecast model is rerun.",
                      "bootstrap": "5000 paired circular moving-block draws of 12 decisions, 95% percentile",
                      "exploratory": True,
                      "forecast_sha256": digest(SOURCE / "test_forecasts.csv"), "decisions": len(dates)},
           "point_metrics": {case: summaries[case]["combined_2015_2026"] for case in cases},
           "comparisons": comparisons, "cost_sensitivity": {case: costs if case == "10%" else json.loads(
               (folder / "cost_sensitivity_results.json").read_text()) for case, folder in cases.items()}}
    (HERE / "RESULTS.json").write_text(json.dumps(out, indent=2) + "\n")
    lines = ["# 10-industry 10% cap: exact result", "",
             "With ten nonnegative industry weights summing to one and each at most 10%, the only feasible portfolio is 10% in every industry. Thus **all eight forecast/decision policies coincide exactly with the equal-weight policy**. This is an exact constraint result, not evidence that their forecasts became equally accurate. The requested cluster constraint is excluded here, matching the previous 10-industry cap sensitivities. The DRO radius stays fixed at its original 15%-cap validation value. All later-period comparisons are exploratory.", "",
             "## Combined 2015–2026 outcomes at 10 bp", "",
             "| Cap | Equal / nominal Ridge / DRO Ridge wealth | CVaR | Mean turnover |",
             "|---|---:|---:|---:|"]
    for case in cases:
        d = summaries[case]["combined_2015_2026"]["metrics"]
        if case == "10%":
            m = d["equal"]
            lines.append(f"| {case}, all policies | {m['terminal_wealth']:.3f} | {100*m['cvar_95_net_loss']:.3f}% | {m['mean_l1_turnover']:.3f} |")
        else:
            for policy in ("nominal_ridge", "dro_ridge"):
                m = d[policy]
                lines.append(f"| {case}, {policy} | {m['terminal_wealth']:.3f} | {100*m['cvar_95_net_loss']:.3f}% | {m['mean_l1_turnover']:.3f} |")
    lines += ["", "## Calendar slices at 10 bp", "",
              "Each slice restarts wealth at one; the 2026 check is short and ends in September.", "",
              "| Period | 10% wealth, all policies | 10% CVaR | Decisions |",
              "|---|---:|---:|---:|"]
    for period in PERIODS[1:]:
        item = decision[period]
        m = item["metrics"]["equal"]
        lines.append(f"| {period} | {m['terminal_wealth']:.3f} | {100*m['cvar_95_net_loss']:.3f}% | {item['decision_count']} |")
    lines += ["", "## Cost sensitivity", "",
              "All policies are equal-weight at every cost because the feasible set has one portfolio.", "",
              "| Assumed cost | 10% terminal wealth | 10% CVaR |",
              "|---|---:|---:|"]
    for item in costs:
        m = item["metrics"]["equal"]
        lines.append(f"| {item['cost']*10000:.0f} bp | {m['terminal_wealth']:.3f} | {100*m['cvar_95_net_loss']:.3f}% |")
    lines += ["", "## Paired 10%-minus-15% intervals at 10 bp", "",
              "Positive wealth favors the 10% cap; negative CVaR indicates lower tail loss. Intervals are conditional on saved paths and do not undo earlier test inspection.", "",
              "| Policy | Wealth difference [95% interval] | CVaR difference, pp [95% interval] |",
              "|---|---:|---:|"]
    for policy in ("nominal_trailing", "nominal_ridge", "dro_ridge"):
        pair = comparisons["10%_minus_15%"][policy]
        a, b = pair["wealth_difference"], pair["cvar_difference"]
        lines.append(f"| {policy} | {a['estimate']:+.3f} [{a['lower_95']:+.3f}, {a['upper_95']:+.3f}] | "
                     f"{100*b['estimate']:+.3f} [{100*b['lower_95']:+.3f}, {100*b['upper_95']:+.3f}] |")
    lines += ["", "The saved `RESULTS.json` contains all eight policies, comparisons with 15%/20%/30%/no cap, the three calendar slices, and the 0/5/10/25 bp cost grid. The 2026 check ends in September. French industry portfolios are research constructs and costs are assumed.", ""]
    (HERE / "CAP_COMPARISON.md").write_text("\n".join(lines))
    (HERE / "README.md").write_text("# 10-industry 10% cap sensitivity\n\nRun `run_exact_cap.py` with the project virtual environment. The exact feasible-set result reuses saved equal-weight paths and verifies matched dates and wealth against all prior cap runs. See `CAP_COMPARISON.md` and `RESULTS.json`.\n")
    print(json.dumps({"unique_weight": .1, "combined_wealth": decision["combined_2015_2026"]["metrics"]["equal"]["terminal_wealth"],
                      "decisions": len(dates)}, indent=2))


if __name__ == "__main__":
    main()
