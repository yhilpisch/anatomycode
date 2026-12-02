"""Execute notebooks into an external temporary folder, preserving sources."""
import tempfile
import sys
import argparse
from jupyter_client import KernelManager
from pathlib import Path

import nbformat
from nbclient import NotebookClient

class SelectedKernel(KernelManager):
    """Run the kernel with this script's selected Python interpreter."""

    def format_kernel_cmd(self, extra_arguments=None):
        command = super().format_kernel_cmd(extra_arguments)
        command[0] = sys.executable
        return command


root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--colab-bootstrap", action="store_true",
                    help="Exercise the Colab branch against a fresh Git clone")
args = parser.parse_args()
folder = Path(tempfile.mkdtemp(prefix="anatomy-notebooks-"))
checkout = folder / "colab-checkout"
paths = sorted((root / "notebooks").glob("*.ipynb"))
if len(paths) != 5:
    raise RuntimeError("Expected five notebooks")
for path in paths:
    notebook = nbformat.read(path, as_version=4)
    if args.colab_bootstrap:
        # Only the temporary validation copy forces runtime detection.
        cell = notebook.cells[4]
        cell.source = cell.source.replace("if IN_COLAB:",
            "IN_COLAB = True\n\nif IN_COLAB:", 1)
        location = ("import os\nos.environ['ANATOMYCODE_COLAB_ROOT'] = "
                    f"{str(checkout)!r}\n")
        cell.source = location + cell.source
    NotebookClient(notebook, timeout=300, kernel_name="python3",
                   kernel_manager_class=SelectedKernel,
                   resources={"metadata": {"path": str(root)}}).execute()
    nbformat.write(notebook, folder / path.name)
    displays = [output.get("data", {}) for cell in notebook.cells
                if cell.cell_type == "code" for output in cell.outputs]
    if not any("image/svg+xml" in output for output in displays):
        raise RuntimeError(f"Expected an inline SVG figure: {path.name}")
    print(f"Executed {path.name}", flush=True)
print(f"Executed copies: {folder}")
