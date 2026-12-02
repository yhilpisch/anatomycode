"""Frozen-input checks and compatibility with Colab's dependency versions."""
import json

import numpy as np
import pandas as pd
import pytest

from returnlab import diagnostics, notebooks
from returnlab.data import sha256


def test_frozen_panel_and_all_native_hashes_are_verified():
    manifest = notebooks.verify_inputs()
    assert len(manifest["native"]) == 9


def test_native_corruption_fails_even_when_panel_is_unchanged(
        tmp_path, monkeypatch):
    snapshot = tmp_path / "data/snapshot"
    (snapshot / "native").mkdir(parents=True)
    panel = snapshot / "prices.csv"
    panel.write_text("Date,SPY\n2024-01-02,100\n")
    native = snapshot / "native/SPY.csv"
    native.write_text("original input")
    manifest = {"sha256": sha256(panel),
                "native": {"SPY": {"sha256": sha256(native)}}}
    (tmp_path / "data/manifest.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(notebooks, "ROOT", tmp_path)
    monkeypatch.setattr(notebooks, "read_config", lambda: {
        "data_path": "data/snapshot/prices.csv"})
    native.write_text("modified input")
    with pytest.raises(ValueError, match="Native input"):
        notebooks.verify_inputs()


def test_legacy_statsmodels_tuple_api_does_not_receive_new_keyword(monkeypatch):
    def legacy(resid, nlags):
        return 12.5, 0.02, 2.0, 0.03
    monkeypatch.setattr(diagnostics, "het_arch", legacy)
    x = pd.Series(np.random.default_rng(42).normal(size=500))
    result = diagnostics.dependence(x)
    assert result["arch_lm_stat"] == 12.5
    assert result["arch_lm_p"] == 0.02


def test_missing_result_cache_is_not_silently_reused(tmp_path, monkeypatch):
    from returnlab import build_examples
    monkeypatch.setattr(build_examples, "OUT", tmp_path)
    assert not notebooks.results_current()
