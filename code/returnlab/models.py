"""Gaussian/Student-t GARCH via constrained likelihood, in percent units.

Mean is fixed to the estimation-window mean. Annual expanding refits use
only prior observations; every daily variance is formed before its target.
"""
import warnings

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import minimize
from scipy.signal import lfilter


BOUND_CLIPPING_MESSAGE = (
    "Values in x were outside bounds during a minimize step, clipping to bounds"
)


def garch_variance(eps, omega: float, alpha: float, beta: float,
                   initial: float, gamma: float=0.0) -> np.ndarray:
    """h[t] uses eps[t-1]; eps[t] cannot affect its own variance."""
    eps = np.asarray(eps)
    shock = (alpha + gamma * (eps[:-1] < 0)) * eps[:-1] ** 2
    forcing = np.r_[0.0, omega + shock]
    result, _ = lfilter([1], [1, -beta], forcing, zi=[initial])
    return result


def fit_garch(log, student: bool=False, asymmetric: bool=False,
              initial_multiplier: float=1.0) -> dict:
    x = 100 * np.asarray(log)
    if len(x) < 100 or not np.isfinite(x).all() or x.std() == 0:
        raise ValueError("Need 100 finite, nonconstant estimation returns")
    mean = x.mean()
    eps = x - mean
    if not np.isfinite(initial_multiplier) or initial_multiplier <= 0:
        raise ValueError("Initial variance multiplier must be positive")
    initial = eps.var() * initial_multiplier

    def objective(par):
        omega, alpha, beta = par[:3]
        gamma = par[3] if asymmetric else 0.0
        h = garch_variance(eps, omega, alpha, beta, initial, gamma)
        if (h <= 0).any() or not np.isfinite(h).all():
            return 1e100
        if student:
            nu = par[-1]
            scale = np.sqrt(h * (nu - 2) / nu)
            score = stats.t.logpdf(eps / scale, nu) - np.log(scale)
        else:
            score = -0.5 * (np.log(2 * np.pi * h) + eps ** 2 / h)
        return -score.sum()

    bounds = [(1e-9, 100), (0, 0.999), (0, 0.999)]
    if asymmetric:
        bounds += [(0, 1.998)]
    if student:
        bounds += [(2.05, 100)]
    constraint = {"type": "ineq", "fun": lambda p: 0.999 - p[1] - p[2]
                  - (p[3] / 2 if asymmetric else 0)}
    fits, attempts = [], []
    for alpha, beta in [(0.05, 0.9), (0.1, 0.8), (0.15, 0.84)]:
        gamma = 0.02 if asymmetric else 0.0
        start = [initial * (1 - alpha - beta - gamma / 2), alpha, beta]
        if asymmetric:
            start += [gamma]
        if student:
            start += [8.0]
        with warnings.catch_warnings(record=True) as caught:
            warnings.filterwarnings(
                "always", message=BOUND_CLIPPING_MESSAGE + "$",
                category=RuntimeWarning,
                module=r"scipy\.optimize\._slsqp_py$",
            )
            fit = minimize(objective, start, method="SLSQP", bounds=bounds,
                           constraints=constraint,
                           options={"maxiter": 800, "ftol": 1e-8})
        clipping_count = 0
        for warning in caught:
            if (warning.category is RuntimeWarning
                    and str(warning.message) == BOUND_CLIPPING_MESSAGE):
                clipping_count += 1
            else:
                warnings.warn_explicit(warning.message, warning.category,
                                       warning.filename, warning.lineno)
        admissible = constraint["fun"](fit.x) >= -1e-8
        success = bool(fit.success and np.isfinite(fit.fun) and admissible)
        attempts.append({"success": success, "status": int(fit.status),
                         "message": str(fit.message),
                         "bound_clipping_warnings": clipping_count,
                         "parameters": fit.x.tolist(),
                         "objective": float(fit.fun)})
        if success:
            fits.append(fit)
    if not fits:
        raise RuntimeError("GARCH likelihood did not converge")
    fit = min(fits, key=lambda f: f.fun)
    return {
        "mean_percent": float(mean), "omega_percent2": float(fit.x[0]),
        "alpha": float(fit.x[1]), "beta": float(fit.x[2]),
        "gamma": float(fit.x[3]) if asymmetric else 0.0,
        "nu": float(fit.x[-1]) if student else None,
        "initial_percent2": float(initial), "n": len(x),
        "objective": float(fit.fun), "success": True,
        "successful_starts": len(fits), "attempted_starts": 3,
        "attempts": attempts,
    }


