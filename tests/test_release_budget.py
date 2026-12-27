import sqlite3

import pytest

from src import budget


def test_two_keys_only_has_no_global_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "LEDGER", tmp_path / "budget.sqlite3")
    for name in (
        "CITYFLOW_MAX_USD",
        "CITYFLOW_MAX_CALLS",
        "CITYFLOW_MAX_TOKENS",
        "CITYFLOW_MAX_TAVILY",
    ):
        monkeypatch.delenv(name, raising=False)
    assert budget.reserve("nebius") == {}
    for _ in range(32):
        budget.reserve("nebius", tokens=3, units=5)
        budget.reserve("tavily", web=True)
    with sqlite3.connect(budget.LEDGER) as db:
        assert dict(db.execute("SELECT metric,spent FROM budget")) == {
            "calls": 32,
            "tokens": 96,
            "usd": 160,
            "credits": 32,
        }


def test_old_registries_keep_spend_and_use_current_configuration(tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "LEDGER", tmp_path / "budget.sqlite3")
    with sqlite3.connect(budget.LEDGER) as db:
        db.execute(
            "CREATE TABLE budget(metric TEXT PRIMARY KEY, spent INTEGER NOT NULL, ceiling INTEGER NOT NULL)"
        )
        db.executemany(
            "INSERT INTO budget VALUES(?,?,?)",
            [("calls", 245, 245), ("usd", 1053386, 1500000)],
        )
    monkeypatch.setenv("CITYFLOW_MAX_USD", "0.15")
    assert budget.reserve("nebius") == {"usd": 0.0446614}
    budget.reserve("nebius", tokens=1, units=1)
    monkeypatch.setenv("CITYFLOW_MAX_USD", "0.1053387")
    with pytest.raises(budget.Blocked):
        budget.reserve("nebius", tokens=1, units=1)
    with sqlite3.connect(budget.LEDGER) as db:
        assert db.execute(
            "SELECT spent FROM budget WHERE metric='calls'"
        ).fetchone() == (246,)
