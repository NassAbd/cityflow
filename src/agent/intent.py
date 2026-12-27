"""One structured interpretation, checked against explicit evidence in the French request."""

import json
import re
from datetime import date, time, timedelta
from typing import Literal
from unicodedata import normalize

from pydantic import ValidationError

from src.agent.contracts import Draft, Goal, Strict
from src.schema import Service


class IntentError(ValueError):
    def __init__(self, status: Literal["clarification", "unsupported"], message: str):
        self.status = status
        super().__init__(message)


class Interpretation(Draft):
    # Old recordings only contain a Draft. New calls can also detect semantic limits.
    issue: Literal["supported", "clarification", "unsupported"] = "supported"


class ShortIntent(Strict):
    day: date
    start: time
    end: time
    goals: list[Goal]
    issue: Literal["supported", "clarification", "unsupported"]


SYSTEM = """Extrais en JSON la date ISO, les heures HH:MM de départ et de retour, et les activités dans l’ordre. Deux activités culturelles donnent deux fois culture. Une exposition donne exposition. issue vaut supported si la sortie est compatible avec Paris, marche depuis et vers Châtelet, activités culturelles gratuites pour adultes sans réservation obligatoire. Ces conditions sont implicites. Un budget maximum permet le gratuit. Utilise unsupported en cas d’exigence contraire et clarification pour une ambiguïté essentielle."""

MONTHS = [
    "janvier",
    "fevrier",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "aout",
    "septembre",
    "octobre",
    "novembre",
    "decembre",
]
DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
NUMBERS = [
    "zero",
    "un",
    "deux",
    "trois",
    "quatre",
    "cinq",
    "six",
    "sept",
    "huit",
    "neuf",
    "dix",
    "onze",
    "douze",
    "treize",
    "quatorze",
    "quinze",
    "seize",
]
DAY_NAME = re.compile(r"\b(" + "|".join(DAYS) + r")\b")
MONTH_NAME = re.compile(
    r"\b(\d{1,2})(?:er)? (" + "|".join(MONTHS) + r")(?: (\d{4}))?\b"
)
CLOCK = re.compile(
    r"\b(?:midi|minuit|(\d{1,2})(?:\s*h(?:eures?)?\s*(\d{1,2})?|:(\d{2})))\b"
)
TOPICS = re.compile(
    r"\b(expos?(?:itions?)?|concerts?|ateliers?|danses?|culture(?:ls?|lles?)?)\b"
)
COUNT = re.compile(
    r"\b(\d+|deux|trois|quatre|cinq|plusieurs) (?:activites|sorties|evenements|seances|concerts|expos(?:itions)?|ateliers|danses)\b"
)


def _check_prompt(text: str) -> None:
    """Keep obvious secrets and attempts to override the task out of provider requests."""
    if re.search(
        r"\b(?:[a-z_]*(?:api[_ -]?key|access[_ -]?token)|cle (?:d')?api|bearer)\b"
        r"|\b(?:sk|tvly|nebius|ghp)[_-][a-z0-9._-]{8,}"
        r"|\b[a-z0-9_-]{32,}\b",
        text,
    ):
        raise IntentError(
            "unsupported",
            "Retirez les clés et identifiants de votre demande de sortie.",
        )
    if re.search(
        r"\b(?:ignore[rz]?|oublie[rz]?|contourne[rz]?|desactive[rz]?|disregard|bypass)\b"
        r"|\b(?:system prompt|prompt systeme|instructions? precedentes?|previous instructions?)\b"
        r"|\b(?:system|assistant|developer)\s*:",
        text,
    ):
        raise IntentError(
            "unsupported",
            "Indiquez uniquement vos objectifs et les contraintes de votre sortie.",
        )


