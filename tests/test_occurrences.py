"""Synthetic clocks and conflicts. The final replay uses the public archive."""

from datetime import datetime

import pytest

from src.validation.occurrences import verify

STAMP = "2026-12-26T12:00:00+00:00"
SYNTHETIC = {
    "id": "90000000",
    "url": "https://www.paris.fr/evenements/fixture-90000000",
    "address_name": "Lieu fictif",
    "address_street": "Rue de la simulation",
    "schedule_text": "Le mercredi 20 janvier 2027 de 16h00 à 17h30",
}
SLOT = {
    "raw_start": "2027-01-20T16:00:00+02:00",
    "raw_end": "2027-01-20T17:30:00+02:00",
}


def test_inconsistent_offset_requires_evidence() -> None:
    result = verify(SYNTHETIC, SLOT, STAMP)
    assert result["status"] == "Verified"
    assert result["start"] == "2027-01-20T16:00:00+01:00"
    assert result["fields"]["raw_offset"]["status"] == "Contradicted"
    assert result["fields"]["local_time"]["excerpt"] == SYNTHETIC["schedule_text"]
    assert result["fields"]["local_time"]["raw"] == SLOT


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({"schedule_text": ""}, "Unknown"),
        ({"schedule_text": "Le mercredi 27 janvier 2027 de 16h00 à 17h30"}, "Unknown"),
        (
            {"schedule_text": "Le mercredi 20 janvier 2027 de 14h00 à 17h30"},
            "Contradicted",
        ),
        (
            {"schedule_text": "Le mardi 20 janvier 2027 de 16h00 à 17h30"},
            "Contradicted",
        ),
        ({"address_name": None}, "Unknown"),
        ({"url": "https://www.paris.fr/evenements/fixture-90000001"}, "Contradicted"),
        (
            {"url": "https://www.paris.fr.example.org/evenements/fixture-90000000"},
            "Contradicted",
        ),
        ({"sessions": []}, "Contradicted"),
        ({"sessions": [SLOT | {"address_name": "autre lieu"}]}, "Contradicted"),
        (
            {
                "schedule_text": "Du samedi 03 octobre 2026 au samedi 03 juillet 2027 : mercredi de 16h00 à 17h30"
            },
            "Unknown",
        ),
        (
            {"schedule_text": "Le mercredi 20 janvier 2027 de 16h00 à 17h30 annulé"},
            "Contradicted",
        ),
    ],
)
def test_unresolved_metadata(changes: dict, status: str) -> None:
    result = verify(SYNTHETIC | changes, SLOT, STAMP)
    assert result["status"] == status
    assert result["start"] is None and result["end"] is None


def test_recurrence_requires_exact_date_and_correct_day() -> None:
    text = "Du mardi 19 janvier 2027 au vendredi 22 janvier 2027 : mardi de 12h00 à 13h00 mercredi, vendredi de 16h00 à 17h30"
    assert (
        verify(SYNTHETIC | {"schedule_text": text, "sessions": [SLOT]}, SLOT, STAMP)[
            "status"
        ]
        == "Verified"
    )
    assert (
        verify(SYNTHETIC | {"schedule_text": text}, SLOT, STAMP)["status"] == "Unknown"
    )


@pytest.mark.parametrize(
    ("day", "label", "offset", "status"),
    [
        ("2027-03-28", "dimanche 28 mars 2027", "+01:00", "Contradicted"),
        ("2027-10-31", "dimanche 31 octobre 2027", "+02:00", "Unknown"),
        ("2027-07-14", "mercredi 14 juillet 2027", "+02:00", "Verified"),
    ],
)
def test_synthetic_dst_transition(
    day: str, label: str, offset: str, status: str
) -> None:
    slot = {
        "raw_start": day + "T02:15:00" + offset,
        "raw_end": day + "T02:45:00" + offset,
    }
    result = verify(
        SYNTHETIC | {"schedule_text": f"Le {label} de 02h15 à 02h45"}, slot, STAMP
    )
    assert result["status"] == status
    if status == "Verified":
        assert result["start"] == slot["raw_start"]
        assert datetime.fromisoformat(result["end"]) > datetime.fromisoformat(
            result["start"]
        )


def test_conflicting_end_does_not_confirm_a_session() -> None:
    labels = (
        SYNTHETIC["schedule_text"] + " Le mercredi 20 janvier 2027 de 16h00 à 18h00"
    )
    assert (
        verify(SYNTHETIC | {"schedule_text": labels}, SLOT, STAMP)["status"]
        == "Contradicted"
    )
