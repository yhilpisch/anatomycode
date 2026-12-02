<img src="https://hilpisch.com/tpq_logo_bic.png" width="25%" align="right">

# An Anatomy of the Financial Return · Companion Code

**Mathematical Foundations, Empirical Evidence, and Financial Implications
with Python**

This repository contains the Python package, five notebooks, 24 exercises and
executable solutions accompanying *An Anatomy of the Financial Return* by
Dr. Yves J. Hilpisch. It connects exact return identities to statistical
assumptions, empirical evidence, conditional forecasts and portfolio decisions.
The frozen input data are included, so the examples run without a ZIP download,
a market-data API key or a CPF login.

---

## Copyright and Contact

- &copy; Dr. Yves J. Hilpisch
- AI-Powered by different LLMs
- The Python Quants GmbH · <https://tpq.io>
- <https://hilpisch.com> · <https://linktr.ee/dyjh>

---

## Main Resources

- [Exercises](EXERCISES.md) and [solutions](SOLUTIONS.md)
- [Python package](code/returnlab/) and [data conventions](data/README.md)

This companion runs independently. The research follows the article's
version 1.0; its source, publication archive and release tag are maintained
separately.

## Notebooks

Open a notebook locally or use its Colab badge. In Colab, select a CPU runtime
and run the cells in order. The first cell clones this repository and installs
its package into the running Python environment before scientific imports.
No Drive mount or manual file upload is required.
If installation changes an already loaded scientific library, the setup cell
asks you to restart the runtime and run all cells again.

| Part | Notebook | Google Colab |
| --- | --- | --- |
| I · Mathematics | [Exact identities, compounding and portfolios](notebooks/01_mathematics.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yhilpisch/anatomycode/blob/main/notebooks/01_mathematics.ipynb) |
| II · Statistics | [Distributions, uncertainty and expectations](notebooks/02_statistics.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yhilpisch/anatomycode/blob/main/notebooks/02_statistics.ipynb) |
| III · Empirics | [Data, dependence and first passage](notebooks/03_empirics.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yhilpisch/anatomycode/blob/main/notebooks/03_empirics.ipynb) |
| IV · Models | [Chronological forecasts and diagnostics](notebooks/04_models.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yhilpisch/anatomycode/blob/main/notebooks/04_models.ipynb) |
| V · Implications | [Risk, performance, utility and growth](notebooks/05_implications.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yhilpisch/anatomycode/blob/main/notebooks/05_implications.ipynb) |

Notebooks use the TPQ branding, inline SVG figures, the navy/blue plotting
palette, consistent numerical formatting, short narrative lead-ins and one
intended displayed result per cell. Source notebooks have no saved outputs.

The empirical notebooks prepare missing results automatically. The first run
fits the declared models and rebuilds the research figures; allow a few minutes
on a fresh CPU runtime. Later runs reuse results only when their input,
configuration, source and runtime fingerprints match. A deleted Colab runtime
needs a fresh clone and preparation run.

## Quick Start

Use Python 3.12 for the paper's reference environment; the companion supports
Python 3.10 and later with the dependency ranges in `pyproject.toml`.
Create an environment outside Dropbox, activate it, and install editable:

```bash
git clone https://github.com/yhilpisch/anatomycode.git
cd anatomycode
python3.12 -m venv ~/venvs/anatomycode
source ~/venvs/anatomycode/bin/activate
python -m pip install -e '.[notebooks,test]'
python -m jupyter lab
```

Open any of the five notebooks and run it from top to bottom. To reproduce the
research and exercise answers from the terminal:

```bash
make results test check
make notebooks
make solutions
```

`PYTHON=/path/to/python` selects another prepared interpreter. Notebook
validation writes executed copies to an external temporary directory and
requires local Jupyter kernel ports; it preserves the source notebooks.
No LaTeX installation is required to run the code, tests or notebooks.

## Repository Layout

- `code/returnlab/` — return accounting, statistics, causal forecast evaluation,
  risk diagnostics, rebalancing, teaching examples and reproducible figures.
- `notebooks/` — five narrative workbooks matching Parts I–V of the article.
- `data/` — the frozen adjusted-price panel, native bars, metadata and checksums.
- `tests/` — financial identities, data integrity, forecast causality and
  runtime/cache checks.
- `tools/` — source-preserving notebook execution and companion validation.
- `config.json` — the declared universe, calendars, sample windows and methods.
- `EXERCISES.md` / `SOLUTIONS.md` — 24 questions with executable answers.
- `outputs/` / `figures/` — regenerated results and figures, excluded from Git.

The empirical and simulation algorithms originate in the article's canonical
`returnlab` package. Companion-specific changes provide notebook setup and
compatibility with the statsmodels and Matplotlib versions in Colab. They do
not change the forecast protocol or select models using holdout results.

## Data and Reproducibility

The EODHD snapshot was retrieved on 28 November 2026. The long SPY benchmark
covers 2000–2025; the nine-instrument comparison starts in 2016. Equities/ETFs
use vendor adjusted closes; FX and cryptocurrency use spot closes. Native
calendars are retained separately. No missing prices are filled implicitly.
Provider EOD date labels do not establish synchronous cross-market valuation.

The owner confirmed the required distribution rights. Frozen CSV inputs and
same-stem metadata are deliberately tracked here to make Colab self-contained.
Original download-side redistribution notes describe the historical local
snapshot; the companion's distribution confirmation is recorded in
[data/README.md](data/README.md). Credentials are never included.

`requirements-paper.lock` records the exact Python package versions used for
article validation, with a platform marker for the macOS-only dependency.
Install it only in a separate Python 3.12 environment when matching the paper's
software stack. The Colab setup uses compatible dependency ranges to avoid
forcing a macOS-specific environment into a managed runtime. Numerical results
can differ slightly across library versions; compare methods and tolerances
rather than assuming every printed final digit is portable.

`make results` is offline. It records versions, configuration, input hashes,
optimiser starts and output checksums in `outputs/`. Changing the data requires
a new snapshot and matching provenance; a checksum mismatch fails explicitly.
Current-vintage adjusted history is not point-in-time vendor history.

## Validation

Validation on Python 3.12 passed all 40 tests, executed the exercise solutions
and ran all five notebooks both locally and through their Colab setup branch
from a fresh public GitHub clone. Each notebook produced inline SVG figures.
The Colab branch check ran in an external local environment; a hosted Google
Colab session was not part of this validation.

## Disclaimer

The material in this repository is provided **for educational and personal
research use only**. It is not investment advice and does not constitute an
offer to buy or sell any financial instrument. Historical and simulated
performance do not indicate future results. Trading involves risk, including
the loss of capital. No warranty or guarantee, express or implied, is provided.

You are responsible for decisions based on this code or the accompanying
materials. The authors and The Python Quants GmbH are not responsible for
direct or indirect losses or damages arising from its use. Review assumptions,
data, costs and implementation before any production or financial use.

## License and Usage Restrictions

This code is licensed for **personal, non-commercial use only**. You may clone
and run it for learning and private experimentation, and adapt examples for
private study or internal prototypes not shared outside your organisation.

You may not use it or direct derivatives in commercial products/services,
paid consulting, commercial training, or publicly distributed courses and
workshops, or republish substantial portions in books, articles, blogs or other
media, without prior written permission from **The Python Quants GmbH**.
The supplied market data retain their provider's applicable rights and terms;
this repository does not grant a general licence to redistribute vendor data.

See [LICENSE](LICENSE). For commercial use, licensing or custom training,
contact [The Python Quants](https://tpq.io) or [hilpisch.com](https://hilpisch.com).
