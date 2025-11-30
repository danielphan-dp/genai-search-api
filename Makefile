.PHONY: dev test test-watch lint lint-fix format install clean

# Development server with hot reload
dev:
	uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Run all tests
test:
	uv run pytest tests/ -v

# Test watch mode - auto-run tests on file changes
test-watch:
	uv run ptw -- tests/ -v

# Lint check
lint:
	uv run ruff check src/ tests/

# Lint and auto-fix
lint-fix:
	uv run ruff check src/ tests/ --fix

# Format code
format:
	uv run ruff format src/ tests/

# Install dependencies
install:
	uv sync

# Clean cache files
clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	find . -type d -name .ruff_cache -exec rm -rf {} +
