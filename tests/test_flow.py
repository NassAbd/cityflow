import json
from pathlib import Path

import pytest
from icalendar import Calendar

from src.flow import execute
from src.schema import Request

CASES = json.loads(Path("records/prompts.json").read_text())


@pytest.mark.parametrize("mode", ["standard", "agentic"])
@pytest.mark.parametrize("case", CASES)
def test_real_replay(case, mode):
    result, calendar = execute("test", Request(prompt=case["prompt"], mode=mode))
    assert result.status == "success", result.message
    assert not result.activated
    assert calendar and result.recorded_usage and result.intent
    assert result.usage.calls == 0 and result.recorded_usage.calls == 1
    assert result.segments[0].a == result.segments[-1].b == "Châtelet"
    assert result.total_cents == 0
    assert len(result.segments) == (5 if case["id"] == "M1" else 3)
    assert len(Calendar.from_ical(calendar).walk("VEVENT")) == len(result.segments)
    assert all(t.status != "pending" for t in result.steps)
    assert result.tool_calls == sum(t.kind == "tool" for t in result.steps)
    for act in result.segments[1::2]:
        assert len(act.proofs) >= 6 and act.url.startswith(
            "https://www.paris.fr/evenements/"
        )
    if case["id"] == "M3":
        assert str(result.intent.day) == "2027-01-29"


def test_no_fake_data():
    r, ics = execute("test", Request(prompt="Le concert que je veux demain"))
    assert not ics and r.status == "clarification" and not r.segments
