"""Exact 1/17-cap sensitivity on the frozen 17-industry experiment."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCE = ROOT / "industry17_cap10"
CASES = {"1/17": HERE, "10%": SOURCE, "15%": ROOT / "industry17_cap15",
         "20%": ROOT / "industry17_cap20", "30%": ROOT / "industry17_cap30",
         "none": ROOT / "industry17_no_cap"}
PERIODS = ("combined_2015_2026", "historical_2015_2025", "short_2026")
POLICIES = ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge",
            "nominal_gradient_boosting", "nominal_mlp", "nominal_lasso", "nominal_pca",
            "group_nominal", "group_dro")
COMMON = POLICIES[:8]
CAP = 1 / 17
N_BOOT = 5000
BLOCK = 12


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wealth(x):
    return float(np.exp(np.log1p(x).sum(axis=-1)))


def cvar(x):
    tail = math.ceil(.05 * x.shape[-1])
    return np.partition(-x, -tail, axis=-1)[..., -tail:].mean(axis=-1)


def interval(point, draws):
    lo, hi = np.quantile(draws, [.025, .975])
    return {"estimate": float(point), "lower_95": float(lo), "upper_95": float(hi),
            "excludes_zero": bool(lo > 0 or hi < 0)}


def main():
    assert 17 * CAP == 1
    mod = load(SOURCE / "01_fit_and_select.py", "shared_17_selection")
    parent = json.loads((SOURCE / "frozen_params.json").read_text())
    params = {**parent, "asset_cap": CAP,
              "selection_note": "Exact 1/17 feasible-set sensitivity; all frozen forecasts and selected settings reused.",
              "selection_parent_sha256": sha(SOURCE / "frozen_params.json")}
    (HERE / "frozen_params.json").write_text(json.dumps(params, indent=2) + "\n")
    (HERE / "INPUT_MANIFEST.json").write_text(json.dumps({
        "parent_params_sha256": sha(SOURCE / "frozen_params.json"),
        "forecast_sha256": sha(SOURCE / "test_forecasts.csv"),
        "daily_returns_sha256": sha(SOURCE / "data/industry17_returns_through_2026_09.csv"),
        "frozen_radius": params["dro_radius"], "cap": CAP,
        "method": "Exact unique feasible weight vector; no model or optimizer refit"}, indent=2) + "\n")

    # Cluster labels use only the trailing 252 observed return dates at each decision.
    panel = mod.build_panel(mod.read_daily(SOURCE / "data/industry17_returns_through_2026_09.csv"),
                            mod.read_vix(SOURCE / "data/VIXCLS_through_2026_09.csv"))
    loc = {day: i for i, day in enumerate(panel["daily_dates"])}
    source_rows = {period: [r for r in read_csv(SOURCE / f"{period}_decisions.csv")
                            if r["policy"] == "equal"] for period in PERIODS}
    all_dates = sorted({r["decision_date"] for rows in source_rows.values() for r in rows})
    cluster = {}
    for count, day in enumerate(all_dates, 1):
        t = loc[day]
        x = StandardScaler().fit_transform(mod.industry_features(panel["daily_returns"][t-251:t+1]))
        labels = KMeans(n_clusters=params["kmeans_k"], n_init=20, random_state=42).fit_predict(x)
        counts = np.bincount(labels, minlength=params["kmeans_k"])
        required = int(counts.max()) / 17
        effective = max(params["cluster_cap_requested"], required)
        cluster[day] = {"decision_date": day, "cluster_sizes": counts.tolist(),
                        "minimum_feasible_cluster_cap": required,
                        "effective_cluster_cap": effective,
                        "requested_cap_feasible": bool(required <= params["cluster_cap_requested"])}
        if count % 100 == 0 or count == len(all_dates):
            print(f"Historical clustering {count}/{len(all_dates)}", flush=True)
    with (HERE / "cluster_feasibility.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(next(iter(cluster.values()))))
        writer.writeheader()
        writer.writerows({**r, "cluster_sizes": json.dumps(r["cluster_sizes"])} for r in cluster.values())

    parent_decision = json.loads((SOURCE / "test_decision_results.json").read_text())
    decisions = {}
    for period in PERIODS:
        base = source_rows[period]
        assert len(base) == parent_decision[period]["decision_count"]
        output = []
        for row in base:
            for policy in POLICIES:
                copy = dict(row)
                copy["policy"] = policy
                copy["group_cap_used"] = (cluster[row["decision_date"]]["effective_cluster_cap"]
                                          if policy.startswith("group") else "")
                output.append(copy)
        write_csv(HERE / f"{period}_decisions.csv", output)
        equal_metrics = parent_decision[period]["metrics"]["equal"]
        relevant = [cluster[r["decision_date"]] for r in base]
        decisions[period] = {"period": period, "cost": params["base_cost"],
            "first_decision": parent_decision[period]["first_decision"],
            "last_exit": parent_decision[period]["last_exit"],
            "decision_count": len(base),
            "metrics": {policy: dict(equal_metrics) for policy in POLICIES},
            "group_cap_relaxations": sum(not x["requested_cap_feasible"] for x in relevant),
            "max_group_cap_used": max(x["effective_cluster_cap"] for x in relevant)}
    (HERE / "test_decision_results.json").write_text(json.dumps(decisions, indent=2) + "\n")
    parent_costs = json.loads((SOURCE / "cost_sensitivity_results.json").read_text())
    costs = [{**item, "metrics": {policy: dict(item["metrics"]["equal"])
              for policy in POLICIES}} for item in parent_costs]
    (HERE / "cost_sensitivity_results.json").write_text(json.dumps(costs, indent=2) + "\n")

    # Paired policy paths compare the same rebalance dates across every cap.
    saved, paths, cost_grid = {}, {}, {}
    dates = None
    for label, folder in CASES.items():
        saved[label] = (decisions if label == "1/17" else
                        json.loads((folder / "test_decision_results.json").read_text()))
        cost_grid[label] = (costs if label == "1/17" else
                            json.loads((folder / "cost_sensitivity_results.json").read_text()))
        raw = read_csv(folder / "combined_2015_2026_decisions.csv")
        by = {policy: {} for policy in COMMON}
        for row in raw:
            if row["policy"] in by:
                by[row["policy"]][row["decision_date"]] = row
        current = sorted(by["equal"])
        if dates is not None and current != dates:
            raise ValueError("Unmatched dates")
        dates = current
        assert all(set(group) == set(dates) for group in by.values())
        paths[label] = {policy: np.array([float(by[policy][day]["net_five_day_return"])
                                          for day in dates]) for policy in COMMON}
        for policy, path in paths[label].items():
            expected = saved[label]["combined_2015_2026"]["metrics"][policy]["terminal_wealth"]
            assert np.isclose(wealth(path), expected, atol=1e-8, rtol=0)
    assert len(dates) == 590
    rng = np.random.default_rng(20261208)
    starts = rng.integers(0, len(dates), size=(N_BOOT, math.ceil(len(dates)/BLOCK)))
    idx = ((starts[:, :, None] + np.arange(BLOCK)) % len(dates)).reshape(N_BOOT, -1)[:, :len(dates)]
    comparison = {}
    for other in list(CASES)[1:]:
        comparison["1/17_minus_" + other] = {}
        for policy in COMMON:
            a, b = paths["1/17"][policy], paths[other][policy]
            comparison["1/17_minus_" + other][policy] = {
                "wealth_difference": interval(wealth(a)-wealth(b),
                                              np.exp(np.log1p(a[idx]).sum(axis=1)) - np.exp(np.log1p(b[idx]).sum(axis=1))),
                "cvar_difference": interval(cvar(a)-cvar(b), cvar(a[idx])-cvar(b[idx]))}
    (HERE / "RESULTS.json").write_text(json.dumps({
        "method": {"identity": "All 17 weights must equal 1/17; forecasts and optimizer objectives cannot alter them.",
                   "bootstrap": "5000 paired circular moving-block draws, 12 decisions per block, percentile 95%",
                   "exploratory": True, "decisions": len(dates)},
        "point_metrics": {label: result["combined_2015_2026"] for label, result in saved.items()},
        "comparisons": comparison, "cost_sensitivity": cost_grid,
        "cluster_feasibility": {"relaxed_decisions": decisions["combined_2015_2026"]["group_cap_relaxations"],
                                "max_effective_cap": decisions["combined_2015_2026"]["max_group_cap_used"]}}, indent=2) + "\n")

    core = decisions["combined_2015_2026"]
    equal = core["metrics"]["equal"]
    lines = ["# 17-industry cap of exactly 1/17", "",
        "For long-only weights summing to one, the constraints $w_i\\leq 1/17$ force every $w_i=1/17$ exactly. Therefore all ten saved policies have the same equal-weight path. This is a mathematical constraint identity, not a forecast-performance result. Saved forecasts, dates, costs, and the DRO radius remain unchanged. The comparison is exploratory.", "",
        "## Combined 2015–2026 at 10 bp", "",
        f"All policies: terminal wealth **{equal['terminal_wealth']:.3f}**, observed five-day CVaR **{100*equal['cvar_95_net_loss']:.3f}%**, mean L1 turnover **{equal['mean_l1_turnover']:.3f}** ({core['decision_count']} decisions).", "",
        "## Cluster-cap feasibility", "",
        f"With fixed weights of 1/17, each K-means cluster's weight equals its number of industries divided by 17. The separate requested 40% cap is infeasible whenever a cluster contains at least seven industries. It required relaxation on **{core['group_cap_relaxations']}/{core['decision_count']}** combined-period decisions; the largest effective cap was **{100*core['max_group_cap_used']:.1f}%**. Group policies match equal weight only after this relaxation. Per-date cluster sizes and required caps are in `cluster_feasibility.csv` (627 distinct dates across all three saved calendar paths).", "",
        "## Matched cap outcomes at 10 bp", "",
        "| Cap | Nominal Ridge wealth | DRO Ridge wealth | Nominal Ridge CVaR | DRO Ridge CVaR |",
        "|---|---:|---:|---:|---:|"]
    for label in CASES:
        m = saved[label]["combined_2015_2026"]["metrics"]
        lines.append(f"| {label} | {m['nominal_ridge']['terminal_wealth']:.3f} | {m['dro_ridge']['terminal_wealth']:.3f} | {100*m['nominal_ridge']['cvar_95_net_loss']:.3f}% | {100*m['dro_ridge']['cvar_95_net_loss']:.3f}% |")
    lines += ["", "## Paired 1/17-minus-10% intervals at 10 bp", "",
              "Positive wealth favors 1/17; negative CVaR is lower tail loss. Intervals condition on the already inspected policy paths.", "",
              "| Policy | Wealth difference [95% interval] | CVaR difference, pp [95% interval] |",
              "|---|---:|---:|"]
    for policy in ("nominal_trailing", "nominal_ridge", "dro_ridge"):
        pair = comparison["1/17_minus_10%"][policy]
        w, c = pair["wealth_difference"], pair["cvar_difference"]
        lines.append(f"| {policy} | {w['estimate']:+.3f} [{w['lower_95']:+.3f}, {w['upper_95']:+.3f}] | {100*c['estimate']:+.3f} [{100*c['lower_95']:+.3f}, {100*c['upper_95']:+.3f}] |")
    lines += ["", "## Calendar slices", "",
              "Each slice restarts wealth at one; the short 2026 check ends in September.", "",
              "| Period | Decisions | Wealth, all policies | CVaR, all policies |",
              "|---|---:|---:|---:|"]
    for period in PERIODS[1:]:
        item = decisions[period]
        m = item["metrics"]["equal"]
        lines.append(f"| {period} | {item['decision_count']} | {m['terminal_wealth']:.3f} | {100*m['cvar_95_net_loss']:.3f}% |")
    lines += ["", "## Cost sensitivity", "",
              "| Assumed proportional cost | Wealth, all policies | CVaR, all policies |",
              "|---|---:|---:|"]
    for item in costs:
        m = item["metrics"]["equal"]
        lines.append(f"| {item['cost']*10000:.0f} bp | {m['terminal_wealth']:.3f} | {100*m['cvar_95_net_loss']:.3f}% |")
    lines += ["", "`RESULTS.json` gives all eight common-policy comparisons and paired intervals versus 10%, 15%, 20%, 30%, and no cap. Kenneth French industries are research portfolios and costs are assumed. The 1/17 cap was tested after prior test results were inspected, so these are exploratory results.", ""]
    (HERE / "CAP_COMPARISON.md").write_text("\n".join(lines))
    (HERE / "README.md").write_text("# 17-industry 1/17 cap experiment\n\nRun `run_exact_cap.py` using the project virtual environment. It reuses the saved equal-weight paths because the 1/17 cap uniquely determines every portfolio; it recomputes historical K-means cluster feasibility on each decision date. See `CAP_COMPARISON.md`, `RESULTS.json`, and `cluster_feasibility.csv`. No earlier experiment is changed.\n")
    print(json.dumps({"weight_each": CAP, "decisions": core["decision_count"],
                      "wealth": equal["terminal_wealth"],
                      "cluster_relaxations": core["group_cap_relaxations"],
                      "max_effective_cluster_cap": core["max_group_cap_used"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
