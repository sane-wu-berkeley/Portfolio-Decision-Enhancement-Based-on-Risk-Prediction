"""Apply frozen mixed-universe forecast settings to 2015–Sep 2026."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
MODELS = ("trailing_5d", "ridge", "gradient_boosting", "mlp", "lasso", "pca2", "pca3")


def load():
    spec = importlib.util.spec_from_file_location("mixed_selection", HERE / "01_fit_and_select.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    frozen = HERE / "frozen_params.json"
    if hashlib.sha256(frozen.read_bytes()).hexdigest() != (HERE / "frozen_params.sha256").read_text().strip():
        raise ValueError("Frozen settings hash mismatch")
    params = json.loads(frozen.read_text())
    for name, expected in params["selection_inputs_sha256"].items():
        if hashlib.sha256((DATA / name).read_bytes()).hexdigest() != expected:
            raise ValueError("Restricted input hash mismatch")
    mod = load()
    panel = mod.build_panel(mod.read_daily(DATA / "mixed_returns_through_2026_09.csv"),
                            mod.read_vix(DATA / "VIXCLS_through_2026_09.csv"))
    assert panel["daily_dates"][-1] == "2026-09-30"
    months = sorted(set(str(d)[:7] for d in panel["decision_dates"] if d >= "2015-01-01"))
    rows, pca = [], []
    for n, month in enumerate(months, 1):
        train, select, audit = mod.monthly_masks(panel, month)
        mod.write_audit(audit, "FROZEN_TEST_FIT_AND_EVAL")
        pred = mod.forecast_month(panel, train, select, params["ridge_alpha"], params["lasso_alpha"])
        mod.append_forecasts(panel, select, pred, rows, "2026-10-01")
        pca.append(pred["pca_explained"].tolist())
        if n % 12 == 0 or n == len(months):
            print(f"Monthly test refits {n}/{len(months)}", flush=True)
    mod.save_csv(HERE / "test_forecasts.csv", rows)
    slices = {"combined_2015_2026": rows,
              "historical_2015_2025": [r for r in rows if r["decision_date"] < "2026-01-01"],
              "short_2026": [r for r in rows if r["decision_date"] >= "2026-01-01"]}
    result = {"periods": {period: {model: mod.scores(part, model) for model in MODELS}
                          for period, part in slices.items()},
              "monthly_refits": len(months),
              "pca_mean_variance_ratio": np.mean(pca, axis=0).tolist(),
              "asset_count": mod.N_ASSETS}
    (HERE / "test_forecast_results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"monthly_refits": len(months), "forecast_rows": len(rows),
                      "combined_mae": {m: result["periods"]["combined_2015_2026"][m]["mae"] for m in MODELS}}, indent=2))


if __name__ == "__main__":
    main()
