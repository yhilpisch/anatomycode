"""Freeze EODHD native bars using the existing Finance API wrapper.

Credentials stay outside this repository. Exception text from HTTP clients
is deliberately not printed because request URLs can contain API tokens.
"""
import argparse
import importlib.util
import json
import os
import runpy
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

from .config import ROOT, read_config
from .data import sha256


def fetch(wrapper_dir: Path, credentials: Path | None=None):
    cfg = read_config()
    destination = ROOT / cfg["data_path"]
    if destination.exists():
        raise FileExistsError("Choose a new snapshot path; never overwrite")
    token = os.environ.get("EODHD_API_TOKEN")
    if not token:
        secrets = runpy.run_path(str(credentials or wrapper_dir / "creds.py"))
        token = secrets["eod_key"]
    spec = importlib.util.spec_from_file_location(
        "anatomy_eod_wrapper", wrapper_dir / "tpqeod.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    client = module.tpqeod(api_key=token, log_level="error")
    # The legacy wrapper has no timeout parameter; add one to its requests.
    original_get = module.requests.get

    def timed_get(*args, **kwargs):
        kwargs.setdefault("timeout", 60)
        return original_get(*args, **kwargs)

    module.requests.get = timed_get
    native_dir = destination.parent / "native"
    native_dir.mkdir(parents=True, exist_ok=True)
    series, records = {}, {}
    retrieved = datetime.now(timezone.utc).isoformat()
    for name, spec in cfg["instruments"].items():
        try:
            bars = client.get_eod_data(
                spec["symbol"], spec["exchange"],
                start=date.fromisoformat(cfg["start"]),
                stop=date.fromisoformat(cfg["end"]))
        except Exception:
            raise RuntimeError(f"EODHD retrieval failed for {name}") from None
        bars.columns = bars.columns.str.lower().str.strip()
        bars.index.name = cfg["date_column"]
        if bars.index.has_duplicates or not bars.index.is_monotonic_increasing:
            raise ValueError(f"Invalid native timestamps for {name}")
        if not {"close", "adjusted_close"}.issubset(bars.columns):
            raise ValueError(f"Missing close fields for {name}")
        selected = bars[spec["field"]].astype(float)
        if selected.isna().any() or (selected <= 0).any():
            raise ValueError(f"Invalid native values for {name}")
        raw_path = native_dir / f"{name}.csv"
        bars.to_csv(raw_path, float_format="%.10g")
        meta = {
            "source_institution": "EOD Historical Data (EODHD)",
            "source_urls": [f"https://eodhd.com/api/eod/"
                            f"{spec['symbol']}.{spec['exchange']}",
                            "https://eodhd.com/help/methodology"],
            "retrieval_date": retrieved,
            "redistribution_note": "Licensed local input; not redistributed",
            "transformation_summary": "Native daily bars; no filling",
            "schema": {"Date": "provider date label", "fields":
                       list(bars.columns)},
            "intended_usage": "An Anatomy of the Financial Return",
            "sha256": sha256(raw_path), "rows": len(bars), **spec,
            "first": bars.index[0].date().isoformat(),
            "last": bars.index[-1].date().isoformat(),
        }
        raw_path.with_suffix(".meta.json").write_text(
            json.dumps(meta, indent=2) + "\n")
        records[name] = meta
        series[name] = selected
        print(f"{name}: {len(bars)} native observations", flush=True)
    # A reference grid is a sampling choice, not a forward-filled panel.
    reference = series[cfg["benchmark"]].index
    panel = pd.DataFrame({k: s.reindex(reference)
                          for k, s in series.items()})
    panel.to_csv(destination, float_format="%.10g")
    manifest = {
        "source_institution": "EOD Historical Data (EODHD)",
        "source_urls": ["https://eodhd.com/financial-apis/"
                        "api-for-historical-data-and-volumes"],
        "retrieval_date": retrieved, "sha256": sha256(destination),
        "redistribution_note": "Licensed local inputs; excluded from Git",
        "transformation_summary": "Native selected fields reindexed to "
        "benchmark date grid without filling; all native bars retained",
        "schema": {"Date": "benchmark date label", **cfg["series_notes"]},
        "intended_usage": "An Anatomy of the Financial Return",
        "native": records,
    }
    destination.with_suffix(".meta.json").write_text(
        json.dumps(manifest, indent=2) + "\n")
    (ROOT / "data/manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wrapper-dir", type=Path,
                        default=ROOT.parents[1] / "topics/apis/eod")
    parser.add_argument("--credentials", type=Path)
    args = parser.parse_args()
    try:
        fetch(args.wrapper_dir, args.credentials)
    except Exception as error:
        print(f"Retrieval stopped: {type(error).__name__}. "
              "Check credentials, entitlements and configuration locally.",
              file=sys.stderr)
        sys.exit(1)
