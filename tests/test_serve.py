from src import api, budget, serve


def test_two_keys_start_without_prompts_or_attestations(tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "LEDGER", tmp_path / "budget.sqlite3")
    for key in ("NEBIUS_API_KEY", "TAVILY_API_KEY"):
        monkeypatch.setenv(key, "synthetic-local-only")
    for key in (
        "NEBIUS_CHECKED_AT",
        "NEBIUS_GRANT_ONLY",
        "NEBIUS_GRANT_EXPIRES",
        "NEBIUS_GRANT_USD",
        "TAVILY_PAYGO_OFF",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("CITYFLOW_PORT", "8001")
    launched = []

    def start(app, **options):
        assert (
            app == "src.api:app"
            and options["port"] == 8001
            and options["host"] == "127.0.0.1"
        )
        assert all(service["ready"] for service in api.config()["services"].values())
        launched.append(app)

    monkeypatch.setattr(serve.uvicorn, "run", start)
    serve.main()
    assert launched == ["src.api:app"]
