PYTHON ?= python3
VENV := .venv/bin/python
.PHONY: demo texas all test
demo texas all: .venv/.ready
	$(VENV) run.py $@

.venv/.ready: requirements.txt
	$(PYTHON) -m venv .venv
	$(VENV) -m pip install -r requirements.txt
	touch $@

test: .venv/.ready
	$(VENV) -m pip install -r requirements-dev.txt
	$(VENV) -m ruff check .
	$(VENV) -m ruff format --check .
	$(VENV) -m pytest -q
