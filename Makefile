.PHONY: install run test lint

install:
	pip install -e ".[dev]"

run:
	uvicorn tickethub.main:app --reload

test:
	pytest

lint:
	ruff check .
