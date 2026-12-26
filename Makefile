.PHONY: help setup db migrate-create migrate-up migrate-down serve api lint test

help:
	@echo "make setup           install dependencies and create .env if missing"
	@echo "make db              start Postgres and wait until it is healthy"
	@echo "make migrate-create  create Alembic revision, MSG=... required"
	@echo "make migrate-up      apply all Alembic migrations"
	@echo "make migrate-down    roll back the last Alembic migration"
	@echo "make serve           start the API on http://127.0.0.1:8000"
	@echo "make api             build image and start the API in Docker"
	@echo "make lint            run ruff, mypy and pre-commit"
	@echo "make test            run pytest"

setup:
	uv sync
	@if [ ! -f .env ]; then cp .env.example .env; fi

db:
	docker compose up -d --wait

migrate-create:
	@test -n "$(MSG)" || (echo "MSG is required, e.g. make migrate-create MSG='add column'" && exit 1)
	uv run python -m alembic revision --autogenerate -m "$(MSG)"

migrate-up:
	uv run python -m alembic upgrade head

migrate-down:
	uv run python -m alembic downgrade -1

serve:
	uv run uvicorn rotten_detector.api.main:app --reload --host 127.0.0.1 --port 8000

lint:
	uv run ruff check src
	uv run python -m mypy src
	uv run python -m pre_commit run --all-files

test:
	uv run python -m pytest

api:
	docker compose up -d --build --wait api
