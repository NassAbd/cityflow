"""A synthetic boundary case. Arrival exactly at the deadline."""

from copy import deepcopy
from datetime import date, time

import pytest

from src.agent.contracts import Draft
from src.validation.plan import validate
from src.validation.solver import Activity, Leg, at, solve


def test_strict_deadline_and_independent_veto():
    req = Draft(
        day=date(2027, 1, 1),
        start=time(9),
        end=time(12),
        origin="Châtelet",
        destination="Châtelet",
        goals=["culture"],
        modes=["marche"],
        preferences=[],
        min_minutes=None,
        max_eur=0,
        timezone="Europe/Paris",
    )
    pool = [
        Activity(
            "1",
            "1",
            "culture",
            at(req, time(10)),
            at(req, time(11, 54)),
            0,
            "Synthetic",
            "https://example.invalid",
        )
    ]
    legs = [
        Leg("Châtelet", "1", "marche", 60, 0),
        Leg("1", "Châtelet", "marche", 60, 0),
    ]
    plan = solve(req, pool, legs)["plan"]
    validate(req, plan, pool, legs, {"1": "Verified"})
    strict = req.model_copy(update={"return_before": True})
    assert not solve(strict, pool, legs)["plan"]
    with pytest.raises(ValueError):
        validate(strict, plan, pool, legs, {"1": "Verified"})
    for field, value in (
        ("cents", 1),
        ("url", "https://changed.invalid"),
        ("title", "Injected"),
    ):
        modified = deepcopy(plan)
        modified["segments"][1][field] = value
        with pytest.raises(ValueError):
            validate(req, modified, pool, legs, {"1": "Verified"})
