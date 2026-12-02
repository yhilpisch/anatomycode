.DEFAULT_GOAL := help
PYTHON ?= python
export PYTHONPATH := $(CURDIR)/code
export MPLBACKEND := Agg

.PHONY: help results test check notebooks solutions
help:
	@echo "Targets: results, test, check, notebooks, solutions"
	@echo "Install with: python -m pip install -e '.[notebooks,test]'"

results:
	$(PYTHON) -m returnlab.build_examples

test:
	$(PYTHON) -m pytest -q

check:
	$(PYTHON) tools/check_companion.py

notebooks:
	$(PYTHON) tools/execute_notebooks.py

solutions:
	$(PYTHON) -m returnlab.solutions
