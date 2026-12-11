PYTHON ?= python3
PIP ?= $(PYTHON) -m pip
NPM ?= npm

.PHONY: install install-py install-web test test-py test-web lint fmt bench dev api web build docker screenshots

install: install-py install-web

install-py:
	$(PIP) install -e ".[dev]"

install-web:
	cd web && $(NPM) ci

test: test-py test-web

test-py:
	$(PYTHON) -m pytest

test-web:
	cd web && $(NPM) test

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .
	cd web && npx tsc -b

fmt:
	$(PYTHON) -m ruff format .
	$(PYTHON) -m ruff check --fix .

bench:
	$(PYTHON) bench/run_benchmark.py

api:
	$(PYTHON) -m uvicorn casefile_api.main:app --reload --port 8000

web:
	cd web && $(NPM) run dev

# API on :8000 and the Vite dev server on :5173 (proxying /api); Ctrl-C stops both.
dev:
	@trap 'kill 0' INT TERM EXIT; \
	$(PYTHON) -m uvicorn casefile_api.main:app --reload --port 8000 & \
	cd web && $(NPM) run dev

build:
	cd web && $(NPM) run build