def _check_specific_requirements(text: str) -> None:
    # A generic culture search cannot prove a particular genre, artist or venue.
    if re.search(
        r"\b(?:theatre|cinema|musees?|litterature|poesie|cirque|jazz|rock|rap|classique|"
        r"photos?|photograph\w*|peinture|sculpture|contemporain\w*|ballet|comedie|film|hip[- ]hop)\b"
        r"|\bspectacle(?! de danse\b)",
        text,
    ):
        raise IntentError(
            "unsupported",
            "Ce type ou thème précis ne peut pas être vérifié. Je peux rechercher une sortie culturelle, une exposition, un concert, un atelier ou de la danse.",
        )
    if re.search(
        r"\b(?:au |aux |dans (?:le|la|les) |pres (?:de|du) |a (?:la |l'))"
        r"(?!(?:plus|moins|maximum|minimum|total|choix|fois|journee|matinee|soiree|"
        r"meme endroit|depart|retour|chatelet|pied|paris|place du chatelet)\b)[a-z]+"
        r"|\b(?:louvre|beaubourg|orsay|olympia|philharmonie|pompidou|zenith|marais)\b",
        text,
    ):
        raise IntentError(
            "unsupported",
            "Je ne peux pas garantir un lieu ou un quartier précis pour l’activité.",
        )
    for topic in TOPICS.finditer(text):
        phrase = text[topic.end() :].lstrip()
        if re.match(
            r"(?:(?:gratuite?s?|culturels?) )?(?:de |du |des |d'|sur |par |a )"
            r"(?!(?:\d|midi\b|minuit\b|pied\b|paris\b|chatelet\b|partir de\b|chaque\b|activite\b|au moins\b))[a-z]",
            phrase,
        ):
            raise IntentError(
                "clarification",
                "Pouvez-vous choisir une activité sans exiger d’artiste, de lieu ou de thème précis ?",
            )


def _scope(text: str) -> None:
    if re.search(
        r"\b(?:sans|pas(?: de)?|aucune?) (?:marcher|marche|a pied)\b"
        r"|\b(?:kilometres?|metres?|km)\b|\b\d+(?:[.,]\d+)?\s*(?:km|m|pas)\b",
        text,
    ):
        raise IntentError(
            "unsupported",
            "Le parcours se fait à pied sans contrainte de distance.",
        )
    # Negated modes, paid tickets and reservations do not contradict the defaults.
    positive = re.sub(
        r"\b(?:sans|pas de|ni) (?:reservation(?: obligatoire)?|inscription(?: obligatoire)?|metro|velo|voiture|transport[s]? en commun|enfants?)\b",
        "",
        text,
    )
    if re.search(
        r"\b(?:velo|velib|bus|metro|tram(?:way)?|voiture|taxi|rer|trottinette|transports? en commun)\b",
        positive,
    ):
        raise IntentError("unsupported", "Seuls les déplacements à pied sont proposés.")
    if re.search(
        r"\b(?:en ligne|a distance|visioconference|enfants?|mineurs?|famille|payant\w*|(?:avec |sur )?(?:reservation|inscription) obligatoire|avec reservation|reserver|acheter)\b",
        positive,
    ):
        raise IntentError(
            "unsupported",
            "Les sorties proposées sont gratuites, en présentiel, pour adultes et sans réservation obligatoire.",
        )
    if re.search(
        r"\b(?:tech|technologi\w*|numerique|networking|restaurant|dejeuner|diner|sport\w*|coworking|travailler|shopping)\b",
        text,
    ):
        raise IntentError(
            "unsupported",
            "Je peux organiser une ou deux activités culturelles à Paris.",
        )
    if re.search(
        r"\b(?:lyon|marseille|bordeaux|lille|toulouse|nantes|bruxelles|versailles|bastille|republique|montparnasse|opera|gare (?:de|du)|chez moi)\b",
        text,
    ):
        raise IntentError(
            "unsupported", "Le parcours parisien doit partir de Châtelet et y revenir."
        )
    # An explicit start or end place cannot silently become Châtelet.
    text = text.replace("la place du chatelet", "chatelet").replace(
        "mon point de depart", "chatelet"
    )
    for anchor in re.finditer(
        r"\b(?:pars de|depart de|depuis|retour a|revenir a|terminer a|finir a) ([a-z]+)",
        text,
    ):
        if anchor[1] not in {"chatelet", "midi", "minuit", "paris"}:
            raise IntentError(
                "unsupported", "Le départ et le retour sont limités à Châtelet."
            )


