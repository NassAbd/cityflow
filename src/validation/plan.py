"""Independent audit of all segments immediately before release."""

from datetime import datetime, timedelta
from math import ceil

from src.agent.contracts import Draft
from src.validation.solver import MARGIN, Activity, Leg, at


def validate(
    req: Draft, plan: dict, activities: list[Activity], legs: list[Leg], statuses: dict
) -> None:
    ids = plan["ids"]
    if (
        not req.complete()
        or len(ids) not in (1, 2)
        or req.origin != "Châtelet"
        or req.destination != "Châtelet"
        or req.origin is None
        or req.destination is None
        or len(ids) != len(req.goals)
        or len(set(ids)) != len(ids)
        or len(plan["segments"]) != 2 * len(ids) + 1
    ):
        raise ValueError("objectifs incomplets")
    current = at(req, req.start)
    cost = 0
    places = [req.origin, *ids, req.destination]
    by_id = {a.id: a for a in activities}
    edges = {(l.a, l.b): l for l in legs}
    for i, part in enumerate(plan["segments"]):
        j = i // 2
        a, b = (
            datetime.fromisoformat(part["start"]),
            datetime.fromisoformat(part["end"]),
        )
        if a < current or a >= b or a.date() != req.day:
            raise ValueError("temps")
        if i % 2 == 0:
            leg = edges[(places[j], places[j + 1])]
            if (
                (
                    part["type"],
                    part["mode"],
                    part["a"],
                    part["b"],
                    part["seconds_engine"],
                    part["margin_min"],
                    part["cents"],
                )
                != ("trajet", "marche", leg.a, leg.b, leg.seconds, MARGIN, 0)
                or leg.mode != "marche"
                or leg.cents != 0
                or leg.seconds <= 0
                or b - a != timedelta(minutes=ceil(leg.seconds / 60) + MARGIN)
            ):
                raise ValueError("trajet")
        else:
            act = by_id[ids[j]]
            if (
                statuses.get(act.id) != "Verified"
                or act.cancelled
                or act.admission != "libre"
                or act.cents is None
                or act.cents != 0
                or act.goal != req.goals[j]
            ):
                raise ValueError("preuve")
            if (
                part["type"],
                part["id"],
                part["url"],
                part["title"],
                part["location"],
                a,
                b,
                part["cents"],
            ) != (
                "activité",
                act.id,
                act.url,
                act.title,
                act.location,
                act.start,
                act.end,
                act.cents,
            ) or b - a < timedelta(minutes=req.min_minutes or 0):
                raise ValueError("séance")
        cost += part["cents"]
        current = b
    if (
        cost != 0
        or current > at(req, req.end)
        or (req.return_before and current == at(req, req.end))
        or current.isoformat() != plan["return"]
        or cost != plan["cost_cents"]
        or (req.max_eur is not None and cost > 100 * req.max_eur)
    ):
        raise ValueError("échéance ou coût")
