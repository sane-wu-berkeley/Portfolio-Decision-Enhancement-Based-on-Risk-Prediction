"""Consistency checks: the prototype reproduces saved numbers from saved files.

1. Compounding the saved five-day net returns reproduces every saved terminal wealth.
2. At the first decision date (previous weights = equal), re-solving the saved
   CVaR problem on the rebuilt scenario bank reproduces the saved weights. This
   confirms the predicted-CVaR panel uses the same scenarios as the backtest.
   (Needs cvxpy; the prototype itself never optimizes.)
"""
import sys
import numpy as np
import prototype_data as pdx

ok = True
for (u, c) in pdx.RESULT_DIRS:
    m = pdx.summary_metrics(u, c)
    for period in pdx.PERIODS:
        df = pdx.decisions(u, c, period)
        w = pdx.wealth_paths(u, c, period, sorted(df.policy.unique()))
        for pol in w.columns:
            saved = m[period][10][pol]["terminal_wealth"]
            if abs(w[pol].iloc[-1] - saved) > 1e-8:
                ok = False; print("WEALTH MISMATCH", u, c, period, pol, w[pol].iloc[-1], saved)
    for bp in (0, 5, 25):
        path = pdx.cost_path_file(u, c, "combined_2015_2026", bp)
        if path is None or not path.exists():
            ok = False; print("MISSING COST PATH", u, c, bp)
            continue
        policies = ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge")
        wealth = pdx.wealth_paths(u, c, "combined_2015_2026", list(policies), bp)
        for pol in policies:
            saved = m["combined_2015_2026"][bp][pol]["terminal_wealth"]
            if abs(wealth[pol].iloc[-1] - saved) > 2e-5:
                ok = False; print("COST WEALTH MISMATCH", u, c, bp, pol, wealth[pol].iloc[-1], saved)
    assert sorted(m["combined_2015_2026"]) == [0, 5, 10, 25], (u, c)
print("terminal wealth check:", "OK" if ok else "FAILED")

# A floating-point ceil of (1 - .95) * 500 would incorrectly include a 26th loss.
for u in ("10", "17", "10+3", "17+3"):
    frame = pdx.decisions(u, "15", "combined_2015_2026")
    assets = pdx.asset_list(u)
    for date in (frame.decision_date.min(), frame.decision_date.max()):
        for pol in ("nominal_trailing", "nominal_ridge", "dro_ridge"):
            weights = frame[(frame.decision_date == date) & (frame.policy == pol)][
                [f"weight_{a}" for a in assets]].to_numpy()[0]
            model = pdx.policy_model(pol)
            losses = -(pdx.scenario_matrix(u, date, model) @ weights)
            assert len(losses) == 500
            observed = pdx.portfolio_risk(u, date, model, weights)["cvar"]
            np.testing.assert_allclose(observed, np.sort(losses)[-25:].mean(), atol=1e-12, rtol=0)
print("predicted CVaR check: OK (24 cases)")

# The matched paths share the calendar and start from the same position.
timing_metrics, timed = pdx.decision_close_results()
reference = pdx.decisions("10", "15", "combined_2015_2026")
paths = pdx.compound_paths(timed, list(timing_metrics))
assert (timed.latest_shock_exit <= timed.decision_date).all()
for name, values in timing_metrics.items():
    new = timed[timed.policy == name]
    old = reference[reference.policy == name]
    for key in ("decision_date", "execution_date", "exit_date"):
        np.testing.assert_array_equal(new[key].values, old[key].values)
    np.testing.assert_allclose(paths[name].iloc[-1], values["terminal_wealth"], atol=1e-10)
    np.testing.assert_allclose(new.turnover_l1.mean(), values["mean_l1_turnover"], atol=1e-10)
    if name == "equal":
        np.testing.assert_allclose(new.net_five_day_return.values, old.net_five_day_return.values, atol=1e-12)
print("Matched timing paths verified for all eight policies.")

try:
    import cvxpy as cp
except ImportError:
    print("cvxpy not installed; skipping optimizer check"); sys.exit(0 if ok else 1)

for (u, c) in [("10", "15"), ("17", "20"), ("10+3", "20"), ("17+3", "none")]:
    df = pdx.decisions(u, c, "combined_2015_2026")
    date = df.decision_date.min()
    assets = pdx.asset_list(u); n = len(assets)
    cap = None if c == "none" else int(c) / 100
    for pol in ("nominal_trailing", "nominal_ridge", "dro_ridge"):
        scen = pdx.scenario_matrix(u, date, pdx.policy_model(pol))
        radius = pdx.selected_radius(u) if pol.startswith("dro") else 0.0
        w = cp.Variable(n); eta = cp.Variable()
        obj = eta + cp.sum(cp.pos(-(scen @ w) - eta)) / (0.05 * len(scen))
        obj += radius / 0.05 * cp.norm2(w) + 0.001 * cp.norm1(w - np.full(n, 1 / n))
        cons = [w >= 0, cp.sum(w) == 1] + ([w <= cap] if cap else [])
        cp.Problem(cp.Minimize(obj), cons).solve(solver=cp.CLARABEL)
        saved = df[(df.decision_date == date) & (df.policy == pol)][[f"weight_{a}" for a in assets]].to_numpy()[0]
        err = np.abs(w.value - saved).max()
        print(f"{u:>4} cap {c:>4} {pol:<17} first-date max |w - saved| = {err:.2e}")
        ok &= err < 1e-3
print("ALL CHECKS", "PASSED" if ok else "FAILED")
sys.exit(0 if ok else 1)
