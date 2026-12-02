"""Descriptive diagnostics; inferential assumptions remain explicit."""
from inspect import signature

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.tsa.stattools import acf


def describe_returns(simple: pd.Series, annualisation: int=252) -> dict:
    values = simple.dropna().to_numpy()
    if len(values) < 5:
        raise ValueError("Insufficient returns")
    log = np.log1p(values)
    return {
        "n": len(values), "mean_pct": 100 * values.mean(),
        "std_pct": 100 * values.std(ddof=1),
        "annual_vol_pct": 100 * values.std(ddof=1)
        * np.sqrt(annualisation),
        "skew": stats.skew(log, bias=False),
        "excess_kurtosis": stats.kurtosis(log, fisher=True, bias=False),
        "median_pct": 100 * np.median(values),
        "q01_pct": 100 * np.quantile(values, 0.01),
        "q99_pct": 100 * np.quantile(values, 0.99),
        "worst_pct": 100 * values.min(), "best_pct": 100 * values.max(),
    }


def dependence(log: pd.Series, lags: int=20) -> dict:
    x = log.dropna().to_numpy()
    lb = acorr_ljungbox(x, lags=[lags], return_df=True)
    options = {"result_object": True} if \
        "result_object" in signature(het_arch).parameters else {}
    arch = het_arch(x - x.mean(), nlags=lags, **options)
    jb = stats.jarque_bera(x)
    return {
        "ljung_box_stat": float(lb["lb_stat"].iloc[0]),
        "ljung_box_df": lags, "arch_lm_stat": float(arch[0]),
        "arch_lm_df": lags, "jb_stat": float(jb.statistic), "jb_df": 2,
        "acf": acf(x, nlags=lags, fft=True).tolist(),
        "abs_acf": acf(np.abs(x), nlags=lags, fft=True).tolist(),
        "sq_acf": acf(x * x, nlags=lags, fft=True).tolist(),
        "ljung_box_p": float(lb["lb_pvalue"].iloc[0]),
        "arch_lm_p": float(arch[1]),
        "jb_p": float(jb.pvalue),
    }


def block_bootstrap(x, block: int, repetitions: int=1000, seed: int=42):
    """Circular moving-block bootstrap for mean, SD, and 1% quantile."""
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(seed)
    count = int(np.ceil(len(x) / block))
    starts = rng.integers(0, len(x), size=(repetitions, count))
    indices = (starts[..., None] + np.arange(block)) % len(x)
    sample = x[indices.reshape(repetitions, -1)[:, :len(x)]]
    return np.column_stack([
        sample.mean(axis=1), sample.std(axis=1, ddof=1),
        np.quantile(sample, 0.01, axis=1),
    ])


def hill(magnitudes, k: int) -> float:
    x = np.sort(np.asarray(magnitudes))[::-1]
    if not 1 < k < len(x) or x[k] <= 0:
        raise ValueError("Invalid positive tail threshold")
    return 1 / np.mean(np.log(x[:k] / x[k]))


def wilson(count: int, n: int, level: float=0.95):
    """Binomial reference interval; dependence invalidates IID coverage."""
    if n <= 0:
        return [None, None]
    z = stats.norm.ppf((1 + level) / 2)
    p = count / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    width = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    width /= 1 + z * z / n
    return [float(centre - width), float(centre + width)]
