"""Shared display, input validation and offline result preparation."""
import importlib.metadata
import json
import platform

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import ROOT, read_config
from .data import sha256


def configure_display():
    plt.style.use("seaborn-v0_8")
    mpl.rcParams.update({
        "font.family": "sans-serif", "font.size": 10,
        "figure.figsize": (10, 4), "figure.dpi": 110,
        "axes.prop_cycle": plt.cycler(color=[
            "#001F5B", "#3477B8", "#55AFC1", "#B86A36"]),
    })
    np.set_printoptions(precision=4, suppress=True)
    pd.set_option("display.max_rows", 14)
    pd.set_option("display.max_columns", 10)
    pd.set_option("display.width", 100)
    pd.set_option("display.float_format", lambda x: f"{x:,.4f}")


def verify_inputs():
    cfg = read_config()
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    panel = ROOT / cfg["data_path"]
    if not panel.is_file() or sha256(panel) != manifest["sha256"]:
        raise ValueError("Frozen panel missing or modified; restore its source")
    for asset, record in manifest["native"].items():
        path = panel.parent / "native" / f"{asset}.csv"
        if not path.is_file() or sha256(path) != record["sha256"]:
            raise ValueError(f"Native input missing or modified: {asset}")
    return manifest


def results_current():
    from .build_examples import OUT
    path = OUT / "build_manifest.json"
    if not path.is_file() or not (OUT / "results.json").is_file():
        return False
    manifest = json.loads(path.read_text())
    cfg = read_config()
    if (manifest["snapshot_sha256"] != sha256(ROOT / cfg["data_path"])
            or manifest["config_sha256"] != sha256(ROOT / "config.json")):
        return False
    current = {str(p.relative_to(ROOT)) for p in
               (ROOT / "code").rglob("*.py")}
    if current != set(manifest["sources"]):
        return False
    for name, digest in {**manifest["sources"], **manifest["outputs"]}.items():
        file = ROOT / name
        if not file.is_file() or sha256(file) != digest:
            return False
    results = json.loads((OUT / "results.json").read_text())
    if results["python"] != platform.python_version():
        return False
    return all(importlib.metadata.version(name) == version
               for name, version in results["versions"].items())


def ensure_results():
    """Rebuild missing/stale results, never download data or use an API key."""
    verify_inputs()
    if not results_current():
        print("Preparing the offline research results; this can take minutes.")
        from .build_examples import build
        backend = mpl.get_backend()
        try:
            build()
        finally:
            plt.switch_backend(backend)
            configure_display()
    return json.loads((ROOT / "outputs/results.json").read_text())