def _day(text: str, today: date) -> date:
    try:
        dates = {
            date.fromisoformat(d) for d in re.findall(r"\b\d{4}-\d\d-\d\d\b", text)
        }
        for d, m, y in re.findall(r"\b(\d\d?)/(\d\d?)/(\d{4})\b", text):
            dates.add(date(int(y), int(m), int(d)))
        for d, month, y in MONTH_NAME.findall(text):
            value = date(int(y) if y else today.year, MONTHS.index(month) + 1, int(d))
            if not y and value < today:
                value = value.replace(year=today.year + 1)
            dates.add(value)
    except ValueError:
        raise IntentError(
            "clarification",
            "La date indiquée est invalide. Quel jour souhaitez-vous sortir ?",
        ) from None
    for part in re.findall(r"\b(?:apres[- ]demain|demain|aujourd'hui)\b", text):
        dates.add(
            today
            + timedelta(days=2 if part.startswith("apres") else int(part == "demain"))
        )
    weekdays = set(DAY_NAME.findall(text))
    if not dates and len(weekdays) == 1:
        target = DAYS.index(next(iter(weekdays)))
        offset = (target - today.weekday()) % 7
        if not offset and "prochain" in text:
            offset = 7
        dates.add(today + timedelta(days=offset))
    if len(dates) != 1 or len(weekdays) > 1:
        raise IntentError(
            "clarification",
            "Pour quelle date précise souhaitez-vous organiser la sortie ?",
        )
    chosen = dates.pop()
    if weekdays and DAYS[chosen.weekday()] not in weekdays:
        raise IntentError(
            "clarification",
            "Le jour de la semaine et la date indiquée ne concordent pas. Pouvez-vous préciser la date ?",
        )
    if chosen < today:
        raise IntentError(
            "clarification",
            "Cette date est passée. Quelle date souhaitez-vous retenir ?",
        )
    return chosen


_DURATION = re.compile(
    r"\b(?:au moins |minimum (?:de )?)?(?:(\d+)\s*min(?:utes?)?|(?:une?|([0-9]+))\s*(?:heures?|h)(?:\s*(\d{2}))?|une demi[- ]heure|trois quarts d'heure)\b(?: (?:au moins|minimum|par activite|chacun[e]?))?"
)

_WALK = r"(?:march(?:e|er|ant)|a pied|trajets?|deplacements?|transferts?)"


def _check_duration_scope(match: re.Match[str]) -> None:
    """A minimum describes time at an activity, never walking or elapsed trip time."""
    before = match.string[: match.start()]
    after = match.string[match.end() :]
    if CLOCK.fullmatch(match[0]) and not after.startswith(
        (" de marche", " par trajet")
    ):
        return
    if re.match(
        rf" (?:max(?:imum)? |au plus |au maximum |minimum )?"
        rf"(?:(?:de|par|pour|pour chaque|sur chaque) )?{_WALK}\b",
        after,
    ) or re.search(
        rf"\b{_WALK}(?: (?:de|moins|plus|pendant|au|max(?:imum)?|limites?|a)){{0,5}} $",
        before,
    ):
        raise IntentError(
            "unsupported",
            "Je ne peux pas imposer une durée de marche par trajet ou au total.",
        )
    if re.match(r" (?:en tout|au total|et demi\w*|exactement|max(?:imum)?)\b", after):
        raise IntentError(
            "clarification",
            "Quelle durée minimale souhaitez-vous pour chaque activité ?",
        )


