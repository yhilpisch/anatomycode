"""Likelihood validity, variance recursion and forecast causality."""
import numpy as np
import pandas as pd
from numpy.testing import assert_allclose

from returnlab.models import evaluate, fit_garch, garch_variance


def test_variance_matches_hand_recursion_and_excludes_target():
    eps = np.array([1.0, -2.0, 3.0])
    h = garch_variance(eps, 0.1, 0.2, 0.5, 2.0)
    assert_allclose(h, [2, 1.3, 1.55])
    eps[-1] = 300
    assert_allclose(garch_variance(eps, 0.1, 0.2, 0.5, 2), h)


def test_garch_fit_conditions():
    rng = np.random.default_rng(42)
    x = 0.01 * rng.standard_t(7, 800) * np.sqrt(5 / 7)
    for student in [False, True]:
        fit = fit_garch(x, student)
        assert fit["success"]
        assert fit["omega_percent2"] > 0
        assert 0 <= fit["alpha"] + fit["beta"] < 1
        if student:
            assert fit["nu"] > 2


def test_holdout_targets_cannot_change_prior_or_same_day_forecasts():
    rng = np.random.default_rng(5)
    dates = pd.bdate_range("2019-01-01", periods=340)
    x = pd.Series(rng.normal(0, 0.01, len(dates)), index=dates)
    start = str(dates[280].date())
    original, audit = evaluate(x, start)
    altered = x.copy()
    altered.iloc[300:] += 0.1
    changed, _ = evaluate(altered, start)
    select = original.Date <= dates[300]
    assert_allclose(original.loc[select, "variance"],
                    changed.loc[select, "variance"])
    assert all(a["estimation_end"] < a["forecast_start"] for a in audit)


def test_simulated_garch_has_finite_variance_near_analytical_scale():
    rng = np.random.default_rng(101)
    omega, alpha, beta = 1e-6, 0.05, 0.9
    unconditional = omega / (1 - alpha - beta)
    z = rng.standard_normal(101000)
    h = unconditional
    values = []
    for shock in z:
        value = np.sqrt(h) * shock
        values.append(value)
        h = omega + alpha * value ** 2 + beta * h
    # Broad predeclared tolerance allows simulation dependence.
    assert abs(np.var(values[1000:]) / unconditional - 1) < 0.08
