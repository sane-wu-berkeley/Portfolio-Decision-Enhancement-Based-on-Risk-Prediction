"""Build a readable table after both robustness-study stages finish."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from complexity_robustness_study import bootstrap, load_baseline


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "complexity_robustness"


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def main() -> None:
    validation = load(OUT / "validation_results.json")
    test = load(OUT / "exploratory_test_results.json")
    choices = load(OUT / "validation_choices.json")
    original_v = {
        "rolling_mean": load(ROOT / "reports" / "rolling_mean_validation_metrics.json")["overall"],
        "ridge": load(ROOT / "reports" / "ridge_validation_metrics.json")["overall"],
    }
    nonlinear_v = load(ROOT / "reports" / "nonlinear_validation_metrics.json")
    original_v["random_forest"] = nonlinear_v["selected"]["random_forest"]["overall"]
    original_v["mlp"] = nonlinear_v["selected"]["mlp"]["overall"]
    original_t = {name: value["overall"] for name, value in
                  load(ROOT / "reports" / "test_forecast_metrics.json")["models"].items()}
    baseline_test = load_baseline("test")
    baseline_gap_mae = original_t["rolling_mean"]["mae"] - original_v["rolling_mean"]["mae"]
    baseline_gap_rmse = original_t["rolling_mean"]["rmse"] - original_v["rolling_mean"]["rmse"]

    rows = []
    def add(name: str, family: str, val: dict, tst: dict,
            train: float | None, interval: list[float] | None,
            status: str) -> None:
        rows.append({
            "setting": name, "family": family, "status": status,
            "train_mae": train,
            "validation_mae": val["mae"], "validation_rmse": val["rmse"],
            "test_mae": tst["mae"], "test_rmse": tst["rmse"],
            "mae_gap_test_minus_validation": tst["mae"] - val["mae"],
            "rmse_gap_test_minus_validation": tst["rmse"] - val["rmse"],
            "mae_excess_gap_vs_baseline": (tst["mae"] - val["mae"]) - baseline_gap_mae,
            "rmse_excess_gap_vs_baseline": (tst["rmse"] - val["rmse"]) - baseline_gap_rmse,
            "test_mae_improvement_vs_baseline": original_t["rolling_mean"]["mae"] - tst["mae"],
            "test_mae_improvement_interval_low": None if interval is None else interval[0],
            "test_mae_improvement_interval_high": None if interval is None else interval[1],
        })
    for kind in ("rolling_mean", "ridge", "random_forest", "mlp"):
        with (ROOT / "data" / "processed" / f"{kind}_test_predictions.csv").open(newline="") as handle:
            original_predictions = [{"decision_date": row["decision_date"],
                                     "industry": row["industry"],
                                     "actual": float(row["actual_return_5d"]),
                                     "predicted": float(row["predicted_return_5d"])}
                                    for row in csv.DictReader(handle)]
        original_interval = bootstrap(original_predictions, baseline_test)["descriptive_95pct_interval"]
        add(f"original_{kind}", kind, original_v[kind], original_t[kind],
            None, original_interval, "original frozen main result")
    for name, val in validation["results"].items():
        if name in ("rolling_mean_unchanged", "reduced_rolling_mean_unchanged"):
            if name == "reduced_rolling_mean_unchanged":
                add(name, "rolling_mean", val, test["results"][name], None, [0.0, 0.0],
                    "feature-free baseline unchanged")
            continue
        tst = test["results"][name]
        interval = tst["paired_vs_rolling_mean"]["descriptive_95pct_interval"]
        family = name.split("_")[0]
        status = "validation selected" if (
            name == f"ridge_alpha_{choices['ridge_alpha']:g}" or
            name == f"forest_{choices['forest_spec_name']}" or
            name == "mlp_adam_early_stop"
        ) else "exploratory candidate"
        add(name, family, val, tst, val.get("mean_in_window_train_mae"), interval, status)
    path = OUT / "results_table.csv"
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Complexity and feature-screening robustness study",
        "",
        "The original 2015–2025 test was already inspected. All new test comparisons are exploratory. The original frozen files and baseline were not changed.",
        "",
        f"**Validation-frozen choices:** Ridge alpha {choices['ridge_alpha']:g}; forest {choices['forest_spec_name']}; training-only feature screen dropped {', '.join(choices['feature_screen']['dropped'])}.",
        "",
        "Scores are percentage points of five-day return. The gap is test minus validation MAE; it can reflect a change in market regime, so it is not by itself proof of overfitting. The excess gap subtracts the rolling-mean gap. Paired test-MAE intervals use 1,000 moving-block resamples of 20 consecutive decision dates; they are descriptive and unadjusted for multiple settings.",
        "",
        "| Setting | Train MAE | Val MAE | Val RMSE | Test MAE | Test RMSE | MAE gap | Excess gap | Test MAE gain vs mean [95% block interval] |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    pct = lambda x: "—" if x is None else f"{100 * x:.4f}"
    for row in rows:
        gain = f"{pct(row['test_mae_improvement_vs_baseline'])}"
        if row["test_mae_improvement_interval_low"] is not None:
            gain += f" [{pct(row['test_mae_improvement_interval_low'])}, {pct(row['test_mae_improvement_interval_high'])}]"
        lines.append("| " + " | ".join((
            row["setting"], pct(row["train_mae"]), pct(row["validation_mae"]),
            pct(row["validation_rmse"]), pct(row["test_mae"]), pct(row["test_rmse"]),
            pct(row["mae_gap_test_minus_validation"]), pct(row["mae_excess_gap_vs_baseline"]),
            gain,
        )) + " |")
    lines.extend([
        "", "## Early stopping", "",
        "The original MLP used L-BFGS with an 800-iteration/function-call cap and no early stopping; it was not a fixed-epoch Adam model. This study adds both a fixed 100-epoch Adam control and an Adam model with a chronological inner holdout and patience 10. Each monthly refit chooses its own epoch count using only completed historical labels, then retrains on the full eligible window for that count.",
        "",
        f"Chosen epochs (validation refits): min {validation['early_stopping']['chosen_epoch_min']}, median {validation['early_stopping']['chosen_epoch_median']:.1f}, max {validation['early_stopping']['chosen_epoch_max']}; test refits: min {test['early_stopping']['chosen_epoch_min']}, median {test['early_stopping']['chosen_epoch_median']:.1f}, max {test['early_stopping']['chosen_epoch_max']}. The cap of 100 epochs was selected for {sum(e == 100 for e in validation['early_stopping']['chosen_epochs_all'])} of 600 validation refits and {sum(e == 100 for e in test['early_stopping']['chosen_epochs_all'])} of 1,320 test refits.",
        "", "## Interpretation", "",
        "**Ridge.** Validation retained alpha 1. The in-window training MAE rises from 2.2895 to 2.3045 percentage points as alpha goes from 1 to 1000, while validation MAE rises from 1.8096 to 1.8140: extra shrinkage erases the weak validation gain. Some larger penalties have a smaller raw test-minus-validation gap, but this mostly makes Ridge nearly identical to the rolling mean. Alpha 10 has test MAE 2.0783 versus 2.0814 for the baseline; its unadjusted paired interval includes zero, and alpha 10 was not validation-selected. Very high penalties show tiny positive unadjusted intervals, but were not selected on validation, were part of a multiple-setting exploratory test, and make predictions almost identical to the baseline. They are not a defensible new main model.",
        "",
        "**Forest.** The deeper original forest has lower in-window training MAE (2.0917) than the depth-3/50-leaf forest (2.2047), but worse validation MAE (1.8244 versus 1.8160). This is consistent with fitting idiosyncratic training variation. The validation-selected simpler forest improves test MAE from 2.1470 to 2.1156 and reduces the raw MAE gap from 0.3226 to 0.2997 percentage points. It remains worse than the rolling mean's 2.0814; its paired interval for improvement over that baseline is entirely negative.",
        "",
        "**MLP.** Chronological patience-10 early stopping gives validation/test MAE 1.8102/2.0863, versus 1.8064/2.0811 for a fixed 100-epoch Adam control, and 1.8099/2.0858 for the original L-BFGS MLP. Early stopping does not close the gap here. The fixed-Adam point estimate barely beats the rolling mean on test MAE, but its paired interval spans zero. Solver changes also prevent attributing differences from the original L-BFGS model solely to early stopping.",
        "",
        "**Feature screen.** A forest fitted only on 2000–2009 training rows ranked `momentum_5` and `cross_momentum_5_mean` lowest; dropping exactly these two leaves six of eight features. Reduced-feature Ridge and MLP move close to the baseline but do not achieve a paired gain, and reduced-feature forest deteriorates. The rolling mean is unchanged because it uses no features.",
        "",
        "**Conclusion.** The original forest and low-penalty Ridge show patterns consistent with some sensitivity to noisy training variation. This is not proof that every learned relationship is noise. No validation-selected complexity or screening change shows a robust test MAE gain over the rolling mean. Keep the four-model and original DRO comparison as the main analysis; place this study in an exploratory robustness section, emphasizing that simpler forests reduce damage but do not overturn the baseline result.",
        "",
        "Feature importances are impurity-based and correlated momentum windows can split importance among themselves. The ranking is a training-only screening heuristic, not a causal feature explanation. The rolling mean has no input features, so its reduced-feature version is identical.",
        "",
        "Reproduce from the project root: `.venv/bin/python src/complexity_robustness_study.py validation`, then `.venv/bin/python src/complexity_robustness_study.py test`, then `.venv/bin/python src/summarize_complexity_robustness.py`.",
    ])
    (OUT / "results_and_interpretation.md").write_text("\n".join(lines) + "\n")
    print(f"Wrote {len(rows)} setting rows to {path}")


if __name__ == "__main__":
    main()