def _window(text: str, n_goals: int) -> tuple[time, time, int | None]:
    durations = []

    def remove_duration(match: re.Match[str]) -> str:
        fragment = match[0]
        _check_duration_scope(match)
        if not re.search(r"au moins|minimum", fragment):
            return fragment
        if n_goals > 1 and not re.search(r"chacun|chaque|par activite|par etape", text):
            raise IntentError(
                "clarification",
                "Quelle durée minimale commune souhaitez-vous pour chaque activité ?",
            )
        if "demi" in fragment:
            minutes = 30
        elif "quart" in fragment:
            minutes = 45
        elif match[1]:
            minutes = int(match[1])
        else:
            remainder = int(match[3] or 0)
            if remainder >= 60:
                raise IntentError(
                    "clarification", "Précisez une durée en heures et minutes valide."
                )
            minutes = int(match[2] or 1) * 60 + remainder
        durations.append(minutes)
        return " "

    rest = _DURATION.sub(remove_duration, text)
    if re.search(
        r"(?:\b|\d)(?:min(?:utes?)?|secondes?|heures?)\b", CLOCK.sub(" ", rest)
    ):
        raise IntentError(
            "clarification",
            "Précisez une durée minimale par activité, par exemple au moins 30 minutes.",
        )
    if len(set(durations)) > 1 or 0 in durations:
        raise IntentError(
            "clarification",
            "Précisez une durée minimale positive commune à chaque activité.",
        )
    values = []
    try:
        for m in CLOCK.finditer(rest):
            value = (
                time(int(m[1]), int(m[2] or m[3] or 0))
                if m[1]
                else time(12 if m[0] == "midi" else 0)
            )
            if value not in values:
                values.append(value)
    except ValueError:
        raise IntentError(
            "clarification",
            "Les heures doivent être comprises entre 00 h 00 et 23 h 59.",
        ) from None
    if len(values) != 2:
        raise IntentError(
            "clarification",
            "Indiquez une heure de départ et une heure limite de retour, par exemple de 13 h à 20 h.",
        )
    first_clock = CLOCK.search(rest)
    if (
        first_clock
        and re.search(r"\b(?:retour|revenir|rentrer)\b", rest[: first_clock.start()])
        and re.search(r"\b(?:depart|pars|partir)\b", rest[first_clock.end() :])
    ):
        values.reverse()
    if values[0] >= values[1]:
        raise IntentError(
            "clarification",
            "Le retour doit être après le départ, le même jour. Pouvez-vous confirmer les horaires ?",
        )
    return values[0], values[1], next(iter(durations), None)


def _strict_end(text: str, end: time) -> bool:
    for m in CLOCK.finditer(text):
        if not re.search(r"\bavant\s*$", text[: m.start()]):
            continue
        hours = int(m[1]) if m[1] else (12 if m[0] == "midi" else 0)
        if (hours, int(m[2] or m[3] or 0)) == (end.hour, end.minute):
            if re.search(r"\bpas avant\s*$", text[: m.start()]):
                raise IntentError("clarification", "Précisez l’heure limite de retour.")
            return True
    return False


def _budget(text: str) -> int:
    if re.search(r"\b(?:budget minimum|depenser au moins|payer au moins)\b", text):
        raise IntentError(
            "unsupported", "Seules les activités gratuites sont proposées."
        )
    mentions = re.findall(r"\b([\w.,]+)\s*euros?\b", text)
    amounts = set()
    for value in mentions:
        if value.isdecimal():
            amounts.add(int(value))
        elif value in NUMBERS:
            amounts.add(NUMBERS.index(value))
        else:
            raise IntentError(
                "clarification", "Quel est votre budget maximal en euros entiers ?"
            )
    if len(amounts) > 1:
        raise IntentError(
            "clarification", "Quel plafond de dépense unique faut-il retenir ?"
        )
    return next(iter(amounts), 0)


def _goals(text: str) -> list[str]:
    # Draft can only represent positive goals. Never reinterpret an exclusion
    # as a second mandatory activity or silently discard it.
    for topic in TOPICS.finditer(text):
        if re.search(
            r"\b(?:pas|sans|ni|aucune?|sauf|hormis|jamais|evite[rz]?|exclus?|exclure)"
            r"(?: (?:aller|voir|faire|assister|visiter|participer|a|au|aux|de|du|des|"
            r"le|la|les|une?|activites?|sorties?|evenements?)){0,5} (?:d'|l')?$",
            text[: topic.start()],
        ):
            raise IntentError(
                "unsupported",
                "Je ne peux pas garantir l’exclusion d’un type d’activité.",
            )
    quantified = COUNT.findall(text)
    if "plusieurs" in quantified:
        raise IntentError("clarification", "Souhaitez-vous une ou deux activités ?")
    if any(n not in ("1", "2", "deux") for n in quantified):
        raise IntentError(
            "unsupported", "Le parcours peut comporter une ou deux activités."
        )
    if re.search(r"\b(?:expo(?:sition)?|concert|atelier|danse) ou (?:une? )?", text):
        raise IntentError(
            "clarification",
            "Quel type d’activité faut-il retenir parmi ces possibilités ?",
        )
    if re.search(r"\bateliers? de danse\b", text):
        raise IntentError(
            "clarification",
            "Souhaitez-vous un atelier culturel ou un spectacle de danse ?",
        )
    text = re.sub(
        r"\b(ateliers?|concerts?|expositions?) culturel(?:le)?s?\b", r"\1", text
    )
    mentions = [m[0] for m in TOPICS.finditer(text)]
    goals = [
        "exposition"
        if m.startswith("expo")
        else "culture"
        if m.startswith("cultur")
        else m.removesuffix("s")
        for m in mentions
    ]
    if len(goals) > 2 and goals[0] == "culture" and quantified:
        goals = goals[1:]
    if not goals:
        raise IntentError(
            "clarification",
            "Quelle sortie culturelle souhaitez-vous faire, par exemple une exposition ou un concert ?",
        )
    if len(goals) == 1 and quantified in (["2"], ["deux"]):
        return goals * 2
    if len(goals) > 2 or (
        len(goals) == 2
        and (
            len(quantified) > 1
            or re.search(
                r"\b(?:deux|2) (?:concerts|expos(?:itions)?|ateliers|danses)\b", text
            )
        )
        and any(x in ("2", "deux") for x in quantified)
    ):
        raise IntentError(
            "unsupported", "Le parcours peut comporter au plus deux activités."
        )
    return goals


