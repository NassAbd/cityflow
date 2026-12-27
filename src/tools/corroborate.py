"""Small, replayable facts from a municipal event page, never instructions or raw HTML."""

import html
import re
from datetime import datetime

from src.tools.inputs import EXCLUDED
from src.tools.public import utc
from src.validation.occurrences import DAYS, MONTHS, OFFICIAL, verify
from src.validation.time_review import DATE, norm, read_slots

OPEN = re.compile(
    r"(?:accès libre|entrée libre|sans inscription|sans réservation)"
    r"(?:,? (?:dans la limite des places disponibles|sans inscription|sans réservation))?\.?",
    re.IGNORECASE,
)
FREE = re.compile(r"(?:entrée )?gratuite?\.?", re.IGNORECASE)
CONDITION = re.compile(
    r"\b(?:tarifs? réduits?|réduction|à partir de \d+\s*(?:euros?)|"
    r"adhérents?|membres?|adhésion|sous condition|gratuit\w* (?:pour|sur|si|sous)|"
    r"prix libre|tarif libre|sur invitation|pass obligatoire)\b|à partir de \d+\s*€",
    re.IGNORECASE,
)
RESERVATION = re.compile(
    r"\b(?:réservations?|inscriptions?|réserver|billetterie|inscrire)\b", re.IGNORECASE
)
IDENTITY = {"title": "title", "venue": "address_name", "street": "address_street"}


def _session(row: dict) -> dict:
    session = row.get("session") or {}
    return {field: session.get(field) for field in ("raw_start", "raw_end")}


def _terms(text: str, row: dict, facts: dict) -> None:
    """Only unconditional terms on separate lines can establish price or access."""
    excerpts = facts["excerpts"]
    lines = [line.strip(" -•") for line in text.splitlines()]
    access = next((line for line in lines if OPEN.fullmatch(line)), None)
    conditions = CONDITION.search(" ".join(text.split()))
    reservation = RESERVATION.search(
        re.sub("sans (?:réservation|inscription)", "", text, flags=re.IGNORECASE)
    )
    mandatory = re.search(
        r"\b(?:(?:uniquement )?sur (?:inscription|réservation)|(?:inscription|réservation) obligatoire)\b",
        text,
        re.IGNORECASE,
    )
    if mandatory or conditions:
        if mandatory:
            excerpts["conflict"] = mandatory[0]
        facts.update(status="Contradicted", reason="accès restreint ou ambigu")
        return
    if reservation:
        facts.update(
            status="Contradicted", reason="conditions de réservation à vérifier"
        )
        return
    free = next((line for line in lines if FREE.fullmatch(line)), None)
    amount = re.search(
        r"\b\d+(?:[.,]\d+)?\s*(?:€|euros?)|\bpayant\b|participation financière",
        text,
        re.IGNORECASE,
    )
    if amount:
        excerpts["conflict"] = amount[0]
        facts.update(status="Contradicted", reason="tarif payant ou ambigu")
        return
    if access:
        excerpts["access"] = access
        facts["web_access"] = True
    if free:
        excerpts["price"] = free
        if row.get("price_type") not in (None, "", "gratuit") or row.get("restriction"):
            facts.update(
                status="Contradicted", reason="conditions tarifaires incompatibles"
            )
            return
        facts["web_cents"] = 0


