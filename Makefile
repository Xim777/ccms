# Use the project virtual environment for all Python commands.
VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(PYTHON) -m pip

.PHONY: setup install run test check clean

# Create the virtual environment and install project dependencies.
setup:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

# Install or refresh dependencies in an existing virtual environment.
install:
	$(PIP) install -r requirements.txt

# Start the local FastAPI development server.
run:
	$(VENV)/bin/uvicorn app.main:app --reload

# Run the test suite.
test:
	$(PYTHON) -m pytest

# Run tests and check that application/test modules compile.
check: test
	$(PYTHON) -m compileall -q app tests

# Remove Python bytecode and pytest cache; preserve source and environment.
clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .pytest_cache
