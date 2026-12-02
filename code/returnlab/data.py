"""Validate and fingerprint a frozen EOD price-level snapshot."""
import hashlib

import numpy as np
import pandas as pd

from .config import ROOT, read_config


def sha256(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_prices(config: dict | None=None) -> pd.DataFrame:
    """Reject ambiguous timestamps and invalid levels; never fill gaps."""
    cfg = config or read_config()
    raw = pd.read_csv(ROOT / cfg["data_path"])
    dates = pd.to_datetime(raw.pop(cfg["date_column"]), errors="raise")
    if dates.isna().any() or dates.duplicated().any():
        raise ValueError("Missing or duplicate timestamps")
    if not dates.is_monotonic_increasing:
        raise ValueError("Timestamps must be increasing")
    raw.index = pd.DatetimeIndex(dates, name="Date")
    raw = raw.loc[cfg["start"]:cfg["end"], cfg["assets"]].astype(float)
    if len(raw) < 100:
        raise ValueError("At least 100 selected level observations required")
    values = raw.to_numpy()
    if np.isinf(values).any() or (values <= 0).any():
        raise ValueError("Observed levels must be finite and positive")
    if raw.isna().all().any():
        raise ValueError("An asset has no observations in the selected period")
    if cfg.get("benchmark") and raw[cfg["benchmark"]].isna().any():
        raise ValueError("Benchmark grid must have complete benchmark levels")
    return raw


def fingerprint(config: dict | None=None) -> dict:
    cfg = config or read_config()
    prices = load_prices(cfg)
    return {
        "sha256": sha256(ROOT / cfg["data_path"]), "config": cfg,
        "first_level": prices.index[0].date().isoformat(),
        "last_level": prices.index[-1].date().isoformat(),
        "level_rows": len(prices),
        "missing_levels": prices.isna().sum().to_dict(),
    }