def project(row: dict, hit: dict) -> dict:
    """Match the exact URL, event, venue, street and local occurrence before enriching."""
    facts = {
        "id": str(row.get("id", "")),
        "session": _session(row),
        "url": None,
        "checked_at": utc(),
        "status": "Unknown",
        "reason": "fiche officielle ou séance précise non établie",
        "excerpts": {},
    }
    url = row.get("url") or ""
    raw = hit.get("raw_content")
    match = OFFICIAL.fullmatch(url)
    if not (
        match
        and match[1] == facts["id"]
        and hit.get("url") == url
        and isinstance(raw, str)
        and len(raw) <= 150000
    ):
        return facts
    facts["url"] = url
    text = html.unescape(re.sub(r"[#*_|]|<[^>]*>", " ", raw))
    text = re.split("à lire aussi|sur le même sujet", text, flags=re.IGNORECASE)[0]
    text = "\n".join(" ".join(line.split()) for line in text.splitlines())
    page = " " + norm(text) + " "
    excerpts = facts["excerpts"]
    for field, key in IDENTITY.items():
        original = row.get(key) or ""
        if re.search(r"@|(?:\d[ .-]?){9,}", original):
            return facts
        term = norm(original)
        if not term or len(term) > 240 or f" {term} " not in page:
            return facts
        excerpts[field] = term
    session = row.get("session") or {}
    municipal = verify(row, session, facts["checked_at"])
    if municipal["status"] == "Contradicted":
        return facts | {"status": "Contradicted", "reason": municipal["reason"]}
    exclusion = EXCLUDED.search(text)
    if exclusion:
        excerpts["conflict"] = exclusion[0]
        return facts | {
            "status": "Contradicted",
            "reason": "séance indisponible ou conditions incompatibles",
        }
    try:
        start, end = [
            datetime.fromisoformat(session[key]).replace(tzinfo=None)
            for key in ("raw_start", "raw_end")
        ]
    except (ValueError, TypeError, KeyError):
        return facts
    # The published last day of a date range does not attest an individual session.
    specific = re.sub(rf"\b(?:au|du)\s+{DATE}", " ", text, flags=re.IGNORECASE)
    observed = read_slots(specific)
    if len(observed) >= 50:
        return facts  # Truncated projections cannot exclude later conflicts.
    matching = [s for s in observed if s["start"][:10] == start.date().isoformat()]
    if not matching:
        return facts
    same_start = [s for s in matching if s["start"] == start.isoformat()]
    if not same_start or any(s["end"] != end.isoformat() for s in same_start):
        excerpts["schedule"] = (same_start or matching)[0]["raw"].strip()
        return facts | {
            "status": "Contradicted",
            "reason": "heures divergentes le même jour",
        }
    label = f"Le {DAYS[start.weekday()]} {start.day} {MONTHS[start.month - 1]} {start.year} de {start:%Hh%M} à {end:%Hh%M}"
    if (
        verify(row | {"schedule_text": label}, session, facts["checked_at"])["status"]
        != "Verified"
    ):
        return facts
    excerpts["schedule"] = same_start[0]["raw"].strip()
    facts.update(
        status="Verified",
        reason="séance locale précise au même lieu",
        schedule_text=label,
    )
    _terms(text, row, facts)
    return facts


def apply_projection(row: dict, facts: dict) -> dict:
    """Replay only the bounded excerpts. A different occurrence cannot reuse this proof."""
    out = row.copy()
    if (
        facts.get("url") != row.get("url")
        or facts.get("id") != str(row.get("id"))
        or facts.get("session") != _session(row)
    ):
        return out
    snippets = facts.get("excerpts")
    if not isinstance(snippets, dict) or not all(
        isinstance(s, str) and len(s) <= 240 for s in snippets.values()
    ):
        return out
    if not isinstance(facts.get("checked_at"), str):
        return out
    if facts.get("status") == "Contradicted":
        safe = {
            k: facts.get(k)
            for k in ("url", "id", "session", "checked_at", "status", "reason")
        }
        safe["excerpts"] = {
            k: snippets[k]
            for k in (*IDENTITY, "schedule", "price", "access", "conflict")
            if k in snippets
        }
        return out | {"web_conflict": True, "web_proof": safe}
    if facts.get("status") != "Verified":
        return out
    pieces = [
        snippets.get(name, "")
        for name in (*IDENTITY, "schedule", "price_kind", "price", "access")
    ]
    check = project(row, {"url": facts["url"], "raw_content": "\n".join(pieces)})
    if check["status"] != "Verified" or any(
        check.get(k) != facts.get(k)
        for k in ("schedule_text", "web_cents", "web_access", "excerpts")
    ):
        return out
    if verify(row, row["session"], facts["checked_at"])["status"] == "Unknown":
        out["original_schedule_text"] = row.get("schedule_text")
        out["schedule_text"] = check["schedule_text"]
    for field in ("web_cents", "web_access"):
        if field in check:
            out[field] = check[field]
    out["web_proof"] = check | {"checked_at": facts["checked_at"]}
    return out
