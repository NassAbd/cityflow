"""Small fixed-session enumeration. All fixtures and real inputs use the same checks."""

import hashlib
import itertools
import math
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from icalendar import Calendar, Event, Timezone

from src.agent.contracts import Draft as Intent

PARIS = ZoneInfo("Europe/Paris")
MARGIN = 5


@dataclass(frozen=True)
class Activity:
    id: str
    node: str
    goal: str
    start: datetime
    end: datetime
    cents: int | None
    title: str
    url: str
    admission: str = "libre"
    cancelled: bool = False
    location: str = ""


@dataclass(frozen=True)
class Leg:
    a: str
    b: str
    mode: str
    seconds: float
    cents: int | None


def at(req: Intent, clock) -> datetime:
    if req.day is None:
        raise ValueError("date manquante")
    return datetime.combine(req.day, clock, PARIS)


def solve(req: Intent, activities: list[Activity], legs: list[Leg]) -> dict:
    failures: Counter[str] = Counter()
    solutions = []
    sets = [[a for a in activities if a.goal == goal] for goal in req.goals]
    if any(not pool for pool in sets):
        return {"plan": None, "rejets": {"objectif sans candidat": 1}}
    for sequence in itertools.product(*sets):
        if len({a.id for a in sequence}) != len(sequence):
            continue
        nodes = [req.origin, *[a.node for a in sequence], req.destination]
        options = [
            [e for e in legs if (e.a, e.b) == (a, b) and e.mode in req.modes]
            for a, b in itertools.pairwise(nodes)
        ]
        if any(not pool for pool in options):
            failures["trajet réseau manquant"] += 1
            continue
        for trip in itertools.product(*options):
            current = at(req, req.start)
            cost = 0
            segments = []
            reason = ""
            for i, edge in enumerate(trip):
                if edge.cents is None or edge.seconds <= 0:
                    reason = "tarif ou durée du trajet inconnu"
                    break
                arrival = current + timedelta(
                    minutes=math.ceil(edge.seconds / 60) + MARGIN
                )
                cost += edge.cents
                segments.append(
                    {
                        "type": "trajet",
                        "mode": edge.mode,
                        "a": edge.a,
                        "b": edge.b,
                        "start": current.isoformat(),
                        "end": arrival.isoformat(),
                        "seconds_engine": edge.seconds,
                        "margin_min": MARGIN,
                        "cents": edge.cents,
                    }
                )
                current = arrival
                if i < len(sequence):
                    act = sequence[i]
                    if act.cancelled:
                        reason = "annulation"
                    elif act.admission != "libre":
                        reason = "conditions d’accès non satisfaites"
                    elif act.cents is None:
                        reason = "prix inconnu"
                    elif act.start < arrival or act.end <= act.start:
                        reason = "séance manquée ou chevauchement"
                    elif (act.end - act.start).total_seconds() < 60 * (
                        req.min_minutes or 0
                    ):
                        reason = "durée minimale"
                    if reason:
                        break
                    if act.cents != 0:
                        reason = "activité non gratuite"
                        break
                    cost += act.cents
                    segments.append(
                        {
                            "type": "activité",
                            "id": act.id,
                            "title": act.title,
                            "url": act.url,
                            "location": act.location,
                            "start": act.start.isoformat(),
                            "end": act.end.isoformat(),
                            "cents": act.cents,
                        }
                    )
                    current = act.end
            if not reason and (
                current > at(req, req.end)
                or (req.return_before and current == at(req, req.end))
            ):
                reason = "retour hors fenêtre"
            if not reason and req.max_eur is not None and cost > 100 * req.max_eur:
                reason = "budget dépassé"
            if reason:
                failures[reason] += 1
            else:
                travel = sum(e.seconds for e in trip)
                rank = (
                    current if "un retour tôt" in req.preferences else at(req, req.end),
                    cost,
                    travel,
                    tuple(a.id for a in sequence),
                )
                solutions.append(
                    (
                        rank,
                        {
                            "ids": [a.id for a in sequence],
                            "segments": segments,
                            "cost_cents": cost,
                            "return": current.isoformat(),
                        },
                    )
                )
    return {
        "plan": min(solutions, key=lambda pair: pair[0])[1] if solutions else None,
        "solutions": len(solutions),
        "rejets": dict(failures),
    }