def forecast_with_fit(history, fit: dict) -> float:
    eps = 100 * np.asarray(history) - fit["mean_percent"]
    h = garch_variance(eps, fit["omega_percent2"], fit["alpha"],
                       fit["beta"], fit["initial_percent2"],
                       fit.get("gamma", 0))
    shock_weight = fit["alpha"] + fit.get("gamma", 0) * (eps[-1] < 0)
    return (fit["omega_percent2"] + shock_weight * eps[-1] ** 2
            + fit["beta"] * h[-1]) / 10000


def evaluate(log: pd.Series, holdout: str, decay: float=0.94):
    """Frozen historical baseline; fixed-lambda EWMA; annual GARCH refits."""
    if not 0 < decay < 1:
        raise ValueError("EWMA decay must lie in (0, 1)")
    x = log.dropna()
    train = x.loc[x.index < pd.Timestamp(holdout)]
    test = x.loc[x.index >= pd.Timestamp(holdout)]
    if len(train) < 252 or len(test) < 20:
        raise ValueError("Need at least 252 training and 20 holdout returns")
    mean = train.mean()
    baseline = np.mean((train - mean) ** 2)
    ewma = baseline
    for value in train:
        ewma = decay * ewma + (1 - decay) * (value - mean) ** 2
    records, audits = [], []
    fits, states, previous_year = {}, {}, None
    for date, value in test.items():
        history = x.loc[x.index < date]
        if date.year != previous_year:
            for name, student, asymmetric in [
                    ("GARCH normal", False, False),
                    ("GARCH t", True, False), ("GJR t", True, True)]:
                fitted = fit_garch(history, student, asymmetric)
                fits[name] = fitted
                states[name] = forecast_with_fit(history, fitted)
                audits.append({"forecast_start": date.date().isoformat(),
                               "estimation_end":
                               history.index[-1].date().isoformat(),
                               "model": name, **fitted})
            iid_fit = fit_iid_t(history)
            audits.append({"forecast_start": date.date().isoformat(),
                           "estimation_end":
                           history.index[-1].date().isoformat(),
                           "model": "IID t", **iid_fit})
            previous_year = date.year
        options = {"Historical": (baseline, mean, None),
                   "EWMA": (ewma, mean, None),
                   "IID t": (iid_fit["variance"], iid_fit["mean"],
                             iid_fit["nu"])}
        options.update({name: (states[name], f["mean_percent"] / 100,
                              f["nu"]) for name, f in fits.items()})
        for name, (variance, centre, nu) in options.items():
            eps = value - centre
            if nu is None:
                score = stats.norm.logpdf(value, centre, np.sqrt(variance))
                pit = stats.norm.cdf(value, centre, np.sqrt(variance))
            else:
                scale = np.sqrt(variance * (nu - 2) / nu)
                score = stats.t.logpdf((value - centre) / scale, nu)
                score -= np.log(scale)
                pit = stats.t.cdf((value - centre) / scale, nu)
            # Constants common across models omitted from QLIKE.
            qlike = np.log(variance) + (value - mean) ** 2 / variance
            records.append({"Date": date, "model": name,
                            "variance": variance, "mean": centre,
                            "nu": nu, "log_return": value,
                            "qlike": qlike, "log_score": score, "pit": pit,
                            "standardised": eps / np.sqrt(variance)})
        # Only now can the realised target enter tomorrow's state.
        ewma = decay * ewma + (1 - decay) * (value - mean) ** 2
        for name, fitted in fits.items():
            eps = value - fitted["mean_percent"] / 100
            states[name] = fitted["omega_percent2"] / 10000
            states[name] += (fitted["alpha"] + fitted.get("gamma", 0)
                             * (eps < 0)) * eps ** 2 + fitted["beta"] \
                * options[name][0]
    return pd.DataFrame(records), audits


def fit_iid_t(history):
    """Constrained constant-variance t likelihood with a fixed sample mean."""
    x = 100 * np.asarray(history)
    mean = x.mean()

    def objective(par):
        variance, nu = par
        scale = np.sqrt(variance * (nu - 2) / nu)
        return -np.sum(stats.t.logpdf((x - mean) / scale, nu)
                       - np.log(scale))

    fit = minimize(objective, [x.var(), 8], method="L-BFGS-B",
                   bounds=[(1e-8, 1000), (2.05, 100)])
    if not fit.success or not np.isfinite(fit.fun):
        raise RuntimeError("IID t likelihood did not converge")
    return {"mean": float(mean / 100), "variance": float(fit.x[0] / 10000),
            "nu": float(fit.x[1]), "n": len(x), "success": True,
            "objective": float(fit.fun), "message": str(fit.message)}
