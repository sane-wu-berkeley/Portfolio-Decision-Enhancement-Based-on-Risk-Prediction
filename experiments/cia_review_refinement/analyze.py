"""Read-only subgroup checks proposed by Cia; no model fitting or selection."""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SOURCES = {
    "10": ROOT / "experiments/clean_re_run/test_forecasts.csv",
    "17": ROOT / "experiments/industry17_cap20/test_forecasts.csv",
    "10+3": ROOT / "experiments/cross_asset_10plus3/test_forecasts.csv",
    "17+3": ROOT / "experiments/cross_asset_17plus3/test_forecasts.csv",
}
INDUSTRIES_10 = {"NoDur", "Durbl", "Manuf", "Enrgy", "HiTec", "Telcm", "Shops", "Hlth", "Utils", "Other"}
INDUSTRIES_17 = {"Food", "Mines", "Oil", "Clths", "Durbl", "Chems", "Cnsum", "Cnstr", "Steel", "FabPr", "Machn", "Cars", "Trans", "Utils", "Rtail", "Finan", "Other"}
ADDED = {"Cash1Y", "Bond10Y", "Gold"}


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def mae(rows: list[dict], col: str) -> float:
    return 100 * sum(abs(float(r["actual_volatility"]) - float(r[col])) for r in rows) / len(rows)


def summarize(rows: list[dict], label: str) -> dict:
    trail, ridge = mae(rows, "trailing_5d"), mae(rows, "ridge")
    return {"group": label, "n": len(rows), "trailing_mae_pct": trail,
            "ridge_mae_pct": ridge, "improvement_pct": 100 * (trail-ridge)/trail,
            "ridge_minus_trailing_pp": ridge-trail}


