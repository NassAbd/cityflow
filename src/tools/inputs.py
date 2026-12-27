"""Pure candidate expansion and proof checks for a free, adult Paris walk."""

import re
from datetime import datetime

from src.agent.contracts import Draft
from src.tools.public import in_paris
from src.validation.occurrences import verify
from src.validation.solver import Activity

TAGS = {
    "culture": r"littérature|théâtre|danse|concert|cinéma|expo|spectacle|histoire|musique|art contemporain|poésie|conférence",
    "tech": r"numérique|programmation|robotique|intelligence artificielle|technologie|coding|informatique|fab.?lab",
    "atelier": "atelier",
    "exposition": "expo",
    "concert": "concert",
    "danse": "danse",
}
PARIS_POSTCODE = re.compile(r"750(0[1-9]|1[0-9]|20)|75116")
EXCLUDED = re.compile(
    r"\b(?:annul\w*|reporté\w*|complet|complète|en visio\w*|en ligne|à distance|webinaire|"
    r"distanciel|streaming|réservée?s? aux (?:enfants|mineurs)|sur invitation|"
    r"sur inscription|sur réservation|(?:inscription|réservation) obligatoire)\b",
    re.IGNORECASE,
)


def expand(rows: list[dict], req: Draft) -> dict[str, dict]:
    found = {}
    if req.day is None:
        return found
    for row in rows:
        event_id = str(row.get("id") or "")
        if not re.fullmatch(r"[0-9]{1,10}", event_id) or not PARIS_POSTCODE.fullmatch(
            str(row.get("address_zipcode") or "")
        ):
            continue
        description = f"{row.get('qfap_tags') or ''} {row.get('title') or ''}"
        goal = next(
            (g for g in req.goals if re.search(TAGS[g], description, re.IGNORECASE)),
            None,
        )
        if goal is None:
            continue
        seen = set()
        for index, slot in enumerate(row.get("sessions") or []):
            if not isinstance(slot, dict):
                continue
            start, end = str(slot.get("raw_start")), str(slot.get("raw_end"))
            if start[:10] != req.day.isoformat() or (start, end) in seen:
                continue
            seen.add((start, end))
            key = f"{event_id}-{index}"
            found[key] = {**row, "session": slot, "goal": goal}
    return found


def inspect(key: str, row: dict, checked: str) -> tuple[Activity | None, dict]:
    session = row.get("session") or {}
    proof = verify(row, session, checked)
    fields = proof["fields"]
    issues = []
    repairable = []
    if proof["status"] != "Verified":
        issues.append(proof["reason"])
        if proof["reason"] == "aucune heure locale explicite et applicable":
            repairable.append("local_time")

    def record(
        field: str,
        raw: object,
        normalized: object,
        *,
        conflict: bool = False,
        repair: bool = False,
    ) -> None:
        status = "Verified" if normalized is not None else "Unknown"
        if conflict:
            status = "Contradicted"
            proof["status"] = "Contradicted"
        if status != "Verified":
            issues.append(field)
            if repair and not conflict:
                repairable.append(field)
        fields[field] = {
            "raw": raw,
            "normalized": normalized,
            "status": status,
            "url": fields["source"]["url"],
            "excerpt": str(raw),
            "checked_at": checked,
        }

    title = row.get("title")
    if not isinstance(title, str) or not title.strip():
        record("title", None, None)
    elif EXCLUDED.search(title) or row.get("cancellation_signal"):
        record("title", title, None, conflict=True)
    else:
        record("title", title, title)

    point = row.get("lat_lon")
    inside = PARIS_POSTCODE.fullmatch(
        str(row.get("address_zipcode") or "")
    ) and in_paris(point)
    record("point", point, point if inside else None)
    audience = str(row.get("audience") or "")
    adults = bool(re.search(r"\b(?:tout public|adultes?)\b", audience, re.IGNORECASE))
    record("audience", audience, "adulte" if adults else None)

    category = row.get("price_type")
    terms = row.get("restriction") is not False
    web = row.get("web_proof")
    if web:
        proof["web_proof"] = web
    if row.get("web_conflict"):
        proof["status"] = "Contradicted"
        issues.append("contradiction web")
    free = category == "gratuit" or (not category and web and row.get("web_cents") == 0)
    record(
        "price_cents",
        category,
        0 if free and not terms else None,
        repair=not category and not terms,
    )
    access = row.get("access_type")
    admissible = access == "non" or (
        not access and web and row.get("web_access") is True
    )
    record(
        "access", access, "sans réservation" if admissible else None, repair=not access
    )
    if web and web.get("status") == "Verified":
        for field, web_field, used in (
            ("local_time", "schedule", "original_schedule_text" in row),
            ("price_cents", "price", not category and free),
            ("access", "access", not access and admissible),
        ):
            if used:
                fields[field].update(
                    excerpt=web["excerpts"][web_field],
                    checked_at=web["checked_at"],
                    via="paris.fr / Tavily Extract",
                )
                proof["scope"] = "Paris Data et fiche Paris.fr de la même occurrence"

    proof["repairable"] = repairable if len(issues) == len(repairable) else []
    if issues:
        if proof["status"] == "Verified":
            proof["status"] = "Unknown"
        proof["reason"] = ", ".join(issues)
        return None, proof
    return Activity(
        key,
        key,
        row["goal"],
        datetime.fromisoformat(proof["start"]),
        datetime.fromisoformat(proof["end"]),
        0,
        row["title"],
        row["url"],
        location=row["address_name"] + ", " + row["address_street"],
    ), proof