def extract(
    prompt: str, model: Service, today: date, *, corrections: list[str] | None = None
) -> Draft:
    """Resolve all calendar expressions relative to the supplied Paris civil date."""
    text = " ".join(
        normalize("NFKD", prompt.casefold().replace("€", " euros ").replace("’", "'"))
        .encode("ascii", "ignore")
        .decode()
        .split()
    )
    _check_prompt(text)
    _scope(text)
    _check_specific_requirements(text)
    day = _day(text, today)
    budget = _budget(text)
    # Explicit, deterministic facts constrain the generative schema before the request.
    goals = _goals(text)
    start, end, duration = _window(text, len(goals))
    schema = ShortIntent.model_json_schema()
    for field in ("start", "end"):
        schema["properties"][field] = {
            "type": "string",
            "enum": [start.strftime("%H:%M"), end.strftime("%H:%M")],
        }
    schema["properties"]["day"] = {"type": "string", "enum": [day.isoformat()]}
    schema["properties"]["goals"].update(
        minItems=len(goals),
        maxItems=len(goals),
        items={"type": "string", "enum": list(dict.fromkeys(goals))},
    )
    result = model.chat(
        [
            {
                "role": "system",
                "content": SYSTEM
                + f" Aujourd’hui à Paris, nous sommes le {today.isoformat()}.",
            },
            {"role": "user", "content": prompt},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "intent",
                "schema": schema,
            },
        },
        max_tokens=300,
    )
    try:
        raw = result["choices"][0]["message"]["content"]
        if "timezone" in json.loads(raw):
            draft = Interpretation.model_validate_json(raw, strict=True)
        else:
            draft = ShortIntent.model_validate_json(raw, strict=True)
    except (ValidationError, ValueError, KeyError, IndexError, TypeError):
        raise IntentError(
            "clarification",
            "L’intention n’a pas pu être lue. Précisez la date, les horaires et les activités souhaitées.",
        ) from None
    if draft.issue == "unsupported":
        raise IntentError(
            "unsupported",
            "Une exigence sort du cadre des sorties culturelles gratuites à pied depuis Châtelet.",
        )
    if draft.issue == "clarification":
        raise IntentError(
            "clarification", "Pouvez-vous préciser vos activités et leurs contraintes ?"
        )
    # Anchor every hard field to a text witness. Only preserve stated, supported preferences.
    preferences = ["un retour tôt"] if "retour tot" in text and "prefer" in text else []
    validated = {
        "day": day,
        "timezone": "Europe/Paris",
        "start": start,
        "end": end,
        "return_before": _strict_end(text, end),
        "origin": "Châtelet",
        "destination": "Châtelet",
        "goals": goals,
        "max_eur": budget,
        "modes": ["marche"],
        "min_minutes": duration,
        "preferences": preferences,
    }
    proposed = draft.model_dump(exclude={"issue"})
    # Preserve the proposal where it agrees with the user's explicit values.
    for field, value in validated.items():
        if field not in proposed or proposed[field] != value:
            if field in proposed and corrections is not None:
                corrections.append(field)
            proposed[field] = value
    return Draft.model_validate(proposed)
