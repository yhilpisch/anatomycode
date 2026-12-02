"""Project configuration anchored to the repository, not the working folder."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read_config(path: Path | None=None) -> dict:
    """Read the single empirical contract."""
    return json.loads((path or ROOT / "config.json").read_text())
