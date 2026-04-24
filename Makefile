PYTHON := .venv/bin/python
PIP := .venv/bin/pip

.PHONY: venv install test lint run run-api

venv:
	python3 -m venv .venv

install:
	$(PIP) install -r requirements.txt

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m compileall app tests main.py

run:
	$(PYTHON) main.py

run-api:
	$(PYTHON) main.py --use-api
