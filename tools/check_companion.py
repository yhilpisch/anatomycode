"""Read-only checks of notebook conventions, frozen inputs and output hashes."""
import json
import re
import sys
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from returnlab.notebooks import verify_inputs, results_current


def check():
    verify_inputs()
    paths = sorted((ROOT / "notebooks").glob("*.ipynb"))
    assert len(paths) == 5
    for path in paths:
        notebook = nbformat.read(path, as_version=4)
        nbformat.validate(notebook)
        identifiers = [cell.id for cell in notebook.cells]
        assert len(set(identifiers)) == len(identifiers), path
        for cell in notebook.cells:
            text = cell.source
            assert text and text == text.strip("\n"), path
            lines = text.splitlines()
            assert lines[0].strip() and lines[-1].strip(), path
            if cell.cell_type == "code":
                assert cell.execution_count is None and not cell.outputs, path
                assert all(len(line) <= 80 for line in lines), (path, lines)
        source = "\n".join(c.source for c in notebook.cells)
        for text in ["tpq_logo_bic.png", "colab-badge.svg", "## Disclaimer",
                     "AI-Powered by different LLMs", "%matplotlib inline",
                     "InlineBackend.figure_format = 'svg'", "verify_inputs()"]:
            assert text in source, (path, text)
        assert f"anatomycode/blob/main/notebooks/{path.name}" in source
        assert '"-m", "pip", "install"' in source
    assert results_current(), "Missing or stale results: run make results"
    text = (ROOT / "EXERCISES.md").read_text()
    numbers = {int(v) for v in re.findall(r"^(\d+)\. ", text, re.M)}
    assert numbers == set(range(1, 25))
    print("Checked five house-style notebooks, 24 exercises, native inputs "
          "and current result hashes.")


if __name__ == "__main__":
    check()
