PYTHON ?= python3
VENV := .venv
BIN := $(VENV)/bin

.PHONY: install demo test eval lint google-auth mcp

$(BIN)/python:
	$(PYTHON) -m venv $(VENV)

install: $(BIN)/python
	$(BIN)/python -m pip install -q -e ".[dev]"

demo: install
	$(BIN)/python -m runmyday

test: install
	$(BIN)/python -m pytest

eval: install
	$(BIN)/python -m pytest tests/evals

lint: install
	$(BIN)/python -m ruff check src tests
	$(BIN)/python -m ruff format --check src tests

google-auth: install
	$(BIN)/python -m runmyday.auth.google

mcp: install
	$(BIN)/python -m runmyday.mcp