def write_csv(name: str, rows: list[dict]) -> None:
    with (HERE/name).open("w", newline="") as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def main() -> None:
    data={k:read_rows(v) for k,v in SOURCES.items()}
    for u,rows in data.items():
        expected=INDUSTRIES_10 if u.startswith("10") else INDUSTRIES_17
        if set(r["industry"] for r in rows) != (expected | (ADDED if "+3" in u else set())):
            raise ValueError(f"Unexpected assets in {u}")
        if len(rows) != len(set((r["decision_date"],r["industry"]) for r in rows)):
            raise ValueError(f"Duplicate asset/date in {u}")
    # Industry subgroup scoring uses the same saved combined 2015--2026 periods.
    ind=[]
    for u in ("10","17"):
        groups=defaultdict(list)
        for row in data[u]: groups[row["industry"]].append(row)
        for name in sorted(groups): ind.append({"universe":u,"industry":name,**summarize(groups[name],name)})
    write_csv("industry_forecast_mae.csv",ind)

    # The VIX threshold is determined solely from 2010--2014 observations.
    vix={}
    for row in read_rows(ROOT / "experiments/risk_forecast_final/data/VIXCLS_through_2026_09.csv"):
        if row["VIXCLS"] not in ("", "."):
            vix[row["observation_date"]]=float(row["VIXCLS"])
    threshold=median(v for d,v in vix.items() if "2010-01-01"<=d<"2015-01-01")
    stress=[]
    for u,rows in data.items():
        if any(r["decision_date"] not in vix for r in rows):
            raise ValueError(f"Missing same-day VIX for {u}; do not substitute future values")
        for state in ("low","high"):
            chosen=[r for r in rows if (vix[r["decision_date"]] >= threshold) == (state=="high")]
            stress.append({"universe":u,"vix_state":state,"validation_vix_median":threshold,
                "n_dates":len({r["decision_date"] for r in chosen}),**summarize(chosen,state)})
    write_csv("vix_state_forecast_mae.csv",stress)

    decisions=read_rows(ROOT / "experiments/clean_re_run/combined_2015_2026_decisions.csv")
    decision_stress=[]
    for policy in ("equal","nominal_trailing","nominal_ridge"):
        for state in ("low","high"):
            chosen=[r for r in decisions if r["policy"]==policy and
                (vix[r["decision_date"]] >= threshold)==(state=="high")]
            returns=[float(r["net_five_day_return"]) for r in chosen]
            tail=max(1,math.ceil(.05*len(returns)))
            decision_stress.append({"policy":policy,"vix_state":state,"n_decisions":len(chosen),
                "mean_turnover_l1":sum(float(r["turnover_l1"]) for r in chosen)/len(chosen),
                "cvar95_net_loss_pct":-100*sum(sorted(returns)[:tail])/tail})
    write_csv("vix_state_decision_outcomes.csv",decision_stress)

    # Common asset/date comparison: an added asset must not mechanically lower
    # an equity-only score. This still compares two separately fitted models.
    matched=[]
    for original,mixed,assets in (("10","10+3",INDUSTRIES_10),("17","17+3",INDUSTRIES_17)):
        a={(r["decision_date"],r["industry"]):r for r in data[original] if r["industry"] in assets}
        b={(r["decision_date"],r["industry"]):r for r in data[mixed] if r["industry"] in assets}
        keys=sorted(set(a)&set(b))
        if not keys: raise ValueError("No matched rows")
        base_rows=[a[k] for k in keys]; mixed_rows=[b[k] for k in keys]
        mixed_assets=[r for r in data[mixed] if r["industry"] in ADDED]
        for source,subset in ((original,base_rows),(mixed+" equity",mixed_rows),(mixed+" added",mixed_assets)):
            matched.append({"comparison":original+" vs "+mixed,"source":source,**summarize(subset,source)})
    write_csv("matched_mixed_universe_mae.csv",matched)

    def table(rows,cols):
        return "\n".join(["| "+" | ".join(cols)+" |","|"+"|".join("---" for _ in cols)+"|"]+
            ["| "+" | ".join(str(r[c]) if c in ("universe","industry","vix_state","comparison","source","policy","n_dates","n_decisions","n")
                              else f"{r[c]:.3f}" for c in cols)+" |" for r in rows])
    lines=["# Cia review: saved-result subgroup checks","",
      "All results are exploratory because 2015--2026 was previously inspected. Only saved forecasts are read; no model, penalty, or policy is refitted. MAE and differences are percentage points of daily RMS risk. The VIX split uses the median of 2010--2014 available daily closes, chosen without later outcomes. A high-VIX date is at or above that threshold. VIX is a state observable at the decision close, not a causal treatment.","",
      "## Industry-level performance (equity-only runs)","",
      table(ind,["universe","industry","n","trailing_mae_pct","ridge_mae_pct","improvement_pct"]),"",
      "## Decision-date VIX state","",
      table(stress,["universe","vix_state","n_dates","trailing_mae_pct","ridge_mae_pct","improvement_pct"]),"",
      "The following conditional portfolio outcomes use the saved 10-industry, 15%-cap, 10-bp decision paths. Group membership is set from VIX at the decision close. Tail estimates have fewer observations than the full test and are descriptive; these rows are not separate cumulative-wealth backtests.","",
      table(decision_stress,["policy","vix_state","n_decisions","mean_turnover_l1","cvar95_net_loss_pct"]),"",
      "## Matched equity assets versus mixed universes","",
      table(matched,["comparison","source","n","trailing_mae_pct","ridge_mae_pct"]),"",
      "The matched equity rows use identical industry/date keys, but the equity-only and mixed-universe Ridge models were fitted separately. A difference is descriptive; it does not identify a causal benefit of adding assets. The added-asset MAE is reported separately. Portfolio diversification effects must be evaluated from matched decisions, not inferred from pooled forecast MAE."]
    (HERE/"RESULTS.md").write_text("\n".join(lines)+"\n")
    print(f"validation VIX median {threshold:.3f}; {len(ind)} industries; {len(stress)} state rows; {len(matched)} matched rows")


if __name__=="__main__": main()
