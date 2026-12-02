"""Independent checks of risk transformations and empirical accounting."""
import json

import numpy as np
from numpy.testing import assert_allclose
from scipy import integrate, stats

from returnlab.config import ROOT, read_config
from returnlab.data import load_prices, sha256
from returnlab.returns import aggregate, compute_returns, wealth
from returnlab.risk import conditional_simple_risk


def test_conditional_t_simple_es_matches_independent_density_integral():
    mean, variance, nu, confidence = 0.0002, 0.0001, 7, 0.99
    var, es = conditional_simple_risk(mean, variance, nu, confidence)
    scale = np.sqrt(variance * (nu - 2) / nu)
    cutoff = stats.t.ppf(1 - confidence, nu)
    integral, error = integrate.quad(
        lambda z: -np.expm1(mean + scale * z) * stats.t.pdf(z, nu),
        -np.inf, cutoff, epsabs=1e-11)
    assert_allclose(es, integral / (1 - confidence), rtol=2e-4)
    assert es >= var
    assert es <= 1


def test_real_snapshot_integrity_and_native_fields():
    cfg = read_config()
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    assert sha256(ROOT / cfg["data_path"]) == manifest["sha256"]
    for asset, record in manifest["native"].items():
        path = (ROOT / cfg["data_path"]).parent / "native" / f"{asset}.csv"
        assert sha256(path) == record["sha256"]
        assert record["rows"] > 100


def test_empirical_wealth_and_period_products():
    cfg = read_config()
    p = load_prices(cfg)[[cfg["benchmark"]]]
    daily = compute_returns(p).iloc[1:, 0]
    assert_allclose(wealth(daily, 1), p.iloc[:, 0] / p.iloc[0, 0],
                    rtol=2e-12)
    for rule in ["W-FRI", "ME"]:
        actual = aggregate(p, rule).iloc[:, 0]
        expected = ((1 + daily).resample(rule).prod() - 1).iloc[1:]
        assert_allclose(actual, expected, atol=2e-14)


def test_conditional_es_limits_and_vectorisation():
    var, es = conditional_simple_risk([0, 0], [0.0001, 0.0004], [5, 5], 0.99)
    assert (es >= var).all()
    assert (es < 1).all()
    assert es[1] > es[0]
