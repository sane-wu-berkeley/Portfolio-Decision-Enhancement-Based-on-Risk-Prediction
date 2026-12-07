"""Causal feature and target transformations for the isolated SNR study."""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import Lasso, Ridge
from sklearn.preprocessing import StandardScaler


METHODS = ("smooth_ridge", "sparse_ridge", "scaled_ridge")
ALL_RISK_INPUTS = ("trailing_5d", "ridge", "smooth_ridge", "pca_ridge",
                   "sparse_ridge", "combination", "scaled_ridge")


def smoothed_labels(panel: dict) -> np.ndarray:
    """Trailing mean of five original labels; latest label exits at t+6."""
    y = panel["target"]
    result = np.full_like(y, np.nan)
    result[4:] = sum(y[k:len(y)-4+k] for k in range(5)) / 5
    return result


def scaled_features(panel: dict, vix_map: dict, mod) -> np.ndarray:
    """Volatility-normalized momentum and 5/20-day log-VIX changes at t."""
    f = panel["features"].copy()
    dates = panel["daily_dates"]
    vix = np.array([vix_map[str(day)] for day in dates])
    origin = panel["origin"]
    # Original features 6/7 are past 5/20-day mean daily returns.
    # Divide by past RMS at the same horizon (features 0/1 are log RMS).
    f[:, :, 6] /= np.maximum(np.exp(f[:, :, 0]), 1e-6)
    f[:, :, 7] /= np.maximum(np.exp(f[:, :, 1]), 1e-6)
    # Replace log VIX level by a trailing 20-trading-day log change.
    f[:, :, 9] = np.log(vix[origin]/vix[origin-20])[:, None]
    # Feature 10 already is the causal 5-trading-day log VIX change.
    if not np.isfinite(f).all():
        raise ValueError("Nonfinite scaled features")
    return f


def design(panel: dict, mod, vix_map: dict) -> tuple[np.ndarray, np.ndarray]:
    x, _, onehot = mod.matrices(panel)
    f = scaled_features(panel, vix_map, mod)
    changed = np.concatenate((f, onehot), axis=2)
    return x, changed


def fit_predict(panel: dict, train: np.ndarray, select: np.ndarray,
                x: np.ndarray, changed: np.ndarray, smooth: np.ndarray,
                ridge_alpha: float, lasso_alpha: float, mod) -> tuple[dict, dict]:
    n = mod.N_ASSETS
    y = panel["target"]
    x_train, x_select = x[train].reshape(-1, x.shape[-1]), x[select].reshape(-1, x.shape[-1])
    log_y = np.log(np.maximum(y[train].reshape(-1), 1e-6))
    standard = StandardScaler().fit(x_train)
    z_train, z_select = standard.transform(x_train), standard.transform(x_select)
    output = {}

    # Smoothing affects training labels only. Validation/test loss is always
    # scored against the original, unsmoothed five-day RMS target.
    smooth_train = train & np.isfinite(smooth[:, 0])
    sm_x = x[smooth_train].reshape(-1, x.shape[-1])
    sm_y = np.log(np.maximum(smooth[smooth_train].reshape(-1), 1e-6))
    sm_scaler = StandardScaler().fit(sm_x)
    sm_model = Ridge(alpha=ridge_alpha).fit(sm_scaler.transform(sm_x), sm_y)
    output["smooth_ridge"] = np.exp(sm_model.predict(sm_scaler.transform(x_select))).reshape(-1, n)

    # The L1 penalty was selected by expanding time-series CV on 2000–2009.
    # Each monthly LASSO fit sees only that month's completed training labels.
    screen = Lasso(alpha=lasso_alpha, max_iter=5000, random_state=42).fit(z_train, log_y)
    support = np.flatnonzero(np.abs(screen.coef_) > 1e-8)
    if len(support):
        sparse = Ridge(alpha=ridge_alpha).fit(z_train[:, support], log_y)
        value = np.exp(sparse.predict(z_select[:, support]))
    else:
        value = np.full(len(z_select), np.exp(log_y.mean()))
    output["sparse_ridge"] = value.reshape(-1, n)

    scaled_train = changed[train].reshape(-1, changed.shape[-1])
    scaled_select = changed[select].reshape(-1, changed.shape[-1])
    scaled_standard = StandardScaler().fit(scaled_train)
    scaled_model = Ridge(alpha=ridge_alpha).fit(scaled_standard.transform(scaled_train), log_y)
    output["scaled_ridge"] = np.exp(scaled_model.predict(scaled_standard.transform(scaled_select))).reshape(-1, n)
    if any(not np.isfinite(value).all() or np.any(value <= 0) for value in output.values()):
        raise ValueError("Invalid risk forecast")
    return output, {"selected_feature_indices": support.tolist(),
                    "selected_feature_count": int(len(support)),
                    "smooth_latest_training_exit": str(max(panel["exit_dates"][smooth_train])),
                    "latest_training_exit": str(max(panel["exit_dates"][train]))}
