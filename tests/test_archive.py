"""Verify published live measurements from saved outcomes. No provider clients."""

import json
from decimal import Decimal
from pathlib import Path

import pytest
from icalendar import Calendar

from src.schema import Result, Usage

ROOT = Path("records")
TRIALS = sorted(ROOT.glob("live-*.json"))


@pytest.mark.parametrize("file", TRIALS, ids=lambda f: f.stem)
def test_live_archive(file: Path):
    result = Result.model_validate(json.loads(file.read_text())["result"])
    assert result.origin == "live" and not result.activated
    assert all(step.status != "pending" for step in result.steps)
    assert result.tool_calls == sum(step.kind == "tool" for step in result.steps)
    artifact = file.with_suffix(".ics")
    if result.status != "success":
        assert not artifact.exists() and not result.calendar_url and not result.segments
        return
    assert result.total_cents == 0 and result.intent
    events = Calendar.from_ical(artifact.read_bytes()).walk("VEVENT")
    assert len({str(s["uid"]) for s in events}) == len(events) == len(result.segments)
    for segment, event in zip(result.segments, events, strict=True):
        assert event.decoded("dtstart").isoformat() == segment.start
        assert event.decoded("dtend").isoformat() == segment.end
        if segment.title:
            assert segment.url == str(event["URL"])
            assert {p.label for p in segment.proofs if p.status == "Verified"} >= {
                "Date et heures locales",
                "Lieu",
                "Tarif",
                "Accès",
                "Public",
            }


def test_six_generations_include_the_separate_evidence_experiment():
    diagnostic = json.loads((ROOT / "evidence-check.json").read_text())
    records = [json.loads(f.read_text())["result"] for f in TRIALS] + [diagnostic]
    usage = [Usage.model_validate(r["usage"]) for r in records]
    assert sum(u.calls for u in usage) == 6
    assert sum(u.tokens_in for u in usage) == 2042
    assert sum(u.tokens_out for u in usage) == 1020
    assert sum(Decimal(str(u.cost_usd)) for u in usage) == Decimal("0.0005102")
    assert (
        sum(u.tavily_reserved for u in usage)
        == sum(u.tavily_credits for u in usage)
        == 1
    )
    assert diagnostic["action"] in diagnostic["alternatives"]
    assert len(diagnostic["after"]) == 4
    assert all(v["status"] == "Unknown" for v in diagnostic["after"].values())
