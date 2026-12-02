"""Independent financial checks for the review additions."""
import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_allclose

from returnlab.extensions import (
    adjusted_sessions, coverage_tests, crra_ce, excess_growth,
    first_passage, profit_probability, rebalance,
)
from returnlab.models import garch_variance, fit_garch, evaluate


def test_constant_reset_leverage_does_not_break_permutation_invariance():
    returns = np.array([0.1, -0.1, 0.05])
    factors = 1 + 2 * returns
    assert (factors > 0).all()
    assert_allclose(np.prod(factors), np.prod(factors[::-1]))


def test_profit_boundary_and_log_drift_sign():
    assert profit_probability(0.08, 0.2, 0) == 0
    assert_allclose(profit_probability(0.02, 0.2, [1, 10]), 0.5)
    assert profit_probability(0.04, 0.4, 30) < \
        profit_probability(0.04, 0.4, 1)
    assert profit_probability(0.08, 0.2, 30) > \
        profit_probability(0.08, 0.2, 1)


def test_first_passage_has_separate_barriers_and_right_censoring():
    answer = first_passage([100, 106, 94, 100], maximum=3)
    assert answer["gain"]["events"] == 2
    assert answer["loss"]["events"] == 2
    assert answer["gain"]["censored"] == 1
    assert answer["gain"]["time"][0] == 1
    assert answer["loss"]["time"][0] == 2
    assert_allclose(answer["gain"]["cdf"][-1], 2 / 3)
    with pytest.raises(ValueError):
        first_passage([100, 0, 106])


def test_no_passage_does_not_become_zero_wait():
    answer = first_passage([100, 100, 100, 100], maximum=2)
    assert answer["gain"]["events"] == 0
    assert answer["gain"]["time"] == [2, 2, 1]
    assert answer["gain"]["cdf"] == [0, 0]


def test_coverage_zero_and_all_hits_are_explicitly_not_identified():
    for sequence in [[0] * 20, [1] * 20]:
        answer = coverage_tests(sequence, 0.05)
        assert np.isfinite(answer["uc_lr"])
        assert answer["ind_lr"] is None
        assert "not identified" in answer["ind_status"]


def test_coverage_transition_counts_and_binomial_loglikelihood():
    answer = coverage_tests([0, 0, 1, 1, 0, 0], 0.05)
    assert answer["transitions"] == [[2, 1], [1, 1]]
    mle = (2 / 6) ** 2 * (4 / 6) ** 4
    null = 0.05 ** 2 * 0.95 ** 4
    assert_allclose(answer["uc_lr"], 2 * np.log(mle / null))
    assert answer["adjacent_hits"] == 1


def test_certainty_equivalents_and_excess_growth():
    assert crra_ce([40, 160], 0) == 100
    assert_allclose(crra_ce([40, 160], 1), 80)
    assert crra_ce([40, 160], 5) < crra_ce([40, 160], 2)
    assert_allclose(crra_ce([100, 100], 5), 100)
    for rho in [-1, 0, 1]:
        cov = 0.2 ** 2 * np.array([[1, rho], [rho, 1]])
        assert_allclose(excess_growth([0.5, 0.5], cov),
                        0.2 ** 2 * (1-rho) / 4, atol=1e-17)


def test_rebalanced_weights_and_exact_cost_conservation():
    dates = pd.bdate_range("2024-01-01", periods=2)
    returns = pd.DataFrame([[0.2, -0.2], [-0.2, 0.2]], index=dates)
    hold, _ = rebalance(returns, "hold")
    daily, _ = rebalance(returns, "daily")
    costly, turnover = rebalance(returns, "daily", 0.01)
    assert_allclose(hold[-1], 0.96)
    assert_allclose(daily[-1], 1)
    assert_allclose(costly[1], 1 - 0.01 * turnover[0])
    assert costly[-1] < daily[-1]


def test_session_identity_and_action_exclusion(tmp_path):
    folder = tmp_path / "native"
    folder.mkdir()
    bars = pd.DataFrame({"open": [100, 100, 55], "close": [100, 110, 55],
                         "adjusted_close": [50, 55, 55]},
                        index=pd.date_range("2024-01-01", periods=3))
    bars.to_csv(folder / "TEST.csv")
    cfg = {"data_path": str(tmp_path / "prices.csv"), "benchmark": "TEST",
           "start": "2024-01-01", "end": "2024-01-03"}
    sessions = adjusted_sessions(cfg)
    assert_allclose(sessions.close_to_close,
                    sessions.overnight + sessions.intraday, atol=1e-15)
    assert sessions.clean.tolist() == [True, False]


def test_gjr_variance_and_finite_variance_constraints():
    eps = np.array([1, -2, 3])
    h = garch_variance(eps, 0.1, 0.2, 0.5, 2, gamma=0.1)
    assert_allclose(h, [2, 1.3, 1.95])
    rng = np.random.default_rng(71)
    fit = fit_garch(rng.normal(0, 0.01, 500), student=True, asymmetric=True)
    assert fit["alpha"] + fit["beta"] + fit["gamma"] / 2 < 1
    assert fit["nu"] > 2
    assert len(fit["attempts"]) == 3


def test_all_model_refits_exclude_the_target_at_year_boundary():
    rng = np.random.default_rng(31)
    dates = pd.bdate_range("2018-01-01", periods=550)
    values = pd.Series(rng.normal(0, 0.01, len(dates)), index=dates)
    original, audit = evaluate(values, "2019-02-01")
    boundary = original.loc[original.Date.dt.year == 2020, "Date"].min()
    altered = values.copy()
    altered.loc[boundary:] += 0.03
    changed, _ = evaluate(altered, "2019-02-01")
    mask = original.Date <= boundary
    assert_allclose(original.loc[mask, "variance"],
                    changed.loc[mask, "variance"])
    assert_allclose(original.loc[mask, "mean"], changed.loc[mask, "mean"])
    assert all(row["estimation_end"] < row["forecast_start"] for row in audit)
    assert set(original.model) == {"Historical", "EWMA", "IID t",
                                  "GARCH normal", "GARCH t", "GJR t"}
