# Frozen settings and reproduction

Use this sheet to reproduce the **saved final-report analysis**. The project contains several successive experiments; there is no single parameter file that governs every table. This sheet identifies the source for each result and keeps the main ten-industry study distinct from later exploratory extensions. The dashboard reads saved outputs. Its launch and verification steps appear below.

## Reproduce the timing comparison in Table 4

Run `.venv/bin/python experiments/matched_timing/compare_timing.py` with the installed environment. It reads frozen ten-industry forecasts, replays all eight original policies and verifies their saved weights, trades and returns. It then sets the targets a day earlier on the identical 590 dates using the same 500 shocks per decision. The script writes only `experiments/matched_timing/decision_close.csv` and `experiments/matched_timing/results.json`. A dollar grows to 3.684 for the decision-close Ridge policy and 3.685 for the execution-close simulation. The 15% cap, assumed 10 bp cost and preselected DRO radius apply to both runs.

The primary comparison fixes the target at the forecast close, using the holdings at that close in the penalty. The prior position then earns the return through the next close. Actual trades are charged against the drifted position there. The first trade starts from equal weights at execution in both simulations. The earlier grid uses the execution-close holdings in the objective as well, an idealization that presumes simultaneous observation and execution. The sensitivity tests in other universes and at other caps or costs retain their original conventions.

The team inspected the evaluation years during development. The timing comparison and uncertainty intervals describe these paths conditional on the settings used. A prospective assessment would require later observations collected after the design was fixed.

## What is frozen

| Item | Final-report ten-industry reference |
|---|---|
| Assets | Kenneth French 10 value-weighted industry portfolios |
| Source vintage | Saved September 2026 French return archive and saved VIX snapshot; see `data/raw/SOURCES.md` and the restricted input manifest |
| Initial periods | 2000–2009 development, 2010–2014 validation, 2015–September 2026 exploratory evaluation |
| Forecast target | Daily RMS of the five earned daily returns, dates `t+2` through `t+6` |
| Decision timing | Information through close `t`, assumed execution at close `t+1`, rebalance every five trading days |
| Monthly fit | Trailing five calendar years; use only outcomes whose exit date has passed; fit scaling on eligible rows only |
| Prediction baseline | Trailing five-day RMS risk |
| Main forecast | Pooled log-risk Ridge, alpha **10** |
| Other forecasts | LASSO alpha **0.01**; PCA-Ridge **3** components; histogram boosting 100 iterations, 15 maximum leaves, 80 minimum samples per leaf, L2 10; MLP one 16-unit hidden layer, alpha 10, at most 120 epochs, early stopping |
| Return input | Common trailing five-year mean of completed five-day returns; no validated ML return forecast |
| Scenario bank | 500 most recent completed **joint** standardized return-residual vectors, scaled by current predicted risk |
| Portfolio rule | Long-only, fully invested, empirical 95% loss CVaR plus proportional turnover cost |
| Main cap/cost | 15% per industry; 10 basis points per unit of L1 turnover |
| DRO | Euclidean-ground, type-1 Wasserstein radius **0.0001** in the clean rerun; zero radius is nominal CVaR |
| Selection | Ridge/PCA/radius from pre-2015 validation; LASSO/K-means from training-only CV/silhouette; fixed nonlinear settings inherited from an earlier pilot |
| Uncertainty | Paired moving-block intervals, 12 portfolio decisions or 60 daily origins per block, 5,000 draws, base seed 20261204 |

The authoritative machine-readable file is [`experiments/clean_re_run/frozen_params.json`](experiments/clean_re_run/frozen_params.json). Its companion SHA-256 file and the input hashes are checked by the evaluation script. The ten-industry forecasts and original execution-close results come from this **clean rerun**, including wealth 3.761 for equal weights and 3.685 for capped nominal Ridge on the continuous 2015–2026 path. The original `risk_forecast_final` pilot instead used Ridge alpha 100 and a separately selected DRO radius; do not substitute its results or settings.

### Settings that differ across reported universes

| Universe | Authoritative parameter file | Ridge alpha | LASSO alpha | PCA components | Selected DRO radius | Parent cap for selection |
|---|---|---:|---:|---:|---:|---:|
| 10 industries | `clean_re_run/frozen_params.json` | 10 | 0.01 | 3 | 0.0001 | 15% |
| 17 industries | `industry17_cap20/frozen_params.json` | 10 | 0.03 | 3 | 0.00025 | 20% |
| 10 industries + 3 assets | `cross_asset_10plus3/frozen_params.json` | 100 | 0.01 | 2 | 0.001 | 20% |
| 17 industries + 3 assets | `cross_asset_17plus3/frozen_params.json` | 100 | 0.03 | 2 | 0 | 20% |

All four parent configurations use 500 scenarios, 95% CVaR and 10 bp base cost. The 17-industry **15%** sensitivity inherits the 20%-cap model selections and radius; it does not retune them. The ten-industry 20%/30%/no-cap runs inherit the clean-rerun forecasts and radius. The 10+3 and 17+3 cap grids likewise use their parent forecasts and selected radii. The added Treasury returns are **yield-duration approximations**, and gold is a price-return series; see `experiments/cross_asset_feasibility/DATA_SOURCES.md`.

The later 3/5/10-year lookback and 1/2/5/10/15/20/30-day horizon checks are **separate exploratory robustness experiments** with their own pre-2015 selections. They do not replace the five-day main results. The 30-day horizon was added after other horizon outcomes were inspected. The return–risk multi-objective feasibility test is also separate: validation selected return reward **gamma = 0**, so it did not change the main objective.

## Run environment

