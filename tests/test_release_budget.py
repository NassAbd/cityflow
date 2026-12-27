from src import budget


def test_new_checkout_carries_final_reservations(tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "LEDGER", tmp_path / "budget.sqlite3")
    for _, _, variable in budget.LIMITS.values():
        monkeypatch.delenv(variable, raising=False)
    assert budget.reserve("nebius") == {"calls": 0, "tokens": 427398, "usd": 0.0446614}
    assert budget.reserve("tavily") == {"credits": 6}
