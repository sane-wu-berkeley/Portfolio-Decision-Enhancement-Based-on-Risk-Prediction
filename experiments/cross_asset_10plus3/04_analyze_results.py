"""Summarize frozen mixed-universe forecasts and matched cap backtests."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CAPS = ("cap10", "cap15", "cap20", "cap30", "no_cap")
PERIODS = ("combined_2015_2026", "historical_2015_2025", "short_2026")
MODELS = ("trailing_5d", "ridge", "gradient_boosting", "mlp", "lasso", "pca2", "pca3")
COMMON = ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge",
          "nominal_gradient_boosting", "nominal_mlp", "nominal_lasso", "nominal_pca")
N_BOOT = 5000


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def wealth(x):
    return np.exp(np.log1p(x).sum(axis=-1))


def cvar(x):
    n = max(1, math.ceil(.05*x.shape[-1]))
    return np.partition(-x, -n, axis=-1)[..., -n:].mean(axis=-1)


def interval(point, values):
    lo, hi = np.quantile(values, [.025, .975])
    return {"estimate": float(point), "lower_95": float(lo), "upper_95": float(hi),
            "excludes_zero": bool(lo > 0 or hi < 0)}


def draws(n, block, seed):
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, size=(N_BOOT, math.ceil(n/block)))
    return ((starts[:, :, None] + np.arange(block)) % n).reshape(N_BOOT, -1)[:, :n]


def forecast_analysis(params):
    output = {}
    sources = {"validation": read(HERE / "validation_forecasts.csv"),
               "combined_2015_2026": read(HERE / "test_forecasts.csv")}
    sources["historical_2015_2025"] = [r for r in sources["combined_2015_2026"] if r["decision_date"] < "2026-01-01"]
    sources["short_2026"] = [r for r in sources["combined_2015_2026"] if r["decision_date"] >= "2026-01-01"]
    new_assets = {"Cash1Y", "Bond10Y", "Gold"}
    for period, raw in sources.items():
        output[period] = {"metrics": {}, "intervals": {}}
        dates = sorted({r["decision_date"] for r in raw})
        bydate = {d: [] for d in dates}
        for row in raw:
            bydate[row["decision_date"]].append(row)
        assert all(len(bydate[d]) == params["asset_count"] for d in dates)
        for subset, rows in (("all", raw), ("equity", [r for r in raw if r["industry"] not in new_assets]),
                             ("new_assets", [r for r in raw if r["industry"] in new_assets])):
            y = np.array([float(r["actual_volatility"]) for r in rows])
            output[period]["metrics"][subset] = {}
            for model in MODELS:
                pred = np.maximum(np.array([float(r[model]) for r in rows]), 1e-6)
                output[period]["metrics"][subset][model] = {
                    "n": len(y), "mae": float(np.mean(np.abs(y-pred))),
                    "rmse": float(np.sqrt(np.mean((y-pred)**2))),
                    "qlike": float(np.mean(np.log(pred*pred)+y*y/(pred*pred)))}
        # Paired errors are averaged across assets for each decision origin.
        daily_mae, daily_qlike = {}, {}
        for model in MODELS:
            daily_mae[model] = np.array([np.mean([abs(float(r["actual_volatility"])-float(r[model]))
                                                 for r in bydate[d]]) for d in dates])
            daily_qlike[model] = np.array([np.mean([math.log(max(float(r[model]),1e-6)**2) +
                              float(r["actual_volatility"])**2/max(float(r[model]),1e-6)**2
                              for r in bydate[d]]) for d in dates])
        idx = draws(len(dates), min(60, len(dates)), 20261210+len(dates))
        for model in MODELS:
            if model != "trailing_5d":
                delta = daily_mae[model]-daily_mae["trailing_5d"]
                output[period]["intervals"][model+"_mae_minus_trailing"] = interval(delta.mean(), delta[idx].mean(axis=1))
            if model != "ridge":
                delta = daily_qlike[model]-daily_qlike["ridge"]
                output[period]["intervals"][model+"_qlike_minus_ridge"] = interval(delta.mean(), delta[idx].mean(axis=1))
        delta = daily_mae["lasso"]-daily_mae["ridge"]
        output[period]["intervals"]["lasso_mae_minus_ridge"] = interval(delta.mean(), delta[idx].mean(axis=1))
        output[period]["daily_origins"] = len(dates)
    return output


def decision_analysis(params):
    saved = {}; costs = {}; paths = {}; concentration = []; exposure = {}
    for cap in CAPS:
        folder = HERE / cap
        saved[cap] = json.loads((folder / "decision_results.json").read_text())
        costs[cap] = json.loads((folder / "cost_sensitivity_results.json").read_text())
        paths[cap] = {}
        for period in PERIODS:
            raw = read(folder / f"{period}_decisions.csv")
            dates = sorted({r["decision_date"] for r in raw})
            by = {}
            for r in raw:
                by.setdefault(r["policy"], {})[r["decision_date"]] = r
            assert all(set(group) == set(dates) for group in by.values())
            paths[cap][period] = {}
            for policy, group in by.items():
                net = np.array([float(group[d]["net_five_day_return"]) for d in dates])
                turnover = np.array([float(group[d]["turnover_l1"]) for d in dates])
                expected = saved[cap][period]["metrics"][policy]["terminal_wealth"]
                assert np.isclose(wealth(net), expected, rtol=0, atol=1e-8)
                paths[cap][period][policy] = {"net": net, "turnover": turnover, "dates": dates}
                if period != "combined_2015_2026":
                    continue
                exposure.setdefault(cap, {})[policy] = {"Cash1Y": [], "Bond10Y": [], "Gold": [], "equity_total": []}
                for d in dates:
                    weights = np.array([float(group[d]["weight_"+name]) for name in params["industries"]])
                    if weights.min() < -1e-7 or abs(weights.sum()-1) > 1e-7:
                        raise ValueError("Invalid weights")
                    single_cap = json.loads((folder / "params.json").read_text())["asset_cap"]
                    if single_cap is not None and weights.max() > single_cap+1e-6:
                        raise ValueError(f"Cap exceeded: {cap} {policy} {d}")
                    hhi = float(np.sum(weights**2))
                    for asset in ("Cash1Y", "Bond10Y", "Gold"):
                        exposure[cap][policy][asset].append(float(group[d]["weight_"+asset]))
                    exposure[cap][policy]["equity_total"].append(float(sum(weights[:params["asset_count"]-3])))
                    concentration.append({"cap": cap, "policy": policy, "decision_date": d,
                                          "max_weight": float(weights.max()), "hhi": hhi,
                                          "effective_assets": 1/hhi, "active_over_1pct": int(np.sum(weights>.01)),
                                          "top3_weight": float(np.sort(weights)[-3:].sum())})
    for period in PERIODS:
        reference = paths["cap20"][period]["equal"]["net"]
        for cap in CAPS:
            if not np.array_equal(paths[cap][period]["equal"]["net"], reference):
                raise ValueError(f"Equal-weight control changed across caps: {period} {cap}")
    paired = {}; policy_pairs = {}
    for period in PERIODS:
        n = len(paths["cap20"][period]["equal"]["dates"])
        idx = draws(n, min(12,n), 20261211+n)
        paired[period] = {}; policy_pairs[period] = {}
        for cap in CAPS:
            policy_pairs[period][cap] = {}
            comparisons = (("equal", "nominal_ridge"), ("nominal_ridge", "dro_ridge"),
                           ("nominal_ridge", "nominal_trailing"))
            if cap != "no_cap":
                comparisons += (("group_nominal", "nominal_ridge"),)
            for first, second in comparisons:
                a = paths[cap][period][first]["net"]
                b = paths[cap][period][second]["net"]
                policy_pairs[period][cap][first+"_minus_"+second] = {
                    "wealth_difference": interval(wealth(a)-wealth(b), wealth(a[idx])-wealth(b[idx])),
                    "cvar_difference": interval(cvar(a)-cvar(b), cvar(a[idx])-cvar(b[idx]))}
        for cap in CAPS:
            if cap == "cap20":continue
            paired[period][cap+"_minus_cap20"] = {}
            for policy in COMMON:
                a, b = paths[cap][period][policy], paths["cap20"][period][policy]
                assert a["dates"] == b["dates"]
                ar, br = a["net"], b["net"]
                paired[period][cap+"_minus_cap20"][policy] = {
                    "wealth_difference": interval(wealth(ar)-wealth(br), wealth(ar[idx])-wealth(br[idx])),
                    "cvar_difference": interval(cvar(ar)-cvar(br), cvar(ar[idx])-cvar(br[idx])),
                    "turnover_difference": interval((a["turnover"]-b["turnover"]).mean(),
                        (a["turnover"]-b["turnover"])[idx].mean(axis=1))}
    mean_exposure = {cap: {policy: {asset: float(np.mean(values)) for asset, values in assets.items()}
                           for policy, assets in policies.items()} for cap, policies in exposure.items()}
    return saved, costs, paired, policy_pairs, concentration, mean_exposure


def main():
    params = json.loads((HERE / "frozen_params.json").read_text())
    forecast = forecast_analysis(params)
    saved, costs, paired, policy_pairs, concentration, exposure = decision_analysis(params)
    with (HERE / "concentration_metrics.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(concentration[0]))
        writer.writeheader();writer.writerows(concentration)
    result = {"universe": list(params["industries"]), "asset_count": params["asset_count"],
              "validation_selected_parameters": params, "forecast": forecast,
              "decision": saved, "cost_sensitivity": costs,
              "paired_cap_intervals": paired, "paired_policy_intervals": policy_pairs,
              "uncertainty_method": "5,000 paired circular moving-block percentile draws; 60 daily forecast origins or 12 portfolio decisions per block",
              "concentration_rows": len(concentration), "mean_asset_exposure": exposure,
              "exploratory": True,
              "data_limits": "Cash1Y/Bond10Y returns are yield-derived approximations; gold source changes around 2015."}
    (HERE / "RESULTS.json").write_text(json.dumps(result, indent=2) + "\n")
    lines = [f"# {params['asset_count']}-asset mixed-universe forecasting and cap comparison", "",
             "This exploratory experiment refits the existing model families on a new universe of equity industries plus approximate 1-year and 10-year Treasury returns and gold spot price returns. The training/validation/test dates and execution timing match the earlier work. All caps apply to **every asset**. Ridge, PCA, and the DRO radius were selected on this universe's validation period; LASSO and K-means settings were selected using training data. Fixed nonlinear-model settings come from the earlier pilot and are not historically pristine. Selected settings were held fixed across the five cap backtests. French industries are research portfolios; Treasury returns are approximations and gold has a source splice. No existing equity-only output was modified.", "",
             "## Frozen selections", "",
             f"Ridge alpha {params['ridge_alpha']}; LASSO alpha {params['lasso_alpha']}; PCA components {params['pca_components']}; K-means K {params['kmeans_k']}; DRO radius {params['dro_radius']}. The radius was selected using the 20% cap on validation and then held fixed across all caps.", "",
             "## Forecasts", "",
             "MAE is in percentage points of next-five-day RMS daily return. QLIKE is unitless; lower is better. New-asset and industry MAEs are shown separately to reveal pooling effects.", "",
             "| Model | Validation MAE all | Test MAE all | Test MAE industries | Test MAE new assets | Test QLIKE all |",
             "|---|---:|---:|---:|---:|---:|"]
    if params["dro_radius"] == 0:
        lines[8:8] = ["The selected radius is zero, so nominal and DRO Ridge are the same policy under a given cap.", ""]
    elif params["dro_radius"] == .001:
        lines[8:8] = ["The selected radius is the largest value in the prespecified grid; this does not establish an optimum beyond that grid.", ""]
    for model in MODELS:
        v = forecast["validation"]["metrics"]["all"][model]
        t = forecast["combined_2015_2026"]["metrics"]
        lines.append(f"| {model} | {100*v['mae']:.3f}% | {100*t['all'][model]['mae']:.3f}% | {100*t['equity'][model]['mae']:.3f}% | {100*t['new_assets'][model]['mae']:.3f}% | {t['all'][model]['qlike']:.3f} |")
    lines += ["", "Paired 95% moving-block intervals for combined-period MAE differences (percentage points; negative favors the first model):", "",
              "| Forecast comparison | MAE difference [95% interval] |", "|---|---:|"]
    for label, key in (("Ridge minus trailing", "ridge_mae_minus_trailing"),
                       ("LASSO minus trailing", "lasso_mae_minus_trailing"),
                       ("PCA2 minus trailing", "pca2_mae_minus_trailing"),
                       ("LASSO minus Ridge", "lasso_mae_minus_ridge")):
        item=forecast["combined_2015_2026"]["intervals"][key]
        lines.append(f"| {label} | {100*item['estimate']:+.3f} [{100*item['lower_95']:+.3f}, {100*item['upper_95']:+.3f}] |")
    lines += ["", "## Decision outcomes, combined 2015–September 2026 at 10 bp", "",
              "Wealth starts at one. CVaR is observed worst-5% five-day net loss; turnover is mean L1 weight change.", "",
              "| Cap | Policy | Wealth | CVaR | Sharpe | Max drawdown | Turnover | Mean-minus-half-CVaR |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for cap in CAPS:
        for policy in COMMON:
            m = saved[cap]["combined_2015_2026"]["metrics"][policy]
            lines.append(f"| {cap} | {policy} | {m['terminal_wealth']:.3f} | {100*m['cvar_95_net_loss']:.3f}% | {m['excess_sharpe_annualized']:.3f} | {100*m['daily_max_drawdown']:.2f}% | {m['mean_l1_turnover']:.3f} | {100*m['mean_minus_half_cvar']:.3f}% |")
    lines += ["", "## Paired differences versus 20% cap", "",
              "Positive wealth favors the first cap; negative CVaR means lower tail loss. 95% intervals are conditional on the inspected test paths.", "",
              "| Cap and policy | Wealth difference [95%] | CVaR difference, pp [95%] |",
              "|---|---:|---:|"]
    for cap in CAPS:
        if cap=="cap20":continue
        for policy in ("nominal_ridge","dro_ridge"):
            pair=paired["combined_2015_2026"][cap+"_minus_cap20"][policy]
            w,c=pair["wealth_difference"],pair["cvar_difference"]
            lines.append(f"| {cap}, {policy} | {w['estimate']:+.3f} [{w['lower_95']:+.3f}, {w['upper_95']:+.3f}] | {100*c['estimate']:+.3f} [{100*c['lower_95']:+.3f}, {100*c['upper_95']:+.3f}] |")
    lines += ["", "## Paired policy differences within each cap", "",
              "Each comparison uses the same assets, dates, and cost. Positive wealth favors the first policy.", "",
              "| Cap | Equal minus nominal Ridge wealth [95%] | Nominal minus DRO Ridge wealth [95%] |",
              "|---|---:|---:|"]
    for cap in CAPS:
        x = policy_pairs["combined_2015_2026"][cap]
        a=x["equal_minus_nominal_ridge"]["wealth_difference"]
        b=x["nominal_ridge_minus_dro_ridge"]["wealth_difference"]
        lines.append(f"| {cap} | {a['estimate']:+.3f} [{a['lower_95']:+.3f}, {a['upper_95']:+.3f}] | {b['estimate']:+.3f} [{b['lower_95']:+.3f}, {b['upper_95']:+.3f}] |")
    lines += ["", "## Requested 40% K-means group cap", "",
              "Group policies are separate exploratory controls. If 40% conflicts with the single-asset cap and cluster sizes, the effective group limit is relaxed; no-cap excludes the group constraint.", "",
              "| Single-asset cap | Relaxations | Maximum effective group cap | Group nominal wealth | Group DRO wealth |",
              "|---|---:|---:|---:|---:|"]
    for cap in CAPS[:-1]:
        d=saved[cap]["combined_2015_2026"]
        lines.append(f"| {cap} | {d['group_cap_relaxations']}/{d['decision_count']} | {100*d['max_group_cap_used']:.1f}% | {d['metrics']['group_nominal']['terminal_wealth']:.3f} | {d['metrics']['group_dro']['terminal_wealth']:.3f} |")
    lines += ["", "## Average allocation by asset class at 10 bp", "",
              "Weights are averages across the 590 combined-period rebalance dates; they do not account for weight drift during holding periods.", "",
              "| Cap | Policy | Industries | Cash1Y | Bond10Y | Gold |",
              "|---|---|---:|---:|---:|---:|"]
    for cap in CAPS:
        for policy in ("equal", "nominal_ridge", "dro_ridge"):
            x = exposure[cap][policy]
            lines.append(f"| {cap} | {policy} | {100*x['equity_total']:.1f}% | {100*x['Cash1Y']:.1f}% | {100*x['Bond10Y']:.1f}% | {100*x['Gold']:.1f}% |")
    lines += ["", f"In the no-cap nominal Ridge policy, average Cash1Y weight is {100*exposure['no_cap']['nominal_ridge']['Cash1Y']:.1f}%. Lower wealth under looser caps should therefore be read alongside the large shift toward the lower-risk Treasury approximation and its lower observed CVaR, rather than as a forecasting-score comparison."]
    lines += ["", "## Cost sensitivity: terminal wealth", "",
              "| Cost | " + " | ".join(cap+" nominal / DRO" for cap in CAPS) + " |",
              "|---|"+"---:|"*len(CAPS)]
    for bp in (0,5,10,25):
        values=[]
        for cap in CAPS:
            row=next(x for x in costs[cap] if round(x["cost"]*10000)==bp)["metrics"]
            values.append(f"{row['nominal_ridge']['terminal_wealth']:.3f} / {row['dro_ridge']['terminal_wealth']:.3f}")
        lines.append(f"| {bp} bp | " + " | ".join(values) + " |")
    lines += ["", "The [CVaR confidence sensitivity](CVaR_SENSITIVITY.md) checks 0.90, 0.95, and exploratory 0.99 at the representative 20% cap.", "", "`RESULTS.json` contains the 2015–25 and 2026 slices, all policy metrics, forecast QLIKE/MAE intervals, paired cap intervals, and exact selected settings. `concentration_metrics.csv` has per-date weights summary. The short 2026 check has only 37 separate decisions, so its tail estimates and block intervals are fragile. Cash1Y is a duration-based 1-year Treasury return approximation, not a risk-free cash account. A cap chosen after viewing later results is exploratory; bootstrap intervals do not reverse that selection. No optimization output should be read as live investable performance.", ""]
    (HERE / "CAP_COMPARISON.md").write_text("\n".join(lines))
    (HERE / "README.md").write_text(f"# {params['asset_count']}-asset exploratory cross-asset experiment\n\nRun `01_fit_and_select.py` on restricted 2000–2014 inputs, then `02_generate_test_forecasts.py`, `03_run_all_caps.py`, `04_analyze_results.py`, and `05_cvar_sensitivity.py` using `Team5_Portfolio_Project/.venv/bin/python`. Read `CAP_COMPARISON.md` for results, `CVaR_SENSITIVITY.md` for the 20%-cap confidence check, and `RESULTS.json` for all main metrics and intervals. The 1Y/10Y Treasury returns are yield approximations; see `../cross_asset_feasibility/DATA_SOURCES.md`.\n")
    print(json.dumps({cap:{p:round(saved[cap]["combined_2015_2026"]["metrics"][p]["terminal_wealth"],3)
                            for p in ("equal","nominal_ridge","dro_ridge")} for cap in CAPS},indent=2))


if __name__ == "__main__":
    main()
