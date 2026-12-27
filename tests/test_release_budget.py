import sqlite3

import pytest

from src import budget


def test_new_checkout_starts_with_own_allowance(tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "LEDGER", tmp_path / "budget.sqlite3")
    monkeypatch.setenv("CITYFLOW_MAX_CALLS", "12")
    assert budget.reserve("nebius") == {"calls": 12, "tokens": 200000, "usd": 0.04}
    assert budget.reserve("tavily") == {"credits": 6}
    with sqlite3.connect(budget.LEDGER) as db:
        assert db.execute("SELECT SUM(spent) FROM budget").fetchone() == (0,)
    monkeypatch.delenv("CITYFLOW_MAX_CALLS")
    assert budget.reserve("nebius")["calls"] == 12


def test_existing_ledger_requires_explicit_renewal(tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "LEDGER", tmp_path / "budget.sqlite3")
    with sqlite3.connect(budget.LEDGER) as db:
        db.execute(
            "CREATE TABLE budget(metric TEXT PRIMARY KEY, spent INTEGER, ceiling INTEGER)"
        )
        db.execute("INSERT INTO budget VALUES('calls',245,245)")
    monkeypatch.setenv("CITYFLOW_MAX_CALLS", "275")
    assert budget.reserve("nebius")["calls"] == 0
    budget.raise_ceiling("calls", 245, 275)
    assert budget.reserve("nebius")["calls"] == 30
    with pytest.raises(budget.Blocked):
        budget.raise_ceiling("calls", 245, 275)
    with sqlite3.connect(budget.LEDGER) as db:
        assert db.execute(
            "SELECT spent FROM budget WHERE metric='calls'"
        ).fetchone() == (245,)


def test_grant_window_does_not_move_with_reservations(tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "LEDGER", tmp_path / "budget.sqlite3")
    grant = budget.attested_grant("first-session", 100)
    budget.reserve("nebius", tokens=20, units=80, grant=grant)
    assert budget.attested_grant("first-session", 100) == 100
    with pytest.raises(budget.Blocked):
        budget.reserve("nebius", tokens=12, units=22, grant=grant)
    assert budget.attested_grant("new-attestation", 12) == 92
