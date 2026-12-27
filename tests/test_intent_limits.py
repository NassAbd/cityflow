"""Unsupported constraints must not disappear, even if the model accepts them."""

import json
from datetime import date
from unittest.mock import Mock

import pytest

from src.agent.intent import IntentError, extract

TODAY = date(2026, 12, 26)
WINDOW = "Le 23 janvier 2027 de 13 h à 20 h. "


@pytest.fixture
def service() -> Mock:
    model = Mock()
    answer = {
        "issue": "supported",
        "day": "2027-01-23",
        "start": "13:00",
        "end": "20:00",
        "goals": ["exposition"],
    }
    model.chat.return_value = {
        "choices": [{"message": {"content": json.dumps(answer)}}]
    }
    return model


@pytest.mark.parametrize(
    "activity",
    [
        "Une exposition, mais pas de concert.",
        "Une exposition sans concert.",
        "Je veux une sortie culturelle, aucun atelier.",
        "Pas d’exposition. Un concert.",
        "Une exposition. Évite les concerts.",
        "Une expo, ni danse ni atelier.",
        "Une expo. Je ne veux pas aller à un concert.",
        "Une sortie culturelle sauf les concerts.",
    ],
)
def test_exclusions_never_become_goals(service: Mock, activity: str) -> None:
    with pytest.raises(IntentError) as err:
        extract(WINDOW + activity, service, TODAY)
    assert err.value.status == "unsupported"
    service.chat.assert_not_called()


@pytest.mark.parametrize(
    "limit",
    [
        "Pas plus de 10 minutes à pied.",
        "Trajets de 15 minutes maximum chacun.",
        "Je dois marcher moins de 20 minutes en tout.",
        "Je veux marcher au moins 30 minutes.",
        "Au moins une heure de marche.",
        "15 min maximum par trajet.",
        "Au plus 2 km en tout.",
        "Je ne veux pas marcher.",
        "Maximum 800 mètres entre les activités.",
    ],
)
def test_walking_limits_cannot_be_activity_minima(service: Mock, limit: str) -> None:
    with pytest.raises(IntentError) as err:
        extract(WINDOW + "Une exposition. " + limit, service, TODAY)
    assert err.value.status == "unsupported"
    service.chat.assert_not_called()


@pytest.mark.parametrize(
    "duration",
    [
        "Exactement 30 minutes.",
        "Exactement 30minutes.",
        "Une heure maximum.",
        "45 minutes par activité.",
        "Au moins trente minutes.",
        "Au moins 1 h 75.",
        "Au moins une heure et demie.",
        "Au moins 30 minutes et au plus 45 minutes.",
        "Au moins 30 minutes en tout.",
    ],
)
def test_ambiguous_duration_requires_a_common_minimum(
    service: Mock, duration: str
) -> None:
    with pytest.raises(IntentError) as err:
        extract(WINDOW + "Une exposition. " + duration, service, TODAY)
    assert err.value.status == "clarification"
    service.chat.assert_not_called()


@pytest.mark.parametrize(
    ("activity", "minutes"),
    [
        ("Une expo sans réservation. Je me déplace à pied.", None),
        ("Pas de métro. Une expo. Au moins une demi-heure.", 30),
        ("Une exposition. Au moins une heure. Je marche uniquement.", 60),
        ("Une expo. Budget maximum de 10 €. Au moins 1 h 30.", 90),
        ("Une expo et un concert. Au moins 45 minutes par activité.", 45),
    ],
)
def test_independent_walk_and_activity_terms_still_work(
    service: Mock, activity: str, minutes: int | None
) -> None:
    req = extract(WINDOW + activity, service, TODAY)
    assert req.min_minutes == minutes
    assert req.modes == ["marche"]
    service.chat.assert_called_once()


def test_walk_mode_after_return_time_is_not_a_duration_limit(service: Mock) -> None:
    prompt = "Le 23 janvier 2027, une exposition de 13 h à 20 h à pied."
    assert extract(prompt, service, TODAY).min_minutes is None
