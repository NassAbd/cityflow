.PHONY: install build demo run budget check test

WEB_SOURCES := $(shell find web/src web/public -type f) web/index.html web/tsconfig.json web/vite.config.ts

install: web/dist/index.html
	uv sync --locked

web/node_modules/.cityflow-installed: web/package.json web/package-lock.json web/.node-version
	npm --prefix web ci --no-audit --no-fund
	touch $@

web/dist/index.html: web/node_modules/.cityflow-installed $(WEB_SOURCES)
	npm --prefix web run build

build: web/node_modules/.cityflow-installed
	npm --prefix web run build

demo: install
	env UV_NO_ENV_FILE=1 NEBIUS_API_KEY= TAVILY_API_KEY= uv run --locked --offline uvicorn src.api:app --host 127.0.0.1 --port "$${CITYFLOW_PORT:-8000}"

budget:
	uv run --locked --offline --env-file .env python -m src.budget

run: install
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
