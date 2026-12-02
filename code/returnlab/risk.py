"""Empirical risk including atom-aware Expected Shortfall."""
import numpy as np
from scipy import stats


def historical_risk(losses, confidence: float=0.99):
    """Inverse empirical CDF and integral-quantile ES, including atoms."""
    values = np.sort(np.asarray(losses, dtype=float))
    if not 0 < confidence < 1 or not np.isfinite(values).all():
        raise ValueError("Invalid confidence or losses")
    if len(values) == 0:
        raise ValueError("No observations")
    n = len(values)
    var = values[int(np.ceil(n * confidence)) - 1]
    lower = np.maximum(np.arange(n) / n, confidence)
    upper = (np.arange(n) + 1) / n
    mass = np.maximum(upper - lower, 0)
    return float(var), float(np.sum(mass * values) / (1 - confidence))


def normal_risk(mean: float, std: float, confidence: float):
    z = stats.norm.ppf(confidence)
    return mean + std * z, mean + std * stats.norm.pdf(z) / (1 - confidence)


def performance(simple, annualisation: int=252, rf: float=0.0) -> dict:
    from .returns import drawdown
    x = np.asarray(simple)
    excess = x - rf
    downside = np.sqrt(np.mean(np.minimum(excess, 0) ** 2))
    years = len(x) / annualisation
    growth = np.expm1(np.log1p(x).sum() / years)
    maximum = -drawdown(x).min()
    return {
        "sharpe": np.sqrt(annualisation) * excess.mean()
        / excess.std(ddof=1),
        "sortino": np.sqrt(annualisation) * excess.mean() / downside,
        "cagr": growth, "max_drawdown": maximum,
        "calmar": growth / maximum,
    }


def conditional_simple_risk(mean, variance, nu, confidence: float):
    """t log-return quantiles mapped to simple losses; ES by quadrature.

    Eighty-point Gauss-Legendre integration over the lower log-return tail
    keeps the loss bounded above by one and accounts for t scale correctly.
    """
    mean, variance, nu = np.broadcast_arrays(mean, variance, nu)
    scale = np.sqrt(variance * (nu - 2) / nu)
    if (nu <= 2).any() or (variance <= 0).any():
        raise ValueError("Need positive variance and t degrees above two")
    if not 0 < confidence < 1:
        raise ValueError("Invalid confidence")
    var = -np.expm1(mean + scale * stats.t.ppf(1 - confidence, nu))
    nodes, weights = np.polynomial.legendre.leggauss(80)
    probabilities = (nodes + 1) * (1 - confidence) / 2
    log_quantiles = mean[..., None] + scale[..., None] * stats.t.ppf(
        probabilities, nu[..., None])
    es = np.sum(-np.expm1(log_quantiles) * weights, axis=-1) / 2
    return var, es
