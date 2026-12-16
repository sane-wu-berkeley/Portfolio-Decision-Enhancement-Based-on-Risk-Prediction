"""Read-only data layer for the Team 5 interactive prototype.

Everything here reads frozen experiments and cost-specific paths reproduced
offline under ``prototype/cost_paths/``. Nothing is refit or re-optimized in
the dashboard. The only
calculation that is not a lookup is the predicted portfolio CVaR for a chosen
decision date: it rebuilds the 500-scenario bank exactly as the saved
backtests did (completed standardized residuals scaled by the selected model's
saved risk forecast) and evaluates the saved weights on it.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"

UNIVERSES = {
    "10": "10 industries",
    "17": "17 industries",
    "10+3": "10 industries + Treasury/gold",
    "17+3": "17 industries + Treasury/gold",
}
CAPS = {"10": "10%", "15": "15%", "20": "20%", "30": "30%", "none": "No cap"}
COSTS_BP = [0, 5, 10, 25]
BASE_COST_BP = 10
PERIODS = {
    "combined_2015_2026": "Continuous 2015 – Sep 2026",
    "historical_2015_2025": "2015 – 2025",
    "short_2026": "Short 2026 check (Jan – Sep)",
}

# Saved experiment folder for every (universe, cap) pair; see FROZEN_SETTINGS_AND_RUN.md.
RESULT_DIRS = {
    ("10", "10"): "industry10_cap10",
    ("10", "15"): "clean_re_run",
    ("10", "20"): "industry10_cap_sensitivity/cap20",
    ("10", "30"): "industry10_cap_sensitivity/cap30",
    ("10", "none"): "industry10_cap_sensitivity/no_cap",
    ("17", "10"): "industry17_cap10",
    ("17", "15"): "industry17_cap15",
    ("17", "20"): "industry17_cap20",
    ("17", "30"): "industry17_cap30",
    ("17", "none"): "industry17_no_cap",
}
for _u, _folder in (("10+3", "cross_asset_10plus3"), ("17+3", "cross_asset_17plus3")):
    for _c in CAPS:
        RESULT_DIRS[(_u, _c)] = f"{_folder}/{'no_cap' if _c == 'none' else 'cap' + _c}"

# Folder holding the saved validation + test forecasts used by each universe.
FORECAST_DIRS = {"10": "clean_re_run", "17": "industry17_cap20",
                 "10+3": "cross_asset_10plus3", "17+3": "cross_asset_17plus3"}
# Folder holding the authoritative frozen parameter file of each universe.
PARAM_DIRS = FORECAST_DIRS

RISK_MODELS = {
    "trailing": ("Trailing 5-day RMS (baseline)", "trailing_5d"),
    "ridge": ("Pooled log-risk Ridge (main model)", "ridge"),
    "lasso": ("LASSO (exploratory)", "lasso"),
    "pca": ("PCA-Ridge (exploratory)", None),  # column depends on frozen component count
    "gradient_boosting": ("Histogram gradient boosting (exploratory)", "gradient_boosting"),
    "mlp": ("MLP, 16 hidden units (exploratory)", "mlp"),
}
RULES = {"equal": "Equal weight", "nominal": "Nominal CVaR", "dro": "Wasserstein DRO"}
POLICY_LABELS = {
    "equal": "Equal weight",
    "nominal_trailing": "Nominal CVaR · trailing risk",
    "nominal_ridge": "Nominal CVaR · Ridge risk",
    "dro_ridge": "DRO · Ridge risk",
    "nominal_lasso": "Nominal CVaR · LASSO risk",
    "nominal_pca": "Nominal CVaR · PCA-Ridge risk",
    "nominal_gradient_boosting": "Nominal CVaR · gradient boosting risk",
    "nominal_mlp": "Nominal CVaR · MLP risk",
}
ASSET_NAMES = {
    "NoDur": "Consumer nondurables", "Durbl": "Consumer durables", "Manuf": "Manufacturing",
    "Enrgy": "Energy", "HiTec": "Business equipment / tech", "Telcm": "Telecom",
    "Shops": "Retail & wholesale", "Hlth": "Healthcare", "Utils": "Utilities", "Other": "Other",
    "Food": "Food", "Mines": "Mining & minerals", "Oil": "Oil & petroleum", "Clths": "Textiles & apparel",
    "Chems": "Chemicals", "Cnsum": "Consumer goods (drugs, soap, tobacco)", "Cnstr": "Construction",
    "Steel": "Steel", "FabPr": "Fabricated products", "Machn": "Machinery & business equipment",
    "Cars": "Automobiles", "Trans": "Transportation", "Rtail": "Retail", "Finan": "Finance",
    "Cash1Y": "1Y Treasury (yield approximation)", "Bond10Y": "10Y Treasury (yield approximation)",
    "Gold": "Gold spot price",
}


@dataclass(frozen=True)
class Selection:
    universe: str
    risk_model: str
    cap: str
    cost_bp: int
    rule: str
    use_radius: bool
    period: str


@dataclass
class Resolved:
    policy: str
    radius: float
    notes: list[str]
    cost_bp_for_metrics: int


def universe_params(universe: str) -> dict:
    return json.loads((EXP / PARAM_DIRS[universe] / "frozen_params.json").read_text())


def selected_radius(universe: str) -> float:
    return float(universe_params(universe)["dro_radius"])


def risk_column(universe: str, model: str) -> str:
    if model == "pca":
        return f"pca{universe_params(universe)['pca_components']}"
    return RISK_MODELS[model][1]


def resolve(sel: Selection) -> Resolved:
    """Map the user's inputs onto one saved policy and list any caveats."""
    notes: list[str] = []
    radius_star = selected_radius(sel.universe)
    radius = 0.0
    if sel.rule == "equal":
        policy = "equal"
    elif sel.rule == "dro":
        if sel.risk_model != "ridge":
            notes.append("DRO was only run with the Ridge risk forecast; showing DRO · Ridge.")
        if not sel.use_radius:
            policy = "nominal_ridge"
            notes.append("A zero DRO radius is identical to nominal CVaR; showing nominal CVaR · Ridge.")
        else:
            policy, radius = "dro_ridge", radius_star
            if radius_star == 0:
                notes.append("Validation selected a zero radius for this universe, so DRO equals nominal CVaR here.")
    else:
        policy = "nominal_" + sel.risk_model
    if sel.universe == "10" and sel.cap == "10":
        notes.append("With 10 assets and a 10% cap, the only feasible portfolio is equal weight.")
    cost_bp = sel.cost_bp
    if sel.cost_bp != BASE_COST_BP and policy not in ("equal", "nominal_trailing", "nominal_ridge", "dro_ridge"):
        notes.append(f"Cost sensitivity was saved only for equal / trailing / Ridge / DRO policies; "
                     f"metrics for this exploratory model are shown at the {BASE_COST_BP} bp base cost.")
        cost_bp = BASE_COST_BP
    if sel.universe in ("10+3", "17+3"):
        notes.append("Cash1Y and Bond10Y are yield-duration approximations, not traded total-return series.")
    return Resolved(policy, radius, notes, cost_bp)


