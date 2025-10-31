.PHONY: help install install-dev test test-cov lint format type-check clean build publish docs

help:
	@echo "Meerkat SDK - Development Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make install       Install package"
	@echo "  make install-dev   Install with dev dependencies"
	@echo ""
	@echo "Testing:"
	@echo "  make test          Run tests"
	@echo "  make test-cov      Run tests with coverage"
	@echo ""
	@echo "Code Quality:"
	@echo "  make lint          Run linter (ruff)"
	@echo "  make format        Format code (black + isort)"
	@echo "  make type-check    Run type checker (mypy)"
	@echo "  make check-all     Run all checks"
	@echo ""
	@echo "Build:"
	@echo "  make clean         Clean build artifacts"
	@echo "  make build         Build distribution"
	@echo "  make publish       Publish to PyPI"
	@echo ""
	@echo "Documentation:"
	@echo "  make docs          Build documentation"

install:
	pip install -e .

install-dev:
	pip install -e ".[dev,all]"
	pre-commit install

test:
	pytest

test-cov:
	pytest --cov=meerkat --cov-report=html --cov-report=term

lint:
	ruff check meerkat tests examples

format:
	black meerkat tests examples
	isort meerkat tests examples

type-check:
	mypy meerkat

check-all: lint type-check test
	@echo "✅ All checks passed!"

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf .ruff_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build: clean
	python -m build

publish: build
	python -m twine upload dist/*

docs:
	mkdocs build
	@echo "Documentation built in site/"
