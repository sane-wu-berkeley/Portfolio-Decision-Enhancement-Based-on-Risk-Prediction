"""Audit the weekly-target comparison using saved forecasts only. Run from the project root."""
from pathlib import Path
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
data = root / "data/processed"
keys = ["decision_date", "execution_date", "exit_date", "industry"]
def get(path):
    frame = pd.read_csv(path).set_index(keys).sort_index()
    assert frame.index.is_unique
    return frame

base = get(data / "rolling_mean_test_predictions.csv")
risk = get(root / "experiments/clean_re_run/test_forecasts.csv").loc[base.index]
assert len(base) == 27600 and risk.index.equals(base.index)
np.testing.assert_allclose(base.actual_return_5d, risk.actual_return_5d, atol=1e-12, rtol=0)
daily = pd.read_csv(data / "industry_returns_daily.csv", index_col="date").drop(columns="RF")
lag = (1 + daily).rolling(5).apply(np.prod, raw=True) - 1
lag = lag.stack().reindex(base.index.droplevel(["execution_date", "exit_date"])).to_numpy()
assert np.isfinite(lag).all()
records = []
def score(task, label, y, pred, reference):
    err = (y - pred).to_numpy()
    ref = (y - reference).to_numpy()
    assert np.isfinite(err).all()
    # Keep industries together. Circular overlapping 60-date blocks, 46 per replicate.
    delta = (np.abs(err) - np.abs(ref)).reshape(-1, 10).mean(axis=1)
    assert len(delta) == 2760
    means = np.convolve(np.r_[delta,delta[:59]], np.ones(60)/60, mode="valid")
    rng = np.random.default_rng(20261215)
    interval = np.percentile(means[rng.integers(0,len(means),(5000,46))].mean(axis=1), [2.5,97.5])
    records.append([task,label,100*np.mean(abs(err)),100*np.sqrt(np.mean(err**2)),
                    100*(1-np.mean(abs(err))/np.mean(abs(ref))),100*delta.mean(),*(100*interval)])

for model in ("rolling_mean","ridge","random_forest","mlp"):
    f = get(data / (model + "_test_predictions.csv"))
    assert f.index.equals(base.index)
    np.testing.assert_allclose(f.actual_return_5d,base.actual_return_5d,atol=1e-12,rtol=0)
    score("return",model,base.actual_return_5d,f.predicted_return_5d,base.predicted_return_5d)
score("return","previous_5d_return",base.actual_return_5d,lag,base.predicted_return_5d)
for model in ("trailing_5d","ridge","gradient_boosting","mlp","lasso","pca3"):
    score("RMS",model,risk.actual_volatility,risk[model],risk.trailing_5d)
score("RMS","absolute_previous_5d_return_div_sqrt5",risk.actual_volatility,
      abs(lag)/np.sqrt(5),risk.trailing_5d)
result = pd.DataFrame(records,columns=["target","method","MAE_pp","RMSE_pp","MAE_gain_pct",
                                        "delta_MAE_pp","lower95_pp","upper95_pp"])
print(result.round(6).to_string(index=False))
result.to_csv(root / "reports/weekly_target_comparison.csv",index=False)

# Appendix A. Strip the proportional charge from each recorded holding period
# while keeping the same trades. This is not a zero-cost reoptimization.
trades = pd.read_csv(root / "experiments/clean_re_run/combined_2015_2026_decisions.csv")
for policy in ("nominal_trailing", "nominal_ridge"):
    group = trades[trades.policy == policy]
    assert len(group) == 590
    net = np.prod(1 + group.net_five_day_return)
    gross = net / np.prod(1 - .001 * group.turnover_l1)
    print(f"{policy}: net {net:.6f}, gross {gross:.6f}, fixed-trade cost drag {gross-net:.6f}")
