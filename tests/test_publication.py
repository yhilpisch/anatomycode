"""Checks of the focused publication comparisons and counterfactuals."""
import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_allclose

from returnlab.extensions import first_passage
from returnlab.publication import ordered_returns, paired_contrasts
from returnlab.risk import historical_risk, performance
from returnlab.models import fit_garch


def test_order_changes_paths_and_preserves_all_marginal_measures():
    sample = np.array([0.04, -0.03, 0.01, -0.02] * 20)
    frame = ordered_returns(sample)
    reference = performance(sample)
    for name in frame:
        assert_allclose(np.sort(frame[name]), np.sort(sample))
        metrics = performance(frame[name])
        for key in ["sharpe", "sortino", "cagr"]:
            assert_allclose(metrics[key], reference[key], atol=1e-14)
        assert_allclose(historical_risk(-frame[name], 0.95),
                        historical_risk(-sample, 0.95))
    assert performance(frame["Negative block"])["max_drawdown"] \
        > performance(frame["Random order"])["max_drawdown"]


def test_simple_and_log_barriers_are_distinct_with_identical_origins():
    assert first_passage([1, 1.051], maximum=1)["gain"]["events"] == 1
    assert first_passage([1, 1.051], maximum=1,
                         coordinate="log")["gain"]["events"] == 0
    assert first_passage([1, 0.9505], maximum=1)["loss"]["events"] == 0
    assert first_passage([1, 0.9505], maximum=1,
                         coordinate="log")["loss"]["events"] == 1
    with pytest.raises(ValueError, match="coordinate"):
        first_passage([1, 2], coordinate="unknown")


def test_direct_comparisons_pair_targets_and_keep_score_direction():
    records = []
    for i, model in enumerate(["EWMA", "GARCH normal", "GARCH t", "GJR t"]):
        for date in pd.date_range("2024-01-01", periods=20):
            records.append({"Date": date, "model": model,
                            "qlike": -i, "log_score": 2*i})
    frame = pd.DataFrame(records)
    cfg = {"bootstrap_blocks": [5], "bootstrap_repetitions": 50, "seed": 42}
    for row in paired_contrasts(frame, cfg):
        expected = 1 if row["metric"] == "qlike" else 2
        assert row["mean"] == expected
        assert_allclose(row["interval"], [expected, expected])
    with pytest.raises(ValueError, match="aligned"):
        paired_contrasts(frame.iloc[1:], cfg)


def test_garch_rejects_invalid_initial_variance_multiplier():
    x = np.random.default_rng(42).normal(0, 0.01, 200)
    for factor in [0, -1, np.nan]:
        with pytest.raises(ValueError, match="multiplier"):
            fit_garch(x, initial_multiplier=factor)
