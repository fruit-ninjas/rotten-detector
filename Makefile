.PHONY: help setup db migrate rollback serve api lint

help:
	@echo "make setup     install dependencies and create .env if missing"
	@echo "make db        start Postgres and wait until it is healthy"
	@echo "make migrate   apply all Alembic migrations"
	@echo "make rollback  roll back all Alembic migrations"
	@echo "make serve     start the API on http://127.0.0.1:8000"
	@echo "make api       build image and start the API in Docker"
	@echo "make lint      run ruff, mypy, pytest and pre-commit"

setup:
	uv sync
	@if [ ! -f .env ]; then cp .env.example .env; fi

db:
	docker compose up -d --wait

migrate:
	uv run rotten-migrate

rollback:
	uv run python -m alembic downgrade base

serve:
	uv run uvicorn rotten_detector.api.main:app --reload --host 127.0.0.1 --port 8000

lint:
	bash scripts/lint.sh

api:
	docker compose up -d --build --wait api
