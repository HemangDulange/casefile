PYTHON ?= python3
PIP ?= $(PYTHON) -m pip

.PHONY: install test test-py test-web lint fmt bench dev

install:
	$(PIP) install -e ".[dev]"

test: test-py

test-py:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

fmt:
	$(PYTHON) -m ruff format .
	$(PYTHON) -m ruff check --fix .

bench:
	$(PYTHON) bench/run_benchmark.py

dev:
	@echo "dev server arrives in Phase 4/5"