# ---------------------------------------------------------------- loaders
@lru_cache(maxsize=None)
def decisions(universe: str, cap: str, period: str) -> pd.DataFrame:
    path = EXP / RESULT_DIRS[(universe, cap)] / f"{period}_decisions.csv"
    return pd.read_csv(path)


def cost_path_file(universe: str, cap: str, period: str, cost_bp: int) -> Path | None:
    if cost_bp == BASE_COST_BP or period != "combined_2015_2026":
        return None
    cap_folder = "no_cap" if cap == "none" else f"cap{cap}"
    return (ROOT / "prototype/cost_paths" / universe / cap_folder /
            f"{period}_{cost_bp:02}bp_decisions.csv")


@lru_cache(maxsize=None)
def cost_decisions(universe: str, cap: str, period: str, cost_bp: int) -> pd.DataFrame:
    path = cost_path_file(universe, cap, period, cost_bp)
    return decisions(universe, cap, period) if path is None else pd.read_csv(path)


def asset_list(universe: str, cap: str = "15") -> list[str]:
    cols = decisions(universe, cap, "combined_2015_2026").columns
    return [c[len("weight_"):] for c in cols if c.startswith("weight_")]


@lru_cache(maxsize=None)
def summary_metrics(universe: str, cap: str) -> dict:
    """{period: {cost_bp: {policy: metrics}}} from saved JSON results."""
    folder = EXP / RESULT_DIRS[(universe, cap)]
    base_file = folder / "test_decision_results.json"
    if not base_file.exists():
        base_file = folder / "decision_results.json"
    base = json.loads(base_file.read_text())
    out: dict = {}
    for period, block in base.items():
        out.setdefault(period, {})[BASE_COST_BP] = block["metrics"]
    for block in json.loads((folder / "cost_sensitivity_results.json").read_text()):
        bp = int(round(block["cost"] * 10000))
        period = block.get("period", "combined_2015_2026")
        merged = dict(out.get(period, {}).get(bp, {}))
        merged.update(block["metrics"])
        out.setdefault(period, {})[bp] = merged
    return out


@lru_cache(maxsize=None)
def forecasts(universe: str) -> pd.DataFrame:
    folder = EXP / FORECAST_DIRS[universe]
    frames = [pd.read_csv(folder / name) for name in ("validation_forecasts.csv", "test_forecasts.csv")]
    df = pd.concat(frames, ignore_index=True)
    return df.drop_duplicates(["decision_date", "industry"], keep="last")


