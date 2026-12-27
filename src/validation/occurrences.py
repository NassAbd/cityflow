"""Reconcile local QFAP occurrence text with the machine-readable session.

Both fields belong to the same municipal row. A verified time here describes
internal consistency, never a separate check with an organiser or a ticketing API.
"""

import html
import re
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MONTHS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]
DAY = r"(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)"
DATE = rf"({DAY} \d{{1,2}} [a-zéû]+ \d{{4}})"
CLOCK = r"([0-2]?\d)h([0-5]\d) à ([0-2]?\d)h([0-5]\d)\b"
SINGLE = re.compile(rf"\ble {DATE} de {CLOCK}", re.IGNORECASE)
SPAN = re.compile(rf"\bdu {DATE} au {DATE} : (.*?)(?= (?:du|le) |$)", re.IGNORECASE)
RULE = re.compile(rf"({DAY}(?:, {DAY})*) de {CLOCK}", re.IGNORECASE)
OFFICIAL = re.compile(r"https://(?:www\.)?paris\.fr/evenements/[\w-]+-(\d+)/?")


def read_date(value: str) -> date:
    weekday, day, month, year = value.casefold().split()
    d = date(int(year), MONTHS.index(month) + 1, int(day))
    if DAYS[d.weekday()] != weekday:
        raise ValueError("jour de semaine incohérent")
    return d


def local_matches(dt: datetime) -> list[datetime]:
    """Reject missing and ambiguous wall times by round-trip through UTC."""
    wall = dt.replace(tzinfo=None)
    matches = []
    for fold in (0, 1):
        possible = wall.replace(tzinfo=PARIS, fold=fold)
        roundtrip = possible.astimezone(UTC).astimezone(PARIS)
        if roundtrip.replace(tzinfo=None) == wall and roundtrip.fold == fold:
            matches.append(possible)
    return matches


def label_status(
    text: str, start: datetime, end: datetime, listed: bool
) -> tuple[str, str, str]:
    if re.search(r"\b(?:annulée?s?|reportée?s?|sauf|exception)\b", text, re.IGNORECASE):
        return "Contradicted", text[:160], "exception ou annulation dans le libellé"
    if start.date() != end.date() or any(
        dt.second or dt.microsecond for dt in (start, end)
    ):
        return "Unknown", "", "granularité ou séance sur plusieurs jours"
    wanted = (start.hour, start.minute, end.hour, end.minute)
    found = []
    try:
        for m in SINGLE.finditer(text):
            if read_date(m[1]) == start.date():
                found.append((tuple(map(int, m.groups()[1:])), m[0]))
        if listed:
            for m in SPAN.finditer(text):
                a, b = read_date(m[1]), read_date(m[2])
                # Weekly schedules over long windows may hide breaks and holidays.
                if not a <= start.date() <= b or (b - a).days > 13:
                    continue
                for rule in RULE.finditer(m[3]):
                    if DAYS[start.weekday()] in rule[1].casefold().split(", "):
                        found.append((tuple(map(int, rule.groups()[1:])), m[0]))
    except ValueError:
        return "Contradicted", text[:160], "calendrier du libellé invalide"
    same_start = [(hours, text) for hours, text in found if hours[:2] == wanted[:2]]
    if any(hours != wanted for hours, _ in same_start):
        return (
            "Contradicted",
            " / ".join(text for _, text in same_start),
            "fin de séance contradictoire",
        )
    for hours, excerpt in found:
        if hours == wanted:
            return (
                "Verified",
                excerpt,
                "heure locale corroborée par le libellé de la fiche",
            )
    if found:
        return "Contradicted", found[0][1], "les heures du jour diffèrent"
    return "Unknown", text[:160], "aucune heure locale explicite et applicable"


def verify(row: dict, session: dict, checked_at: str) -> dict:
    """Check identity, venue, date, local clock and original UTC offset separately."""
    event_id = str(row.get("id") or "")
    official_url = str(row.get("url") or "")
    match = OFFICIAL.fullmatch(official_url)
    source = "Unknown"
    if official_url and event_id:
        source = "Verified" if match and match[1] == event_id else "Contradicted"
    values = {k: session.get(k) for k in ("raw_start", "raw_end")}
    venue = [str(row.get(k) or "").strip() for k in ("address_name", "address_street")]
    venue_status = "Verified" if all(venue) else "Unknown"
    listed = "sessions" in row
    entries = [
        s
        for s in row.get("sessions") or []
        if isinstance(s, dict) and all(s.get(k) == v for k, v in values.items())
    ]
    for s in [session, *entries]:
        if any(
            s.get(k) and s[k] != row.get(k)
            for k in ("address_name", "address_street", "address_zipcode")
        ):
            venue_status = "Contradicted"
        if s.get("id") is not None and str(s["id"]) != event_id:
            source = "Contradicted"
    if listed and not entries:
        source = "Contradicted"
    label = row.get("schedule_text") or row.get("date_description") or ""
    text = " ".join(html.unescape(re.sub(r"<[^>]*>", " ", str(label))).split())
    fields = {}

    def record(
        label: str, raw: object, normalized: object, status: str, excerpt: str
    ) -> None:
        fields[label] = {
            "raw": raw,
            "normalized": normalized,
            "status": status,
            "url": official_url if match else None,
            "excerpt": excerpt,
            "checked_at": checked_at,
        }

    record(
        "source",
        official_url,
        event_id if source == "Verified" else None,
        source,
        "QFAP " + event_id,
    )
    record(
        "venue",
        venue,
        venue if venue_status == "Verified" else None,
        venue_status,
        ", ".join(venue),
    )
    record("raw_offset", values, None, "Unknown", "")
    raw_excerpt = " / ".join(str(v) for v in values.values())

    def result(
        status: str, reason: str, excerpt: str = "", times: list[str] | None = None
    ) -> dict:
        record("local_time", values, times, status, excerpt)
        return {
            "status": status,
            "reason": reason,
            "start": times[0] if times else None,
            "end": times[1] if times else None,
            "fields": fields,
            "scope": "Paris Data — rapprochement intra-source occurrences / date_description",
        }

    try:
        s, e = (datetime.fromisoformat(str(v)) for v in values.values())
    except (ValueError, TypeError):
        return result("Unknown", "horodatage incomplet")
    candidates = [local_matches(x) for x in (s, e)]
    if not all(candidates):
        return result("Contradicted", "heure locale inexistante", raw_excerpt)
    if any(len(c) > 1 for c in candidates):
        return result(
            "Unknown", "heure locale ambiguë au changement d’heure", raw_excerpt
        )
    start, end = [c[0] for c in candidates]
    offsets = (
        "Verified"
        if all(
            dt.utcoffset() == local.utcoffset() for dt, local in [(s, start), (e, end)]
        )
        else "Contradicted"
    )
    if s.tzinfo is None or e.tzinfo is None:
        offsets = "Unknown"
    record(
        "raw_offset",
        values,
        [x.strftime("%z") for x in (start, end)],
        offsets,
        raw_excerpt,
    )
    if source != "Verified":
        return result(source, "source ou appartenance de la séance non établie")
    if venue_status != "Verified":
        return result(venue_status, "lieu non établi")
    if end.astimezone(UTC) <= start.astimezone(UTC):
        return result("Contradicted", "ordre des heures invalide", raw_excerpt)
    status, excerpt, reason = label_status(text, start, end, listed)
    times = [start.isoformat(), end.isoformat()] if status == "Verified" else None
    return result(status, reason, excerpt, times)
