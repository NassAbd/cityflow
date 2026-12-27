from datetime import UTC, datetime

import pytest

from src.serve import attest


@pytest.mark.parametrize("confirmation", ["", "non", "no"])
def test_no_account_confirmation_stops(confirmation):
    with pytest.raises(SystemExit):
        attest(lambda _: confirmation)


def test_process_only_confirmation():
    answers = iter(["oui", "0,15", "no-expiry"])
    data = attest(lambda _: next(answers))
    assert data["NEBIUS_GRANT_USD"] == "0.15"
    assert data["NEBIUS_GRANT_ONLY"] == data["TAVILY_PAYGO_OFF"] == "1"
    assert "NEBIUS_API_KEY" not in data and "TAVILY_API_KEY" not in data
    assert (
        datetime.now(UTC) - datetime.fromisoformat(data["NEBIUS_CHECKED_AT"])
    ).total_seconds() < 5


def test_real_launcher_eligible_without_generation(tmp_path, monkeypatch):
    from src import api, budget, serve

    answers = iter(["oui", "0.10", "no-expiry"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    monkeypatch.setattr(budget, "LEDGER", tmp_path / "budget.sqlite3")
    for key in ("NEBIUS_API_KEY", "TAVILY_API_KEY"):
        monkeypatch.setenv(key, "synthetic-local-only")
    for key in (
        "NEBIUS_CHECKED_AT",
        "TAVILY_PAYGO_OFF",
        "NEBIUS_GRANT_USD",
        "NEBIUS_GRANT_ONLY",
        "NEBIUS_GRANT_EXPIRES",
        "CITYFLOW_RECORD_LIVE",
    ):
        monkeypatch.setenv(key, "")
        monkeypatch.delenv(key)
    monkeypatch.setenv("CITYFLOW_PORT", "8001")
    launched = []

    def start(app, **options):
        assert (
            app == "src.api:app"
            and options["port"] == 8001
            and options["host"] == "127.0.0.1"
        )
        services = api.config()["services"]
        assert services["nebius"]["ready"] and services["tavily"]["ready"]
        assert services["nebius"]["remaining"]["calls"] == 30
        launched.append(app)

    monkeypatch.setattr(serve.uvicorn, "run", start)
    serve.main()
    assert launched == ["src.api:app"]