def _edition(value: str | None) -> str | None:
    """Keep only source dates. The export timestamp is unrelated to data editions."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value).date().isoformat()
    except ValueError:
        return None


def _description(
    segment: dict,
    replay: bool,
    paris_modified: str | None,
    graph_versions: dict[tuple[str, str], str | None],
) -> str:
    # Calendar clients may export a single event separately. Keep its credits intact.
    lines = ["Rejeu de données archivées."] if replay else []
    walking = segment["type"] == "trajet"
    lines.append(
        "Durée de marche arrondie à la minute supérieure, avec cinq minutes de marge."
        if walking
        else "Séance annoncée sous réserve de capacité. Aucune réservation effectuée."
    )
    updated = _edition(paris_modified)
    lines.extend(
        [
            "",
            "Ville de Paris · Que faire à Paris ? · "
            + (
                f"mise à jour du jeu le {updated}"
                if updated
                else "date de mise à jour non renseignée"
            ),
            "https://opendata.paris.fr/explore/dataset/que-faire-a-paris-/information/",
            "ODbL 1.0 · https://opendatacommons.org/licenses/odbl/1-0/",
        ]
    )
    if walking:
        route = (segment["a"], segment["b"])
        graph = _edition(graph_versions.get(route))
        lines.extend(
            [
                "",
                "IGN Géoplateforme · BD TOPO® · "
                + (f"graphe du {graph}" if graph else "date du graphe non renseignée"),
                "https://www.data.gouv.fr/datasets/bd-topo-r",
            ]
        )
        if "Châtelet" in route:
            lines.extend(
                [
                    "Base Adresse Nationale via IGN · édition non renseignée",
                    "https://www.data.gouv.fr/datasets/base-adresse-nationale",
                ]
            )
        lines.append(
            "Licence Ouverte 2.0 · https://www.data.gouv.fr/pages/legal/licences/etalab-2-0"
        )
    return "\n".join(lines)


def calendar(
    plan: dict,
    stamp: datetime,
    replay: bool,
    *,
    paris_modified: str | None = None,
    graph_versions: dict[tuple[str, str], str | None] | None = None,
) -> bytes:
    cal = Calendar()
    cal.add("prodid", "-//CityFlow//Paris//FR")
    cal.add("version", "2.0")
    cal.add_component(
        Timezone.from_tzinfo(
            PARIS,
            first_date=datetime.fromisoformat(plan["segments"][0]["start"]).date()
            - timedelta(days=365),
            last_date=datetime.fromisoformat(plan["segments"][-1]["end"]).date()
            + timedelta(days=365),
        )
    )
    venues = {
        s["id"]: s["location"]
        for s in plan["segments"]
        if s["type"] == "activité" and s.get("location")
    }
    for s in plan["segments"]:
        ev = Event()
        key = s.get("id") or f"{s['mode']}:{s['a']}:{s['b']}"
        uid = (
            hashlib.sha256((key + s["start"]).encode()).hexdigest()[:24]
            + "@cityflow.invalid"
        )
        ev.add("uid", uid)
        ev.add("dtstamp", stamp)
        ev.add(
            "summary",
            s["title"]
            if s["type"] == "activité"
            else f"{s['mode'].capitalize()} vers {venues.get(s['b'], s['b'])} (marge incluse)",
        )
        for k, field in [("dtstart", "start"), ("dtend", "end")]:
            ev.add(k, datetime.fromisoformat(s[field]).astimezone(PARIS))
        ev.add(
            "description", _description(s, replay, paris_modified, graph_versions or {})
        )
        if s.get("location"):
            ev.add("location", s["location"])
        if s.get("url"):
            ev.add("url", s["url"])
        cal.add_component(ev)
    raw = cal.to_ical()
    parsed = Calendar.from_ical(raw)
    events = parsed.walk("VEVENT")
    if not len({str(e["UID"]) for e in events}) == len(events) == len(plan["segments"]):
        raise ValueError("nombre de séances ou identifiants invalides")
    for ev, s in zip(events, plan["segments"], strict=True):
        for key in ("start", "end"):
            name = "dt" + key
            if str(ev[name].params["TZID"]) != "Europe/Paris" or ev.decoded(
                name
            ) != datetime.fromisoformat(s[key]):
                raise ValueError("date de calendrier")
    return raw
