"""Team 5 interactive portfolio prototype (Streamlit).

Run from the project root:
    streamlit run prototype/app.py

The app only reads saved forecasts and saved backtest decisions from
``experiments/``. It never refits a forecast model or re-solves a portfolio.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prototype_data as pdx  # noqa: E402

SELECTED = "#257de0"   # categorical slot 1
EQUAL = "#f47230"      # categorical slot 2
GRID = "#e6e6e6"
MUTED = "#666666"

st.set_page_config(page_title="Team 5 · Risk-forecast portfolio prototype", layout="wide")


def pct(x: float, digits: int = 2) -> str:
    return f"{100 * x:.{digits}f}%"


# ------------------------------------------------------------------ sidebar
st.sidebar.title("Inputs")
universe = st.sidebar.radio("Asset universe", list(pdx.UNIVERSES), index=0,
                            format_func=lambda k: pdx.UNIVERSES[k],
                            help="Treasury and gold are included by choosing a mixed universe, "
                                 "never by toggling them onto an equity-only result.")
rule = st.sidebar.radio("Decision rule", list(pdx.RULES), index=1, format_func=pdx.RULES.get)
model_keys = list(pdx.RISK_MODELS)
risk_model = st.sidebar.selectbox("Risk forecast model", model_keys, index=1,
                                  format_func=lambda k: pdx.RISK_MODELS[k][0],
                                  disabled=(rule == "equal"))
radius_star = pdx.selected_radius(universe)
use_radius = st.sidebar.radio(
    "DRO radius", [True, False], index=0, disabled=(rule != "dro"),
    format_func=lambda b: (f"Validation-selected ({radius_star:g})" if b else "Zero (= nominal CVaR)"))
cap = st.sidebar.select_slider("Per-asset cap", list(pdx.CAPS), value="15" if universe in ("10",) else "20",
                               format_func=pdx.CAPS.get)
cost_bp = st.sidebar.select_slider("Transaction cost (bp per unit turnover)", pdx.COSTS_BP, value=10)
period = st.sidebar.selectbox("Backtest window", list(pdx.PERIODS), format_func=pdx.PERIODS.get)
show_sp500 = st.sidebar.checkbox(
    "Show S&P 500 total-return benchmark", value=True,
    help="An external buy-and-hold index comparison on the same execution and exit dates. "
         "Dividends are reinvested; index returns are shown before fees and trading costs.")

sel = pdx.Selection(universe, risk_model, cap, cost_bp, rule, use_radius, period)
res = pdx.resolve(sel)
policy = res.policy

dec = pdx.decisions(universe, cap, period)
dates = sorted(dec["decision_date"].unique())
date = st.sidebar.select_slider("Forecast date for portfolio weights", dates, value=dates[-1])

# ------------------------------------------------------------------ header
st.title("Risk-forecast portfolio prototype")
st.caption("IEOR 242A · Team 5 · Exploratory backtest. The team reviewed these years during development.")
st.markdown(f"**Showing:** {pdx.POLICY_LABELS[policy]} · {pdx.UNIVERSES[universe]} · cap {pdx.CAPS[cap]} · "
            f"{cost_bp} bp cost · {pdx.PERIODS[period]}")
for note in res.notes:
    st.info(note)

# ------------------------------------------------------------------ backtest KPIs
metrics_all = pdx.summary_metrics(universe, cap)
cost_used = res.cost_bp_for_metrics
by_cost = metrics_all.get(period, {})
if cost_used not in by_cost:
    st.warning(f"The saved cost sensitivity covers only the continuous 2015–2026 window; "
               f"metrics for this window are shown at {pdx.BASE_COST_BP} bp.")
    cost_used = pdx.BASE_COST_BP
cost_path = pdx.cost_path_file(universe, cap, period, cost_used)
if cost_path is not None and not cost_path.exists():
    st.warning("The saved cost-specific path for this selection has not been generated yet; "
               f"showing the {pdx.BASE_COST_BP} bp base run until it is available.")
    cost_used = pdx.BASE_COST_BP
matched = (universe == "10" and cap == "15" and cost_bp == 10 and period == "combined_2015_2026")
decision_close = matched and st.sidebar.radio(
    "When are targets fixed?", ["Decision close", "Execution close"],
    help="Both runs execute at the next close and pay costs on the actual trade.") == "Decision close"
if decision_close:
    metrics, shown_dec = pdx.decision_close_results()
    st.caption("Decision-close targets use holdings known on the forecast date. "
               "Actual turnover and costs use holdings at the next close.")
else:
    metrics = by_cost[cost_used]
    shown_dec = pdx.cost_decisions(universe, cap, period, cost_used)
    st.caption("Execution-close simulation. Optimized targets use holdings observed at the same close "
               "as the assumed fill. This idealized timing can introduce look-ahead.")
    if not matched:
        st.sidebar.caption("Compare both timings with 10 industries, a 15% cap, 10 bp and the continuous window.")
m = metrics[policy]
eq = metrics["equal"]

st.subheader("Historical backtest")
cols = st.columns(5)
kpis = [
    ("Terminal wealth ($1 start)", f"{m['terminal_wealth']:.3f}", f"{m['terminal_wealth'] - eq['terminal_wealth']:+.3f} vs equal", False),
    ("Annualized excess Sharpe", f"{m['excess_sharpe_annualized']:.3f}", f"{m['excess_sharpe_annualized'] - eq['excess_sharpe_annualized']:+.3f} vs equal", False),
    ("Realized 5-day CVaR 95%", pct(m["cvar_95_net_loss"]), f"{100*(m['cvar_95_net_loss'] - eq['cvar_95_net_loss']):+.2f} pp vs equal", True),
    ("Max drawdown (daily)", pct(m["daily_max_drawdown"], 1), f"{100*(m['daily_max_drawdown'] - eq['daily_max_drawdown']):+.1f} pp vs equal", False),
    ("Mean turnover per rebalance", pct(m["mean_l1_turnover"], 1), f"{100*(m['mean_l1_turnover'] - eq['mean_l1_turnover']):+.1f} pp vs equal", True),
]
for col, (label, value, delta, inverse) in zip(cols, kpis):
    col.metric(label, value, delta, delta_color="inverse" if inverse else "normal")
st.caption(f"{m['decisions']} five-day decisions. Metrics at {cost_used} bp come from the saved "
           f"{'base run' if cost_used == pdx.BASE_COST_BP else 'cost-sensitivity run (re-optimized at that cost)'}.")

left, right = st.columns([5, 6])
with left:
    paths = pdx.compound_paths(shown_dec, sorted({policy, "equal"}))
    fig = go.Figure()
    series = [(policy, SELECTED, pdx.POLICY_LABELS[policy])]
    if policy != "equal":
        series.append(("equal", EQUAL, "Equal weight"))
    for p, color, name in series:
        fig.add_trace(go.Scatter(x=pd.to_datetime(paths.index), y=paths[p], name=name, mode="lines",
                                 line=dict(color=color, width=2),
                                 hovertemplate="wealth %{y:.3f}<extra>" + name + "</extra>"))
    if show_sp500:
        sp500_path = pdx.sp500tr_wealth_path(universe, cap, period)
        fig.add_trace(go.Scatter(
            x=pd.to_datetime(sp500_path.index), y=sp500_path.to_numpy(),
            name="S&P 500 TR (gross)", mode="lines",
            line=dict(color="#315b51", width=2, dash="dot"),
            hovertemplate="wealth %{y:.3f}<extra>S&P 500 TR (gross)</extra>"))
    fig.update_layout(title=f"Wealth path, {cost_used} bp", height=360,
                      margin=dict(l=10, r=10, t=40, b=10), hovermode="x unified",
                      plot_bgcolor="white", legend=dict(orientation="h", y=-0.15),
                      yaxis=dict(gridcolor=GRID, title="Wealth"), xaxis=dict(gridcolor=GRID))
    st.plotly_chart(fig, width="stretch", alt="Historical wealth of the selected portfolio, equal weights, and optional S&P 500 total return benchmark")
    if show_sp500:
        st.metric("S&P 500 TR terminal wealth ($1 start, gross)", f"{sp500_path.iloc[-1]:.3f}")
        st.caption("External index reference on the same saved holding dates. It includes reinvested dividends "
                   "and assumes no index fees or trading costs. It is not a selectable asset or a policy "
                   "subject to this universe's weight cap; portfolio KPI deltas above still use equal weights.")
    st.caption(f"Portfolio paths use the {cost_used} bp decisions and net returns; "
               "the S&P 500 reference is gross of fees and trading costs.")

with right:
    st.markdown("**All saved policies at this cap and cost**")
    rows = []
    for p, mm in metrics.items():
        if p.startswith("group"):
            continue
        rows.append({"Policy": pdx.POLICY_LABELS.get(p, p).replace("Nominal CVaR · ", "CVaR · "), "Wealth": mm["terminal_wealth"],
                     "Sharpe": mm["excess_sharpe_annualized"], "CVaR 95%": 100 * mm["cvar_95_net_loss"],
                     "Max DD %": 100 * mm["daily_max_drawdown"], "Turnover %": 100 * mm["mean_l1_turnover"],
                     "_sel": p == policy})
    table = pd.DataFrame(rows).sort_values("Wealth", ascending=False)
    styled = (table.drop(columns="_sel").style
              .format({"Wealth": "{:.3f}", "Sharpe": "{:.3f}", "CVaR 95%": "{:.2f}",
                       "Max DD %": "{:.1f}", "Turnover %": "{:.1f}"})
              .apply(lambda r: ["font-weight: 700; background-color: #e8f1fc" if table.loc[r.name, "_sel"] else ""
                                for _ in r], axis=1))
    st.dataframe(styled, hide_index=True, width="stretch")

# ------------------------------------------------------------------ recommendation
st.subheader(f"Portfolio for forecast date {date}")
assets = pdx.asset_list(universe)
row = shown_dec[(shown_dec["decision_date"] == date) & (shown_dec["policy"] == policy)].iloc[0]
weights = np.array([row[f"weight_{a}"] for a in assets])
weights = np.where(np.abs(weights) < 1e-8, 0.0, weights)
equal_w = np.full(len(assets), 1 / len(assets))
snap = pdx.forecast_snapshot(universe, date)
shown_model = "ridge" if rule == "dro" else risk_model
risk_col = pdx.risk_column(universe, shown_model)
pr = pdx.portfolio_risk(universe, date, shown_model, weights, res.radius)
pr_eq = pdx.portfolio_risk(universe, date, shown_model, equal_w)
turnover = float(row["turnover_l1"])

c1, c2, c3, c4 = st.columns(4)
c1.metric("Predicted 5-day CVaR 95%", pct(pr["cvar"]), f"{100*(pr['cvar'] - pr_eq['cvar']):+.2f} pp vs equal",
          delta_color="inverse")
c2.metric("Expected 5-day return (trailing mean)", pct(pr["trailing_mean"], 3),
          f"{100*(pr['trailing_mean'] - pr_eq['trailing_mean']):+.3f} pp vs equal")
c3.metric("Turnover at this rebalance", pct(turnover, 1))
c4.metric(f"Trading cost at {cost_used} bp (bp of wealth)", f"{cost_used * turnover:.2f}")
extra = (f" DRO robust objective (CVaR + radius/(1−α)·‖w‖₂): {pct(pr['robust_cvar'])}."
         if "robust_cvar" in pr else "")
st.caption(f"Predicted CVaR uses the same {pr['scenarios']} completed joint residual scenarios as the saved backtest, "
           f"scaled by the saved {pdx.RISK_MODELS[shown_model][0]} forecasts for this date.{extra} "
           f"Turnover is measured from the drifted previous holdings of the saved {cost_used} bp path.")

wl, wr = st.columns([3, 2])
with wl:
    labels = [f"{a}" for a in assets]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=labels, y=100 * weights, name=pdx.POLICY_LABELS[policy], marker_color=SELECTED,
                         hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
    if policy != "equal":
        fig.add_trace(go.Scatter(x=labels, y=100 * equal_w, name="Equal weight", mode="markers",
                                 marker=dict(color=EQUAL, size=10, symbol="line-ew-open", line=dict(width=3)),
                                 hovertemplate="%{x}: %{y:.1f}% equal weight<extra></extra>"))
    if cap != "none":
        fig.add_hline(y=int(cap), line_dash="dot", line_color=MUTED,
                      annotation_text=f"cap {pdx.CAPS[cap]}", annotation_position="top right")
    fig.update_layout(title="Target weights", height=360, margin=dict(l=10, r=10, t=40, b=10),
                      plot_bgcolor="white", yaxis=dict(title="Weight (%)", gridcolor=GRID),
                      legend=dict(orientation="h", y=-0.2), bargap=0.25)
    st.plotly_chart(fig, width="stretch")
with wr:
    detail = pd.DataFrame({
        "Asset": assets,
        "Description": [pdx.ASSET_NAMES.get(a, a) for a in assets],
        "Weight %": 100 * weights,
        "Pred. risk %": 100 * snap[risk_col].to_numpy(),
        "5-day mean %": 100 * snap["return_mean"].to_numpy(),
    })
    st.markdown(f"**Per-asset forecasts ({pdx.RISK_MODELS[shown_model][0]})**")
    st.dataframe(detail.drop(columns="Description").style.format({"Weight %": "{:.1f}", "Pred. risk %": "{:.2f}",
                                      "5-day mean %": "{:.3f}"}),
                 hide_index=True, width="stretch", height=360)
    st.caption("Pred. risk %: forecast daily RMS of the five earned returns (t+2 … t+6). "
               "5-day mean %: trailing five-year mean of completed five-day returns (the return input).")

st.download_button("Download these weights (CSV)", detail.to_csv(index=False).encode(),
                   file_name=f"weights_{'decision' if decision_close else 'execution'}_{universe}_{cap}_{policy}_{date}.csv", mime="text/csv")

st.divider()
st.markdown(
    "**Read this before using the numbers.** Everything above is a historical backtest of saved research results, "
    "not a forecast of future returns and not investment advice. French industry portfolios are research "
    "constructs, transaction costs are assumed, and the 2015–2026 period had already been inspected during the "
    "project, so it is exploratory rather than a fresh holdout. Treasury series are yield-duration approximations. "
    "Settings and sources: `FROZEN_SETTINGS_AND_RUN.md`; prototype notes: `prototype/README.md`.")
