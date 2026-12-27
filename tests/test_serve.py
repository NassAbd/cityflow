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