@lru_cache(maxsize=None)
def _scenario_bank(universe: str) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Standardized joint residual vectors ordered as in the saved backtests."""
    assets = asset_list(universe)
    df = forecasts(universe)
    wide = lambda col: df.pivot(index="decision_date", columns="industry", values=col)[assets]
    shock = (wide("actual_return_5d") - wide("return_mean")) / np.maximum(wide("trailing_5d"), 1e-6)
    exits = df.groupby("decision_date")["exit_date"].first().loc[shock.index]
    order = np.lexsort((shock.index.values.astype(str), exits.values.astype(str)))
    return exits.values.astype(str)[order], shock.values[order], assets


def forecast_snapshot(universe: str, date: str) -> pd.DataFrame:
    df = forecasts(universe)
    snap = df[df["decision_date"] == date].set_index("industry")
    return snap.loc[asset_list(universe)]


def scenario_matrix(universe: str, date: str, model: str) -> np.ndarray:
    """500 scenario five-day returns for ``date`` under the saved ``model`` forecasts."""
    params = universe_params(universe)
    exits, shocks, assets = _scenario_bank(universe)
    completed = shocks[exits <= date][-params["scenario_count"]:]
    snap = forecast_snapshot(universe, date)
    mu = snap["return_mean"].to_numpy()
    risk = snap[risk_column(universe, model)].to_numpy()
    return mu + completed * risk


def empirical_cvar(losses: np.ndarray, alpha: float = 0.95) -> float:
    """Evaluate the same empirical CVaR epigraph as the optimizer."""
    eta = np.quantile(losses, alpha, method="inverted_cdf")
    return float(eta + np.maximum(losses - eta, 0).mean() / (1 - alpha))


def portfolio_risk(universe: str, date: str, model: str, weights: np.ndarray, radius: float = 0.0) -> dict:
    scen = scenario_matrix(universe, date, model)
    port = scen @ weights
    cvar = empirical_cvar(-port)
    out = {"cvar": cvar, "expected": float(scen.mean(axis=0) @ weights),
           "trailing_mean": float(forecast_snapshot(universe, date)["return_mean"].to_numpy() @ weights),
           "scenarios": len(scen)}
    if radius > 0:
        out["robust_cvar"] = cvar + radius / 0.05 * float(np.linalg.norm(weights))
    return out


def policy_model(policy: str) -> str:
    """Risk model whose forecasts drive a saved policy's scenarios."""
    if policy == "equal":
        return "ridge"
    if policy.startswith("dro"):
        return "ridge"
    return policy[len("nominal_"):]


@lru_cache(maxsize=1)
def decision_close_results() -> tuple[dict, pd.DataFrame]:
    folder = EXP / "matched_timing"
    metrics = json.loads((folder / "results.json").read_text())["decision_close"]
    return metrics, pd.read_csv(folder / "decision_close.csv")


def wealth_paths(universe: str, cap: str, period: str, policies: list[str],
                 cost_bp: int = BASE_COST_BP) -> pd.DataFrame:
    df = cost_decisions(universe, cap, period, cost_bp)
    return compound_paths(df, policies)


def compound_paths(df: pd.DataFrame, policies: list[str]) -> pd.DataFrame:
    df = df[df["policy"].isin(policies)]
    piv = df.pivot(index="exit_date", columns="policy", values="net_five_day_return").sort_index()
    wealth = (1 + piv).cumprod()
    first = df["execution_date"].min()
    start = pd.DataFrame({p: [1.0] for p in wealth.columns}, index=[first])
    return pd.concat([start, wealth])


@lru_cache(maxsize=None)
def sp500tr_wealth_path(universe: str, cap: str, period: str) -> pd.Series:
    """Gross S&P 500 total-return index on the saved execution/exit calendar.

    This is an external, passive reference, never an optimized asset or a
    replacement for the equal-weight policy baseline.
    """
    levels = pd.read_csv(ROOT / "prototype/benchmarks/sp500tr_daily.csv")
    if levels["date"].duplicated().any() or (levels["index_level"] <= 0).any():
        raise ValueError("Invalid S&P 500 total-return index snapshot")
    levels = levels.set_index("date")["index_level"]
    dates = decisions(universe, cap, period)
    dates = dates.loc[dates["policy"] == "equal", ["execution_date", "exit_date"]]
    dates = dates.drop_duplicates().sort_values("exit_date")
    if dates.empty:
        raise ValueError("No saved decision dates for S&P 500 comparison")
    missing = (set(dates["execution_date"]) | set(dates["exit_date"])) - set(levels.index)
    if missing:
        raise ValueError(f"S&P 500 TR is missing {len(missing)} saved execution/exit dates")
    executions = dates["execution_date"].to_numpy()
    exits = dates["exit_date"].to_numpy()
    if not np.array_equal(executions[1:], exits[:-1]):
        raise ValueError("Saved intervals are not continuous; passive benchmark needs review")
    period_returns = levels.loc[exits].to_numpy() / levels.loc[executions].to_numpy() - 1
    values = np.r_[1.0, np.cumprod(1 + period_returns)]
    return pd.Series(values, index=[executions[0], *exits], name="S&P 500 TR (gross)")
