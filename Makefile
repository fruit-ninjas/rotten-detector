.PHONY: help setup db migrate serve lint

help:
	@echo "make setup    install dependencies and create .env if missing"
	@echo "make db       start Postgres and wait until it is healthy"
	@echo "make migrate  apply Alembic migrations"
	@echo "make serve    start the API on http://127.0.0.1:8000"
	@echo "make lint     run ruff, mypy, pytest and pre-commit"

setup:
	uv sync
	@if [ ! -f .env ]; then cp .env.example .env; fi

db:
	docker compose up -d --wait

migrate:
	uv run rotten-migrate

serve:
	uv run uvicorn rotten_detector.api.main:app --reload --host 127.0.0.1 --port 8000

lint:
	bash scripts/lint.sh