Run commands from the repository root. The analysis was tested on Python 3.14.6. The commands below **write into their own experiment folders and replace those folders' generated outputs**. Use a copy of the project when you want to preserve the exact existing result files byte-for-byte. Do not copy a parameter file between universes.

Create an environment on macOS or Linux and check the installed dependencies.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt -r prototype/requirements.txt
.venv/bin/python -V
.venv/bin/python -m pip check
```

## Reproduce the base ten-industry forecasts and execution-close tables

The selection step reads only the physically restricted 2000–2014 inputs. The evaluation step verifies the frozen parameter hash and then loads the later data.

```sh
.venv/bin/python experiments/clean_re_run/01_fit_and_select.py
.venv/bin/python experiments/clean_re_run/02_test_evaluate.py
.venv/bin/python experiments/clean_re_run/03_uncertainty_analysis.py
```

Check `experiments/clean_re_run/CLEAN_RE_RUN_REPORT.md`, `final_tables.md`, `bootstrap_intervals.json`, and `LEAKAGE_AUDIT.log`. The saved run had 590 continuous 2015–2026 decisions, 552 in 2015–2025 and 37 in the short 2026 check. The selection script regenerates `frozen_params.json`; run it only when reproducing in a copy. For an evaluation against the **already saved** selections, begin with `02_test_evaluate.py`, then `03_uncertainty_analysis.py`.

## Reproduce cap and universe extensions

Run each sequence only when that specific appendix/table must be regenerated:

```sh
# Ten-industry 20%, 30%, and no-cap sensitivity (uses clean-rerun forecasts)
.venv/bin/python experiments/industry10_cap_sensitivity/run_cap_sensitivity.py
.venv/bin/python experiments/industry10_cap_sensitivity/analyze_caps.py

# Seventeen-industry parent, 20% cap
.venv/bin/python experiments/industry17_cap20/00_prepare_data.py
.venv/bin/python experiments/industry17_cap20/01_fit_and_select.py
.venv/bin/python experiments/industry17_cap20/02_test_evaluate.py
.venv/bin/python experiments/industry17_cap20/03_uncertainty_analysis.py

# Seventeen-industry 15% sensitivity: inherited selections; do not run selection
.venv/bin/python experiments/industry17_cap15/02_test_evaluate.py
.venv/bin/python experiments/industry17_cap15/03_uncertainty_analysis.py
.venv/bin/python experiments/industry17_cap15/04_compare_caps.py
```

The 17-industry 10%/30%/no-cap rows are saved in their own `industry17_cap10`, `industry17_cap30`, and `industry17_no_cap` folders. Consult each folder's README before regenerating it. Mixed-universe sequences are:

```sh
# Replace UNIVERSE with cross_asset_10plus3 or cross_asset_17plus3
.venv/bin/python experiments/UNIVERSE/01_fit_and_select.py
.venv/bin/python experiments/UNIVERSE/02_generate_test_forecasts.py
.venv/bin/python experiments/UNIVERSE/03_run_all_caps.py
.venv/bin/python experiments/UNIVERSE/04_analyze_results.py
.venv/bin/python experiments/UNIVERSE/05_cvar_sensitivity.py
```

`UNIVERSE` above is a placeholder in the command path; substitute one of the two actual folder names before running. These extensions are exploratory because the test years had already been inspected and the universe/cap variants were added later.

## Reproduce the TA robustness checks

For `NAME`, use `industry10`, `industry17`, `industry10_plus3`, or `industry17_plus3`. Each command writes to that universe's separate robustness folder. The 16-unit backpropagation MLP check has its own subsequent sequence.

```sh
.venv/bin/python experiments/ta_time_horizon_robustness/run_robustness.py select --universe NAME
.venv/bin/python experiments/ta_time_horizon_robustness/run_robustness.py evaluate --universe NAME
.venv/bin/python experiments/ta_time_horizon_robustness/decision_horizons.py --universe NAME
.venv/bin/python experiments/ta_time_horizon_robustness/summarize.py --universe NAME

.venv/bin/python experiments/ta_time_horizon_robustness/mlp_backprop.py validation --universe NAME
.venv/bin/python experiments/ta_time_horizon_robustness/mlp_backprop.py evaluation --universe NAME
.venv/bin/python experiments/ta_time_horizon_robustness/decision_mlp.py --universe NAME
.venv/bin/python experiments/ta_time_horizon_robustness/summarize_mlp.py --universe NAME
```

Read `experiments/ta_time_horizon_robustness/CROSS_UNIVERSE_SUMMARY.md` and `MLP_CROSS_UNIVERSE_SUMMARY.md` for the saved findings. Every reported later-period comparison remains exploratory; do not relabel 2015–2026 as a fresh statistical holdout.

## Rebuild the report PDF

The report source is `outputs/Team5_Final_Consolidated_Report.tex`. It includes existing chart files from `outputs/discussion_charts/` and needs Tectonic:

```sh
tectonic -X compile outputs/Team5_Final_Consolidated_Report.tex --outdir outputs
```

## Read the results and launch the prototype

The following commands use the saved forecasts and trades. The first two regenerate the comparison and subgroup tables. The prototype check verifies wealth, scenario tails and selected first-date weights. It does not write new decisions.

```sh
.venv/bin/python src/compare_weekly_targets.py
.venv/bin/python experiments/cia_review_refinement/analyze.py
.venv/bin/python prototype/check_prototype.py
.venv/bin/python -m streamlit run prototype/app.py
```

For Table 1, the analysis aligns 2,760 trading dates across ten industries in 2015–2025. It uses 5,000 circular paired resamples of 60-day blocks with seed 20261215. Each block preserves all ten industries. The comparison is exploratory. The existing risk backtest additionally extends through September 2026. See `prototype/README.md` for available settings and saved cost paths.
