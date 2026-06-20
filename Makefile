.PHONY: install test test-cov demo-bgp demo-latency lint clean help

install:
	pip install -e ".[dev]"

test:
	python -m pytest tests/ -v

test-cov:
	python -m pytest tests/ --cov=agents --cov=tools --cov-report=term-missing

demo-bgp:
	python examples/run_bgp_incident.py

demo-latency:
	python examples/run_latency_cascade.py

lint:
	python -m py_compile agents/*.py tools/*.py tests/*.py examples/*.py
	@echo "Syntax OK"

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache .coverage htmlcov

help:
	@echo "make install      Install package + dev deps"
	@echo "make test         Run full test suite"
	@echo "make test-cov     Run tests with coverage report"
	@echo "make demo-bgp     Run BGP incident example"
	@echo "make demo-latency Run latency cascade example"
	@echo "make lint         Syntax-check all Python files"
	@echo "make clean        Remove cache and build artifacts"
