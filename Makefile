.PHONY: install build demo run budget check test

install:
	uv sync --locked
	npm --prefix web ci --no-audit --no-fund
	$(MAKE) build

build:
	npm --prefix web run build

demo:
	env UV_NO_ENV_FILE=1 NEBIUS_API_KEY= TAVILY_API_KEY= uv run --locked --offline uvicorn src.api:app --host 127.0.0.1 --port 8000

budget:
	uv run --locked --offline --env-file .env python -m src.budget

run:
	umask 077 && uv run --locked --offline --env-file .env python -m src.serve

check:
	uv run --locked --offline ty check
	uv run --locked --offline ruff check .
	npm --prefix web run typecheck
	npm --prefix web run lint

test: check
	uv run --locked --offline pytest -q
	uv run --locked --offline python -m src.benchmark
	PYTHONPATH=. uv run --locked --offline python validation/phase1.1/replay.py
	npm --prefix web test
	$(MAKE) build
	npm --prefix web run test:e2e
