.PHONY: install install-dev lint format test run clean

install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements-dev.txt

lint:
	ruff check bot/ tests/

format:
	ruff format bot/ tests/

test:
	python -m pytest tests/ -v

test-cov:
	python -m pytest tests/ -v --cov=bot --cov-report=html

run:
	python -m bot.main

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	rm -rf htmlcov .coverage
