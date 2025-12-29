.PHONY: help install install-dev setup test clean format lint run

help:
	@echo "Available commands:"
	@echo "  make install      - Install production dependencies"
	@echo "  make install-dev  - Install development dependencies"
	@echo "  make setup        - Setup project (install deps + playwright browsers)"
	@echo "  make test         - Run tests"
	@echo "  make clean        - Clean generated files"
	@echo "  make format       - Format code with black"
	@echo "  make lint         - Run linters"
	@echo "  make run          - Run the main scraper"

install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements.txt
	pip install -e ".[dev]"

setup: install
	playwright install chromium

test:
	pytest tests/ -v

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf build/ dist/

format:
	black src/ tests/ main.py examples/

lint:
	flake8 src/ tests/ main.py examples/
	mypy src/

run:
	python main.py
