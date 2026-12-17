set shell := ["bash", "-eu", "-c"]

# List available recipes
default:
    @just --list

# Set up the development environment
setup:
    uv sync --extra dev --extra coverage --extra docs
    uv run prek install

# Update development dependencies and hooks
update-deps:
    uv lock --upgrade
    uv sync --extra dev --extra coverage --extra docs
    uv run prek auto-update

# Run static analysis
lint:
    uv run ruff check .
    uv run ruff format --check .
    uv run mypy --strict brazilcep

# Format source code
format:
    uv run ruff check --fix .
    uv run ruff format .

# Run Git hooks against all files
hooks:
    uv run prek run --all-files

# Run unit tests
test *args:
    uv run --extra dev pytest -v -m "not integration" {{args}}

# Run fast unit tests
test-fast:
    just test -x --tb=short

# Run all tests, including external APIs
test-real:
    uv run --extra dev pytest -v -m integration --tb=short

# Run tests across supported Python versions
test-all:
    #!/usr/bin/env bash
    set -eu
    for version in 3.10 3.11 3.12 3.13 3.14; do
        echo "Testing Python $version"
        UV_PROJECT_ENVIRONMENT=".venv-$version" \
            uv run --python "$version" --extra dev --locked \
            pytest -q -m "not integration"
    done

# Generate coverage reports
coverage:
    uv run --extra dev --extra coverage pytest -m "not integration" \
        --cov=brazilcep \
        --cov-report=term-missing \
        --cov-report=html \
        --cov-report=xml \
        --junitxml=junit.xml \
        --no-cov-on-fail

# Build and serve documentation
docs:
    uv run --extra docs sphinx-autobuild \
        -b html --watch brazilcep docs/source docs/build

# Build documentation
docs-build:
    uv run --extra docs sphinx-build \
        -W -b html docs/source docs/build

# Build package distribution
build:
    uv build

# Run all project checks
check: lint test docs-build build

# Remove generated files and caches
clean:
    rm -rf dist build *.egg-info
    rm -rf .pytest_cache .mypy_cache .ruff_cache
    rm -rf htmlcov docs/build docs/source/_autosummary
    rm -f .coverage .coverage.* coverage.xml junit.xml
    find brazilcep tests -type d -name __pycache__ -prune -exec rm -rf {} +

# Remove generated files and virtual environments
clean-all: clean
    rm -rf .venv .venv-3.*
