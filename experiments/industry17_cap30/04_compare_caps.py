"""Matched 20%-versus-30% cap comparison on identical 17-industry forecasts."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CAP20 = HERE.parent / "industry17_cap20"
POLICIES = ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge",
            "nominal_gradient_boosting", "nominal_mlp", "nominal_lasso",
            "nominal_pca", "group_nominal", "group_dro")


def module(path: Path):
    spec = importlib.util.spec_from_file_location("bootstrap_cap30", path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def rows(path: Path) -> list[dict]:
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def paired_paths(path: Path) -> tuple[list[str], dict[str, dict[str, np.ndarray]]]:
    data = rows(path)
    dates = sorted({r["decision_date"] for r in data})
    by_policy = {}
    for row in data:
        by_policy.setdefault(row["policy"], {})[row["decision_date"]] = row
    if set(by_policy) != set(POLICIES) or any(set(x) != set(dates) for x in by_policy.values()):
        raise ValueError("The cap decision rows are not fully paired")
    return dates, {name:{"return":np.array([float(items[d]["net_five_day_return"]) for d in dates]),
                         "turnover":np.array([float(items[d]["turnover_l1"]) for d in dates])}
                   for name,items in by_policy.items()}


def signed(value: float, scale: float = 1, suffix: str = "") -> str:
    return f"{value*scale:+.3f}{suffix}"


def fmt(item: dict, scale: float = 1, suffix: str = "") -> str:
    return f"{signed(item['estimate'],scale,suffix)} [{signed(item['lower_95'],scale,suffix)}, {signed(item['upper_95'],scale,suffix)}]"


def main() -> None:
    boot = module(HERE / "03_uncertainty_analysis.py")
    prior_hash = hashlib.sha256((CAP20 / "test_forecasts.csv").read_bytes()).hexdigest()
    new_hash = hashlib.sha256((HERE / "test_forecasts.csv").read_bytes()).hexdigest()
    if prior_hash != new_hash:
        raise ValueError("The two cap runs do not have identical forecasts")
    dates20,paths20=paired_paths(CAP20 / "combined_2015_2026_decisions.csv")
    dates30,paths30=paired_paths(HERE / "combined_2015_2026_decisions.csv")
    if dates20!=dates30:
        raise ValueError("The two cap runs have different decision dates")
    idx=boot.draw_indices(len(dates30),boot.BLOCK_DECISIONS,np.arange(len(dates30)),boot.SEED+300)
    d20=json.loads((CAP20 / "test_decision_results.json").read_text())["combined_2015_2026"]
    d30=json.loads((HERE / "test_decision_results.json").read_text())["combined_2015_2026"]
    comparison={"method":{"design":"matched 17-industry cap sensitivity",
                          "first_minus_second":"30% cap minus 20% cap",
                          "forecast_sha256":new_hash,
                          "forecast_identical":True,
                          "decision_dates":len(dates30),
                          "paired_circular_block_decisions":boot.BLOCK_DECISIONS,
                          "replicates":boot.N_BOOT,"seed":boot.SEED+300},
                "at_10bp":{},"cost_sensitivity":{}}
    for policy in POLICIES:
        a=paths30[policy];b=paths20[policy]
        pair=boot.policy_pair(a["return"],b["return"],idx)
        delta=a["turnover"]-b["turnover"]
        pair["mean_l1_turnover_difference"]=boot.interval(delta.mean(),delta[idx].mean(axis=1))
        for cap,result in ((20,d20),(30,d30)):
            saved=result["metrics"][policy]
            observed=a["return"] if cap==30 else b["return"]
            if not np.isclose(boot.wealth(observed),saved["terminal_wealth"],rtol=0,atol=1e-8):
                raise ValueError(f"Return path does not reproduce saved wealth: {cap} {policy}")
        comparison["at_10bp"][policy]=pair
    c20=json.loads((CAP20 / "cost_sensitivity_results.json").read_text())
    c30=json.loads((HERE / "cost_sensitivity_results.json").read_text())
    for a,b in zip(c30,c20):
        if a["cost"]!=b["cost"] or a["decision_count"]!=b["decision_count"]:
            raise ValueError("Cost grids do not match")
        key=str(round(a["cost"]*10000))
        comparison["cost_sensitivity"][key]={p:{"cap20_wealth":b["metrics"][p]["terminal_wealth"],
                                                "cap30_wealth":a["metrics"][p]["terminal_wealth"],
                                                "cap30_minus_cap20_wealth":a["metrics"][p]["terminal_wealth"]-b["metrics"][p]["terminal_wealth"],
                                                "cap20_cvar":b["metrics"][p]["cvar_95_net_loss"],
                                                "cap30_cvar":a["metrics"][p]["cvar_95_net_loss"]}
                                             for p in ("equal","nominal_trailing","nominal_ridge","dro_ridge")}
    (HERE / "cap20_vs30_intervals.json").write_text(json.dumps(comparison,indent=2)+"\n")
    lines=["# Matched 17-industry cap comparison: 20% versus 30%", "",
           "The only changed setting is the per-industry upper weight bound. Forecast files are byte-identical. "
           "Ridge alpha, LASSO alpha, PCA, K-means K, DRO radius, dates, assets, CVaR setting, and cost grid remain fixed. "
           "The radius was validated under 20%; this is a conditional sensitivity test, not an independently selected 30%-cap policy.", "",
           "The table shows **30% minus 20%** at 10 bp. Intervals use 5,000 paired circular moving-block draws of 12 decisions. "
           "Positive wealth favors 30%; negative CVaR means lower tail loss with 30%. "
           "The intervals condition on the saved policy paths and do not repeat model selection.", "",
           "| Policy | Wealth difference [95% interval] | CVaR difference, pp [95% interval] | Mean turnover difference [95% interval] |",
           "|---|---:|---:|---:|"]
    for policy in POLICIES:
        item=comparison["at_10bp"][policy]
        lines.append(f"| {policy} | {fmt(item['wealth_difference'])} | "
                     f"{fmt(item['cvar_difference'],100,' pp')} | {fmt(item['mean_l1_turnover_difference'])} |")
    lines.extend(["", "## Cost grid: terminal wealth", "",
                  "Each cap has its portfolio weights reoptimized at the listed assumed cost. These are point estimates; the paired intervals above are for 10 bp.", "",
                  "| Cost | Nominal Ridge 20% | Nominal Ridge 30% | DRO Ridge 20% | DRO Ridge 30% |",
                  "|---|---:|---:|---:|---:|"])
    for cost,item in comparison["cost_sensitivity"].items():
        n=item["nominal_ridge"];d=item["dro_ridge"]
        lines.append(f"| {cost} bp | {n['cap20_wealth']:.3f} | {n['cap30_wealth']:.3f} | "
                     f"{d['cap20_wealth']:.3f} | {d['cap30_wealth']:.3f} |")
    nominal=comparison["at_10bp"]["nominal_ridge"]
    dro=comparison["at_10bp"]["dro_ridge"]
    group=comparison["at_10bp"]["group_nominal"]
    lines.extend(["", "## Interpretation", "",
                  f"For nominal Ridge, raising the cap changes wealth by {fmt(nominal['wealth_difference'])} "
                  f"and CVaR by {fmt(nominal['cvar_difference'],100,' percentage points')}. "
                  "The wealth interval includes zero; the CVaR interval favors 30%. "
                  f"For DRO Ridge, the corresponding changes are {fmt(dro['wealth_difference'])} in wealth "
                  f"and {fmt(dro['cvar_difference'],100,' percentage points')} in CVaR. "
                  f"The group-nominal wealth change is {fmt(group['wealth_difference'])}, which also includes zero. "
                  "Equal weights are an implementation control: their weights and returns are identical across caps. "
                  f"The 40% K-means cluster cap required {d20['group_cap_relaxations']}/{d20['decision_count']} relaxations at 20% "
                  f"and {d30['group_cap_relaxations']}/{d30['decision_count']} at 30%. "
                  "The cap choice followed inspection of the 20% results, so 30%-cap findings are exploratory.", ""])
    (HERE / "CAP_COMPARISON.md").write_text("\n".join(lines))
    print(json.dumps({"nominal_ridge":comparison["at_10bp"]["nominal_ridge"],
                      "dro_ridge":comparison["at_10bp"]["dro_ridge"]},indent=2))


if __name__=="__main__":
    main()
