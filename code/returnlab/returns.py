"""Return identities with explicit domains and cash-flow conventions."""
import numpy as np
import pandas as pd
from scipy.optimize import brentq


def log_return(simple):
    values = np.asarray(simple, dtype=float)
    if not np.isfinite(values).all() or (values < -1).any():
        raise ValueError("Finite simple returns cannot fall below total loss")
    with np.errstate(divide="ignore"):
        return np.log1p(values)


def simple_return(log):
    values = np.asarray(log, dtype=float)
    if np.isnan(values).any() or np.isposinf(values).any():
        raise ValueError("Invalid log returns")
    return np.expm1(values)


def compute_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """No implicit filling: a missing level invalidates adjacent returns."""
    return prices / prices.shift(1) - 1


def recovery(loss):
    loss = np.asarray(loss, dtype=float)
    if not np.isfinite(loss).all() or ((loss < 0) | (loss >= 1)).any():
        raise ValueError("Recovery requires loss in [0, 1)")
    return loss / (1 - loss)


def wealth(simple, initial: float=100.0) -> np.ndarray:
    values = np.asarray(simple, dtype=float)
    if initial <= 0 or not np.isfinite(initial):
        raise ValueError("Initial wealth must be positive and finite")
    if not np.isfinite(values).all() or (values < -1).any():
        raise ValueError("Invalid simple return path")
    return initial * np.r_[1.0, np.cumprod(1 + values)]


def drawdown(simple) -> np.ndarray:
    path = wealth(simple)
    return path / np.maximum.accumulate(path) - 1


def cagr(simple, years: float) -> float:
    if years <= 0:
        raise ValueError("Elapsed years must be positive")
    return (wealth(simple, 1)[-1]) ** (1 / years) - 1


def portfolio_return(simple, weights) -> np.ndarray:
    returns = np.asarray(simple, dtype=float)
    weights = np.asarray(weights, dtype=float)
    if not np.isfinite(returns).all() or not np.isfinite(weights).all():
        raise ValueError("Portfolio inputs must be finite")
    if returns.ndim != 2 or returns.shape[-1] != weights.shape[-1]:
        raise ValueError("Assets and weights do not match")
    if weights.ndim > 2 or not np.allclose(weights.sum(axis=-1), 1):
        raise ValueError("Beginning weights must sum to one including cash")
    return (returns * weights).sum(axis=1)


def base_return(local, fx):
    return (1 + np.asarray(local)) * (1 + np.asarray(fx)) - 1


def time_weighted(before, after) -> float:
    """before[t] is period-end wealth before an external flow;
    after[t] is wealth just after the flow at that boundary.
    """
    before, after = np.asarray(before), np.asarray(after)
    if len(after) != len(before) + 1 or (after[:-1] <= 0).any():
        raise ValueError("Need positive starting wealth for each subperiod")
    return np.prod(before / after[:-1]) - 1


def money_weighted(cashflows, times, bracket=(-0.99, 10.0)) -> float:
    """Investor cash flows: contributions negative, liquidation positive.

    Returns a bracketed root only; does not assert uniqueness for all flows.
    """
    flows, times = np.asarray(cashflows), np.asarray(times)
    if flows.shape != times.shape or not np.isfinite(flows).all():
        raise ValueError("Cash flows and times must match")
    return brentq(lambda x: np.sum(flows / (1 + x) ** times), *bracket)


def aggregate(prices: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Non-overlapping returns from literal observed period-end rows.

    Unlike .last(), .nth(-1) does not silently skip a missing end-row value.
    The first incomplete return period is omitted for each asset.
    """
    ends = prices.resample(rule).agg(lambda x: x.iloc[-1])
    return compute_returns(ends).iloc[1:]


def absorbing_leverage(simple, leverage: float, funding: float=0.0):
    factors = 1 + leverage * np.asarray(simple) + (1 - leverage) * funding
    path = [1.0]
    for gross in factors:
        path.append(max(0.0, path[-1] * gross))
    return np.asarray(path)
