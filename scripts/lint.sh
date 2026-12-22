#!/usr/bin/env bash
set -euo pipefail

uv run ruff check src
uv run python -m mypy src
uv run pytest || test $? -eq 5
uv run python -m pre_commit run --all-files