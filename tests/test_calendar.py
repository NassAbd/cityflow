"""Calendar provenance, decoded as a client sees it after RFC line unfolding."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from icalendar import Calendar

from src.flow import execute
from src.schema import Request
from src.validation.solver import calendar


@pytest.mark.parametrize(
    ("case", "graph_dates"),
    [
        ("M1", ["2026-12-26", "2026-12-25", "2026-12-26"]),
        ("M3", ["2026-12-26", "2026-12-26"]),
    ],
)
def test_replayed_ics_has_per_segment_provenance(
    case: str, graph_dates: list[str]
) -> None:
    prompts = json.loads(Path("records/prompts.json").read_text())
    prompt = next(item["prompt"] for item in prompts if item["id"] == case)
    result, raw = execute("test", Request(prompt=prompt))
    assert raw and result.status == "success"
    events = Calendar.from_ical(raw).walk("VEVENT")
    for n, event in enumerate(events):
        text = str(event["DESCRIPTION"])
        assert "Rejeu" in text
        assert "Ville de Paris" in text and "ODbL" in text
        assert (
            "https://opendata.paris.fr/explore/dataset/que-faire-a-paris-/information/"
            in text
        )
        assert "https://opendatacommons.org/licenses/odbl/1-0/" in text
        assert "mise à jour du jeu le 2026-12-26" in text
        if n % 2:
            assert str(event["URL"]) == result.segments[n].url
            assert "Aucune réservation" in text
        else:
            assert f"graphe du {graph_dates[n // 2]}" in text
            assert "https://www.data.gouv.fr/datasets/bd-topo-r" in text
            assert "https://www.data.gouv.fr/pages/legal/licences/etalab-2-0" in text
            if n in (0, len(events) - 1):
                assert (
                    "https://www.data.gouv.fr/datasets/base-adresse-nationale" in text
                )
                assert "édition non renseignée" in text


def test_no_fabricated_edition_or_untrusted_metadata_in_live_export() -> None:
    plan = {
        "segments": [
            {
                "type": "trajet",
                "mode": "marche",
                "a": "Châtelet",
                "b": "1-0",
                "start": "2027-01-29T16:00:00+01:00",
                "end": "2027-01-29T16:15:00+01:00",
            }
        ]
    }
    raw = calendar(
        plan,
        datetime(2026, 12, 30, tzinfo=UTC),
        False,
        paris_modified=None,
        graph_versions={("Châtelet", "1-0"): "not-a-date\nUNTRUSTED"},
    )
    text = str(Calendar.from_ical(raw).walk("VEVENT")[0]["DESCRIPTION"])
    assert "Rejeu" not in text and "UNTRUSTED" not in text
    assert "2026-12-30" not in text and "2027-01-29" not in text
    assert "date du graphe non renseignée" in text
    assert "date de mise à jour non renseignée" in text
