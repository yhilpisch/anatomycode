"""Dependency warnings remain explicit without hiding numerical failures."""
import warnings
from inspect import signature

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import OptimizeResult
from scipy.optimize import _slsqp_py
from statsmodels.stats.diagnostic import het_arch

from returnlab import models
from returnlab.diagnostics import dependence


def test_arch_result_format_preserves_statistics_without_future_warning():
    x = pd.Series(np.random.default_rng(42).normal(size=500))
    options = {"result_object": False} if \
        "result_object" in signature(het_arch).parameters else {}
    reference = het_arch(x - x.mean(), nlags=20, **options)
    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        result = dependence(x)
    assert result["arch_lm_stat"] == reference[0]
    assert result["arch_lm_p"] == reference[1]


@pytest.mark.parametrize("success", [True, False])
def test_clipping_is_audited_without_hiding_other_warnings_or_failure(
        monkeypatch, success):
    def minimise(objective, start, **kwargs):
        warnings.warn_explicit(models.BOUND_CLIPPING_MESSAGE, RuntimeWarning,
                               _slsqp_py.__file__, 435)
        warnings.warn("Unrelated numerical warning", RuntimeWarning)
        return OptimizeResult(x=np.asarray(start), fun=objective(start),
                              success=success, status=0 if success else 9,
                              message="Converged" if success else "Failed")

    monkeypatch.setattr(models, "minimize", minimise)
    x = np.random.default_rng(42).normal(0, 0.01, 200)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if success:
            fit = models.fit_garch(x)
            assert len(fit["attempts"]) == 3
            assert all(a["bound_clipping_warnings"] == 1
                       for a in fit["attempts"])
        else:
            with pytest.raises(RuntimeError, match="did not converge"):
                models.fit_garch(x)
        assert [str(w.message) for w in caught] == [
            "Unrelated numerical warning"] * 3
        warnings.warn(models.BOUND_CLIPPING_MESSAGE, RuntimeWarning)
        assert str(caught[-1].message) == models.BOUND_CLIPPING_MESSAGE
