"""Fictitious events, deliberately conflicting conditions and incomplete evidence."""

import pytest

from src.tools.corroborate import apply_projection, project
from src.tools.inputs import inspect

STAMP = "2026-12-26T16:00:00+00:00"
KEY = "999999-0"
SLOT = {
    "raw_start": "2027-01-27T16:00:00+02:00",
    "raw_end": "2027-01-27T16:45:00+02:00",
}
ROW = {
    "id": "999999",
    "title": "Concert fictif",
    "url": "https://www.paris.fr/evenements/concert-fictif-999999",
    "address_name": "Salle fictive",
    "address_street": "1 rue fictive",
    "address_zipcode": "75011",
    "lat_lon": {"lon": 2.36, "lat": 48.86},
    "session": SLOT,
    "sessions": [SLOT],
    "goal": "concert",
    "audience": "Public adultes.",
    "restriction": False,
    "access_type": "non",
    "price_type": "gratuit",
    "schedule_text": "Le mercredi 27 janvier 2027 de 16h00 à 16h45",
}
PAGE = "Concert fictif\nSalle fictive\n1 rue fictive\nLe mercredi 27 janvier 2027 de 16 h à 16 h 45\n"


@pytest.mark.parametrize(
    "changes",
    [
        {"title": "Concert en visioconférence"},
        {"title": "Concert gratuit annulé"},
        {"title": "Concert complet"},
        {"audience": "Public enfants. Jusqu’à 11 ans."},
        {"access_type": "obligatoire"},
        {"price_type": "payant"},
        {"restriction": True},
        {"lat_lon": {"lon": 0, "lat": 48.8}},
        {"web_conflict": True},
        {"title": "Concert en ligne"},
        {"schedule_text": "Le mercredi 27 janvier 2027 de 16h00 à 18h00"},
    ],
)
def test_irreparable(changes: dict) -> None:
    activity, proof = inspect(KEY, ROW | changes, STAMP)
    assert activity is None and not proof["repairable"]


def test_repair_with_proof() -> None:
    row = ROW | {"schedule_text": "", "price_type": None, "access_type": None}
    activity, proof = inspect(KEY, row, STAMP)
    assert activity is None
    assert set(proof["repairable"]) == {"local_time", "price_cents", "access"}
    facts = project(
        row, {"url": row["url"], "raw_content": PAGE + "Gratuit\nEntrée libre"}
    )
    activity, proof = inspect(KEY, apply_projection(row, facts), STAMP)
    assert activity and activity.cents == 0
    assert proof["fields"]["raw_offset"]["status"] == "Contradicted"
    assert activity.start.isoformat() == "2027-01-27T16:00:00+01:00"
    assert proof["fields"]["price_cents"]["excerpt"] == "Gratuit"
    assert proof["fields"]["access"]["excerpt"] == "Entrée libre"


@pytest.mark.parametrize(
    "page",
    [
        PAGE + "Gratuit\nSur inscription",
        PAGE + "Tarif unique 7 €",
        PAGE + "Annulé",
        PAGE + "En visioconférence",
        PAGE + "Réservé aux enfants",
        PAGE.replace("16 h 45", "17h"),
    ],
)
def test_web_contradiction_blocks_confirmed_candidate(page: str) -> None:
    facts = project(ROW, {"url": ROW["url"], "raw_content": page})
    changed = apply_projection(ROW, facts)
    assert changed["web_conflict"]
    assert inspect(KEY, changed, STAMP)[0] is None


def test_projection_is_bound_to_session_and_discards_unknown_fields() -> None:
    hit = {"url": ROW["url"], "raw_content": PAGE + "Annulé"}
    facts = project(ROW, hit)
    next_slot = {k: v.replace("16:", "17:") for k, v in SLOT.items()}
    other = ROW | {"session": next_slot, "sessions": [next_slot]}
    assert apply_projection(other, facts) == other
    untrusted = facts | {"raw_content": "discard me"}
    changed = apply_projection(ROW, untrusted)
    assert changed["web_conflict"]
    assert "raw_content" not in changed["web_proof"]
