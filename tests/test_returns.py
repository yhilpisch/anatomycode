"""Financial identities, boundary cases, data integrity and risk atoms."""
import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_allclose

from returnlab.data import load_prices
from returnlab.returns import (
    absorbing_leverage, aggregate, base_return, cagr, compute_returns,
    drawdown, log_return, money_weighted, portfolio_return, recovery,
    simple_return, time_weighted, wealth,
)
from returnlab.risk import historical_risk


def test_stable_transform_and_total_loss():
    x = np.array([-0.99, -1e-14, 0, 1e-14, 1.0])
    assert_allclose(simple_return(log_return(x)), x, atol=1e-16)
    assert np.isneginf(log_return(-1))
    assert simple_return(-np.inf) == -1
    for bad in [-1.01, np.nan, np.inf]:
        with pytest.raises(ValueError):
            log_return(bad)


def test_recovery_convexity_and_domain():
    assert recovery(0.5) == 1
    assert_allclose((1 - np.array([0.1, 0.5, 0.9]))
                    * (1 + recovery([0.1, 0.5, 0.9])), 1)
    assert recovery(0.4) - recovery(0.3) > recovery(0.3) - recovery(0.2)
    with pytest.raises(ValueError):
        recovery(1)


def test_compounding_initial_peak_and_absorbing_ruin():
    assert_allclose(wealth([-0.5, 1]), [100, 50, 100])
    assert_allclose(drawdown([-0.5, 1]), [0, -0.5, 0])
    assert_allclose(wealth([-1, 1]), [100, 0, 0])
    assert_allclose(absorbing_leverage([-0.6, 1], 2), [1, 0, 0])
    assert_allclose(cagr([0.1, 0.1], 2), 0.1)


def test_portfolio_and_currency_cross_term():
    x = [[0.2, -0.2], [-0.2, 0.2]]
    assert_allclose(portfolio_return(x, [0.5, 0.5]), [0, 0])
    assert not np.isclose(np.log1p(x[0]).mean(), 0)
    assert_allclose(base_return(0.1, -0.05), 0.045)
    with pytest.raises(ValueError):
        portfolio_return(x, [0.4, 0.4])


def test_cash_flow_timing_and_distinct_investor_return():
    # 100 -> 110; deposit 100; then 210 -> 189; final liquidation.
    assert_allclose(time_weighted([110, 189], [100, 210, 189]), -0.01)
    rate = money_weighted([-100, -100, 189], [0, 1, 2])
    assert_allclose(-100 - 100 / (1 + rate) + 189 / (1 + rate) ** 2, 0,
                    atol=1e-10)
    assert rate < 0


def test_missing_levels_never_become_zero_returns():
    p = pd.DataFrame({"x": [100, np.nan, 120, 126]})
    x = compute_returns(p)["x"]
    assert x.iloc[:3].isna().all()
    assert_allclose(x.iloc[3], 0.05)


@pytest.mark.parametrize("rule", ["W-FRI", "ME"])
def test_calendar_products_and_reconstruction(rule):
    dates = pd.bdate_range("2024-01-01", "2024-06-28")
    p = pd.DataFrame({"x": np.exp(np.arange(len(dates)) / 100)},
                     index=dates)
    daily = compute_returns(p)
    actual = aggregate(p, rule)
    expected = (1 + daily).resample(rule).prod() - 1
    assert_allclose(actual, expected.iloc[1:])
    assert_allclose(wealth(daily.x.dropna(), 1), p.x / p.x.iloc[0])


def test_empirical_es_accounts_for_fractional_quantile_atom():
    var, es = historical_risk([0, 1, 2, 3], 0.625)
    assert var == 2
    assert_allclose(es, (0.125 * 2 + 0.25 * 3) / 0.375)
    assert historical_risk([1, 1, 1], 0.99) == (1, 1)


def test_input_rejects_duplicates_nonpositive_and_empty(tmp_path):
    dates = pd.date_range("2024-01-01", periods=110)
    cfg = {"data_path": str(tmp_path / "input.csv"),
           "date_column": "Date", "assets": ["x"],
           "start": "2024-01-01", "end": "2025-01-01"}
    raw = pd.DataFrame({"Date": dates, "x": np.ones(110)})
    raw.loc[1, "Date"] = raw.loc[0, "Date"]
    raw.to_csv(cfg["data_path"], index=False)
    with pytest.raises(ValueError, match="duplicate"):
        load_prices(cfg)
    raw["Date"] = dates
    raw.loc[1, "x"] = 0
    raw.to_csv(cfg["data_path"], index=False)
    with pytest.raises(ValueError, match="positive"):
        load_prices(cfg)
