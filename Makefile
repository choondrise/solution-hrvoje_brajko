.PHONY: install run test lint migrate sync docker-build docker-up docker-down ci

install:
	pip install -e ".[dev]"

run:
	uvicorn tickethub.main:app --reload

test:
	pytest

lint:
	ruff check .

migrate:
	alembic upgrade head

sync:
	curl -X POST http://localhost:8000/sync

docker-build:
	docker build -t tickethub:local .

docker-up:
	docker compose up --build

docker-down:
	docker compose down

ci: lint test
