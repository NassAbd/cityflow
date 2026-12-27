"""One mission, two policies, a single solver and a single release gate."""

import json
import os
from collections import Counter
from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import UTC, date, datetime
from itertools import pairwise, product
from pathlib import Path
from time import perf_counter

from src.agent.contracts import Draft
from src.agent.intent import IntentError, extract
from src.agent.policy import HELP, choose
from src.providers import MODEL, Blocked, Providers
from src.schema import (
    Choice,
    Finding,
    Proof,
    Request,
    Result,
    Segment,
    Service,
    Step,
    Usage,
)
from src.tools.corroborate import apply_projection, project
from src.tools.inputs import expand, inspect
from src.tools.public import GEOCODE, QFAP, WALK, Public, PublicError, utc
from src.validation.occurrences import OFFICIAL
from src.validation.plan import validate
from src.validation.solver import PARIS, Activity, Leg, calendar, solve

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "records"
EXAMPLES = json.loads((RECORDS / "prompts.json").read_text())
LABELS = {
    "access": "réservation ou accès incertain",
    "price_cents": "gratuité non établie",
    "audience": "public adulte non établi",
    "point": "localisation insuffisante",
    "title": "condition restrictive ou annulation",
    "local_time": "horaire à vérifier",
}


def readable(value: str) -> str:
    return ", ".join(LABELS.get(s, s) for s in value.split(", "))


class Replay:
    """Only recorded inputs are available. No provider client is constructed."""

    def __init__(self, path: Path):
        self.row = json.loads((path / "intent.json").read_text())[0]
        self.usage: dict = {}

    def chat(
        self,
        messages: list[dict],
        *,
        tools: list[dict] | None = None,
        response_format: dict | None = None,
        max_tokens: int = 512,
    ) -> dict:
        if tools or not response_format:
            raise Blocked("Décision absente de l’enregistrement.")
        return {"choices": [{"message": self.row["response"]}]}

    def search(self, query: str) -> dict:
        raise Blocked("Recherche hors de la capture.")

    def extract(self, url: str) -> dict:
        raise Blocked("Fiche absente de la capture.")


class Mission:
    def __init__(self, key: str, request: Request, publish: Callable[[Result], None]):
        self.out = Result(id=key, mode=request.mode, origin=request.origin)
        self.publish = publish
        self.request = request
        self.started = perf_counter()
        self.rows: dict[str, dict] = {}
        self.proofs: dict[str, dict] = {}
        self.pool: list[Activity] = []
        self.visited: set[str] = set()
        self.attempted: set[tuple[str, ...]] = set()
        self.searched: set[str] = set()
        self.extracted: set[str] = set()
        self.preferred: set[str] = set()
        self.routes: dict[tuple[str, str], dict] = {}
        self.points: dict[str, dict] = {}
        self.next_page = 0
        self.more = True
        self.web_count = 0
        self.rejections: dict = {}
        self.observations: list[dict] = []
        self.model: Service
        self.api: Public
        self.intent: Draft
        self.day = ""
        self.checked = utc()
        self.limit = min(8, max(1, int(os.getenv("CITYFLOW_MAX_ITERATIONS", "5"))))
        self.tool_limit = min(48, max(1, int(os.getenv("CITYFLOW_MAX_TOOLS", "40"))))

    def notify(self) -> None:
        self.out.time_ms = round((perf_counter() - self.started) * 1000)
        if hasattr(self, "model"):
            self.out.usage = Usage.model_validate(self.model.usage)
        if hasattr(self, "api"):
            self.out.cache_hits = self.api.cache_hits
        self.publish(self.out.model_copy(deep=True))

    @contextmanager
    def step(self, item: Step) -> Generator[Step]:
        if item.kind == "tool":
            if self.out.tool_calls >= self.tool_limit:
                raise Blocked("Limite d’outils atteinte pour cette mission.")
            self.out.tool_calls += 1
        self.out.steps.append(item)
        self.notify()
        start = perf_counter()
        try:
            yield item
            if item.status == "pending":
                item.status = "ok"
        except Exception as exc:
            item.status = "error"
            item.summary = (
                str(exc)
                if isinstance(exc, (Blocked, IntentError, PublicError))
                else "Réponse non conforme, étape interrompue."
            )
            raise
        finally:
            item.ms = round((perf_counter() - start) * 1000)
            self.notify()

    def check_departure(self, draft: Draft) -> None:
        if (
            self.request.origin == "live"
            and draft.day
            and draft.start
            and datetime.combine(draft.day, draft.start, PARIS) <= datetime.now(PARIS)
        ):
            raise IntentError(
                "clarification",
                "Le départ de Châtelet est déjà passé. Précisez une nouvelle heure de départ.",
            )

    def understand(self, today: date) -> None:
        with self.step(
            Step(
                kind="model",
                tool="intent",
                label="Compréhension de la demande",
                source=MODEL,
                params={
                    "date_de_référence": today.isoformat(),
                    "fuseau": "Europe/Paris",
                },
            )
        ) as e:
            corrections: list[str] = []
            intent = extract(
                self.request.prompt, self.model, today, corrections=corrections
            )
            self.intent = intent
            self.out.model = MODEL
            e.summary = (
                "Réponse Nebius enregistrée, relue localement."
                if self.request.origin == "replay"
                else "Interprétation structurée reçue de Nebius."
            )
        with self.step(
            Step(
                kind="validation",
                tool="check_intent",
                label="Contrôle des contraintes",
                source="Pydantic",
            )
        ) as e:
            if (
                not intent.complete()
                or intent.day is None
                or intent.day < today
                or len(intent.goals) not in (1, 2)
                or "tech" in intent.goals
            ):
                raise IntentError(
                    "clarification",
                    "Précisez une ou deux activités culturelles et une fenêtre future à Paris.",
                )
            self.check_departure(intent)
            self.out.intent = intent
            self.day = intent.day.isoformat()
            e.summary = f"{len(intent.goals)} activité(s), {self.day} de {intent.start:%H:%M} à {intent.end:%H:%M}. Marche, gratuité et retour à Châtelet."
            if corrections:
                e.params["champs_rectifiés"] = ", ".join(corrections)
                e.status = "warning"
                e.summary += (
                    " Les champs en désaccord avec la demande ont été rectifiés."
                )
            if isinstance(self.model, Replay):
                raw = json.loads(self.model.row["response"]["content"])
                if raw.get("day") != self.day:
                    e.summary += f" Date proposée {raw.get('day')} écartée. La date explicite et le jour de semaine concordent."
                    e.status = "warning"

    def discover(self) -> None:
        index = self.next_page
        with self.step(
            Step(
                kind="tool",
                tool="search_events",
                label="Recherche dans Paris Data",
                source=QFAP,
                params={"jour": self.day, "page": index + 1, "taille": 100},
            )
        ) as e:
            raw, self.more = self.api.page(self.day, index)
            self.next_page += 1
            added = expand(raw, self.intent)
            self.rows.update(added)
            e.summary = f"{len(raw)} fiches consultées, {len(added)} séances correspondant aux thèmes."
            self.observations.append({"page": self.next_page, "séances": len(added)})

    def verify(self) -> None:
        with self.step(
            Step(
                kind="validation",
                tool="verify_event",
                label="Vérification des séances",
                source="Paris Data · Europe/Paris",
            )
        ) as e:
            pool = []
            seen = set()
            reasons: Counter[str] = Counter()
            findings = []
            for key, row in self.rows.items():
                act, p = inspect(key, row, self.checked)
                self.proofs[key] = p
                if act is None:
                    reasons[readable(p["reason"])] += 1
                    if p["status"] == "Contradicted" or p["repairable"]:
                        url = row.get("url") or ""
                        findings.append(
                            Finding(
                                title=str(row.get("title") or "Séance")[:140],
                                url=url if OFFICIAL.fullmatch(url) else "",
                                reason=readable(p["reason"]),
                                status=p["status"],
                            )
                        )
                    continue
                if self.intent.start is None or self.intent.end is None:
                    raise ValueError
                if (
                    act.start.time() < self.intent.start
                    or act.end.time() > self.intent.end
                    or (act.end - act.start).total_seconds()
                    < 60 * (self.intent.min_minutes or 0)
                ):
                    reasons["hors fenêtre ou durée insuffisante"] += 1
                    continue
                if self.request.origin == "live" and act.start <= datetime.now(PARIS):
                    reasons["séance déjà commencée"] += 1
                    continue
                if row["id"] in seen:
                    continue
                seen.add(row["id"])
                pool.append(act)
                self.points[key] = row["lat_lon"]
            self.pool = sorted(pool, key=lambda a: (a.start, a.id))
            self.out.findings = findings[:15]
            self.out.counts = {
                "séances": len(self.rows),
                "admissibles": len(pool),
                **dict(reasons),
            }
            e.summary = f"{len(pool)} admissibles sur {len(self.rows)}. Vérification du lieu, de l’heure locale, du prix, du public et de l’accès."
            if not self.covered():
                e.status = "warning"

    def missing(self) -> list[str]:
        return [
            g
            for g in dict.fromkeys(self.intent.goals)
            if sum(a.goal == g for a in self.pool) < self.intent.goals.count(g)
        ]

    def covered(self) -> bool:
        return not self.missing()

    def batch(self) -> list[Activity]:
        if not self.covered():
            return []
        for offset in (0, 1):
            selected = []
            for goal in dict.fromkeys(self.intent.goals):
                group = [a for a in self.pool if a.goal == goal]
                n = 5 // len(set(self.intent.goals))
                if len(group) > n:
                    group = group[offset::2]
                if len(group) > n:
                    group = [
                        group[round(i * (len(group) - 1) / (n - 1))] for i in range(n)
                    ]
                selected.extend(group)
            if tuple(a.id for a in selected) not in self.attempted:
                return selected
        return []

    def route(self, a: str, b: str) -> Leg:
        if (a, b) not in self.routes:
            with self.step(
                Step(
                    kind="tool",
                    tool="calculate_route",
                    label="Itinéraire piéton",
                    source=WALK,
                    params={
                        "départ": a,
                        "arrivée": b,
                        "profil": "pedestrian",
                        "marge_min": 5,
                    },
                )
            ) as e:
                route = self.api.route(self.points[a], self.points[b])
                self.routes[a, b] = route
                e.summary = f"{route['distance']:.0f} m · {route['duration']:.0f} s avant arrondi et marge."
        return Leg(a, b, "marche", self.routes[a, b]["duration"], 0)

    def calculate(self, group: list[Activity]) -> bytes | None:
        self.attempted.add(tuple(a.id for a in group))
        if "Châtelet" not in self.points:
            with self.step(
                Step(
                    kind="tool",
                    tool="geocode_location",
                    label="Localisation de Châtelet",
                    source=GEOCODE,
                    params={"lieu": "Place du Châtelet 75001 Paris"},
                )
            ) as e:
                self.points["Châtelet"] = self.api.anchor()
                e.summary = "Point de départ et de retour localisé par IGN."
        legs: dict[tuple[str, str], Leg] = {}
        for seq in product(
            *[[a for a in group if a.goal == g] for g in self.intent.goals]
        ):
            if len({a.id for a in seq}) != len(seq) or any(
                x.end >= y.start for x, y in pairwise(seq)
            ):
                continue
            for key in pairwise(["Châtelet", *[x.id for x in seq], "Châtelet"]):
                if self.points[key[0]] == self.points[key[1]]:
                    continue
                legs[key] = self.route(*key)
        with self.step(
            Step(
                kind="tool",
                tool="solve_schedule",
                label="Construction du parcours",
                source="Solveur Python",
                params={"séances": len(group), "trajets": len(legs)},
            )
        ) as e:
            result = solve(self.intent, group, list(legs.values()))
            plan = result["plan"]
            self.rejections = result["rejets"]
            if not plan:
                e.status = "warning"
                e.summary = "Pas de combinaison compatible. " + ", ".join(
                    self.rejections
                )
                self.observations.append({"solveur": self.rejections})
                return None
            e.summary = f"{result['solutions']} combinaison(s) réalisable(s). Sélection selon les préférences et la marche."
        with self.step(
            Step(
                kind="validation",
                tool="validate_plan",
                label="Contrôle indépendant",
                source="CityFlow",
            )
        ) as e:
            current = {}
            verified = []
            for a in group:
                act, proof = inspect(a.id, self.rows[a.id], self.checked)
                if not act or act != a:
                    raise ValueError
                current[a.id] = proof["status"]
                verified.append(act)
            self.check_departure(self.intent)
            validate(self.intent, plan, verified, list(legs.values()), current)
            segments = [self.describe(part) for part in plan["segments"]]
            e.summary = "Aucun chevauchement. Budget nul, durée, marges et échéance de retour respectés."
        with self.step(
            Step(
                kind="tool",
                tool="export_calendar",
                label="Génération du calendrier",
                source="icalendar",
                params={"fuseau": "Europe/Paris"},
            )
        ) as e:
            data = calendar(
                plan,
                datetime.now(UTC),
                self.request.origin == "replay",
                paris_modified=self.api.paris_modified,
                graph_versions={
                    k: v.get("resourceVersion") for k, v in self.routes.items()
                },
            )
            e.summary = f"{len(segments)} entrées relues, heures locales et identifiants vérifiés."
        self.out.segments = segments
        self.out.total_cents = 0
        self.out.calendar_url = f"/api/missions/{self.out.id}/calendar"
        self.out.recovered = bool(self.out.trigger)
        return data

    def describe(self, part: dict) -> Segment:
        if part["type"] == "trajet":
            return Segment(
                **part, distance_m=self.routes[part["a"], part["b"]]["distance"]
            )
        key = part["id"]
        row = self.rows[key]
        fields = self.proofs[key]["fields"]
        info = []
        captions = {
            "local_time": "Date et heures locales",
            "venue": "Lieu",
            "price_cents": "Tarif",
            "access": "Accès",
            "audience": "Public",
            "raw_offset": "Décalage UTC de la source",
        }
        for k, caption in captions.items():
            f = fields[k]
            value = str(f["normalized"])
            if k == "local_time":
                value = f"{self.day} · {part['start'][11:16]} – {part['end'][11:16]}"
            if k == "price_cents":
                value = "Gratuit"
            if k == "venue":
                value = part["location"]
            if k == "raw_offset":
                value = "Europe/Paris · " + str(f["normalized"][0])
            info.append(
                Proof(
                    label=caption,
                    value=value,
                    status=f["status"],
                    source=part["url"],
                    checked_at=self.checked,
                    raw=f["excerpt"][:220],
                    detail="Le libellé local de la séance établit les heures. Le décalage brut n’a pas été appliqué."
                    if k == "raw_offset" and f["status"] == "Contradicted"
                    else "",
                )
            )
        if row.get("web_proof"):
            web = row["web_proof"]
            info.append(
                Proof(
                    label="Fiche officielle",
                    value="Séance recoupée avec Tavily",
                    status="Verified",
                    source=part["url"],
                    checked_at=web["checked_at"],
                    raw=web["excerpts"].get("schedule", ""),
                )
            )
        info.append(
            Proof(
                label="Places disponibles",
                value="Information indisponible",
                status="Unknown",
                source=part["url"],
                checked_at=self.checked,
            )
        )
        tags = str(row.get("qfap_tags") or "").split(";")
        return Segment(
            **part,
            category=tags[0] or row["goal"].capitalize(),
            description=f"{' · '.join(tags[:3])} · {row.get('audience', '')} Entrée gratuite, sans réservation obligatoire.",
            proofs=info,
        )

    def choices(self) -> list[Choice]:
        options: list[Choice] = []
        batch = self.batch()
        if batch:
            attempted = self.attempted
            name = "alternatives" if attempted and not self.extracted else "solve_again"
            options.append(
                Choice(
                    name=name,
                    target=",".join(a.id for a in batch),
                    reason="Un lot de séances vérifiées est disponible.",
                )
            )
        if self.more:
            options.append(
                Choice(
                    name="next_page",
                    target=str(self.next_page + 1),
                    reason="Le catalogue contient d’autres résultats.",
                )
            )
        if self.request.origin == "live" and self.web_count < 4:
            targets = self.missing() or list(dict.fromkeys(self.intent.goals))
            repairs: dict[str, tuple[str, str]] = {}
            for key, proof in self.proofs.items():
                if not proof["repairable"]:
                    continue
                r = self.rows[key]
                uid = str(r["id"])
                if (
                    r["goal"] not in targets
                    or uid in self.extracted
                    or not OFFICIAL.fullmatch(r.get("url") or "")
                ):
                    continue
                s = r["session"]
                if (
                    s["raw_start"][11:16] < str(self.intent.start)[:5]
                    or s["raw_end"][11:16] > str(self.intent.end)[:5]
                ):
                    continue
                duration = (
                    datetime.fromisoformat(s["raw_end"])
                    - datetime.fromisoformat(s["raw_start"])
                ).total_seconds()
                if duration < 60 * (self.intent.min_minutes or 0):
                    continue
                repairs[uid] = (r["goal"], readable(", ".join(proof["repairable"])))
            for uid in sorted(repairs, key=lambda uid: uid not in self.preferred)[:4]:
                options.append(
                    Choice(
                        name="extract_official",
                        target=uid,
                        reason=f"{repairs[uid][0]} · {repairs[uid][1]}",
                    )
                )
            for goal in targets:
                if (
                    goal not in self.searched
                    and sum(v[0] == goal for v in repairs.values()) >= 2
                ):
                    options.append(
                        Choice(
                            name="search_official",
                            target=goal,
                            reason="Plusieurs fiches incomplètes à départager pour ce thème.",
                        )
                    )
        return options

    def investigate(self, choice: Choice) -> None:
        target = choice.target
        self.web_count += 1
        if choice.name == "search_official":
            self.searched.add(target)
            q = f"{target} Paris {self.day} gratuit horaires sortie culturelle"
            with self.step(
                Step(
                    kind="tool",
                    tool=choice.name,
                    label="Recherche ciblée",
                    source="https://api.tavily.com/search",
                    params={"requête": q, "domaine": "paris.fr"},
                )
            ) as e:
                results = self.model.search(q)["results"]
                urls = {
                    r.get("url")
                    for r in results
                    if isinstance(r, dict) and isinstance(r.get("url"), str)
                }
                found = {
                    str(r["id"])
                    for r in self.rows.values()
                    if r["goal"] == target and r.get("url") in urls
                }
                self.preferred.update(found)
                self.observations.append(
                    {"recherche": target, "correspondances": sorted(found)}
                )
                e.summary = f"{len(found)} correspondance(s) dans le catalogue. Aucun horaire validé par un lien seul."
            return
        self.extracted.add(target)
        subset = {
            k: r
            for k, r in self.rows.items()
            if str(r["id"]) == target and self.proofs[k]["repairable"]
        }
        url = next(iter(subset.values()))["url"]
        with self.step(
            Step(
                kind="tool",
                tool=choice.name,
                label="Lecture de la fiche officielle",
                source=url,
                params={"identifiant": target, "profondeur": "basic"},
            )
        ) as e:
            hits = self.model.extract(url)["results"]
            hit = next(
                (r for r in hits if isinstance(r, dict) and r.get("url") == url), {}
            )
            confirmed = 0
            conflict = False
            for key, row in subset.items():
                facts = project(row, hit)
                enriched = apply_projection(row, facts)
                self.rows[key] = enriched
                conflict |= bool(enriched.get("web_conflict"))
                if inspect(key, enriched, self.checked)[0]:
                    confirmed += 1
            if conflict:
                e.summary = "Contradiction sur la fiche officielle. Séance écartée."
            else:
                e.summary = f"{confirmed} séance(s) désormais vérifiée(s) après lecture de la page officielle."
            if not confirmed:
                e.status = "warning"
            self.observations.append(
                {"fiche": target, "confirmées": confirmed, "contradiction": conflict}
            )
        self.verify()

    def fallback(self) -> bytes | None:
        self.out.trigger = (
            "Thème ou nombre de séances manquant"
            if self.missing()
            else "Aucun enchaînement compatible"
        )
        failures = 0
        for iteration in range(self.limit):
            options = self.choices()
            if not options:
                break
            dynamic = self.request.mode == "agentic" and len(options) > 1
            if dynamic:
                self.out.activated = True
                options.append(
                    Choice(
                        name="stop",
                        target="end",
                        reason="Le modèle a choisi de clore la recherche sans plan complet.",
                    )
                )
            with self.step(
                Step(
                    kind="decision",
                    tool="select_tool" if dynamic else "fixed_transition",
                    label="Décision de l’agent" if dynamic else "Repli déterministe",
                    source=MODEL if dynamic else "Règles CityFlow",
                    alternatives=[HELP[c.name] + " · " + c.target for c in options],
                    params={"itération": iteration + 1},
                )
            ) as e:
                try:
                    state = {
                        "thèmes_manquants": self.missing(),
                        "motif": self.out.trigger,
                        "observations": self.observations[-4:],
                        "options": [[c.name, c.target, c.reason] for c in options],
                        "actions_restantes": self.limit - iteration,
                    }
                    selected = (
                        choose(self.model, options, state) if dynamic else options[0]
                    )
                except ValueError:
                    e.arguments_valid = False
                    e.status = "error"
                    e.summary = (
                        "Outil ou arguments non autorisés. Aucune action exécutée."
                    )
                    self.observations.append(
                        {"erreur": "utiliser exactement un appel et la cible autorisée"}
                    )
                    failures += 1
                    if failures >= 2:
                        raise Blocked(
                            "Deux choix d’outils invalides. La boucle a été interrompue."
                        )
                    continue
                e.action = selected.name
                e.reason = selected.reason
                e.summary = HELP[selected.name]
                e.params["cible"] = selected.target
            if selected.name == "stop":
                break
            if selected.token in self.visited:
                raise Blocked("Recherche redondante interrompue.")
            self.visited.add(selected.token)
            if selected.name == "next_page":
                self.discover()
                self.verify()
            elif selected.name in {"search_official", "extract_official"}:
                self.investigate(selected)
            else:
                plan = self.calculate(self.batch())
                if plan:
                    return plan
                continue
            # Re-evaluate immediately when the remaining transition is purely computational.
            if self.batch():
                plan = self.calculate(self.batch())
                if plan:
                    return plan
        else:
            self.out.message = "Limite d’itérations atteinte. "
        return None

    def plan(self) -> bytes | None:
        self.discover()
        if self.request.origin == "replay":
            # The captured IGN matrix was built from the complete contemporary sample.
            while self.more:
                self.discover()
        self.verify()
        if first := self.batch():
            data = self.calculate(first)
            if data:
                return data
        return self.fallback()


def execute(
    key: str,
    request: Request,
    publish: Callable[[Result], None] = lambda _: None,
    *,
    service: Service | None = None,
    api: Public | None = None,
    today: date | None = None,
) -> tuple[Result, bytes | None]:
    mission = Mission(key, request, publish)
    out = mission.out
    content = None
    try:
        if request.origin == "replay":
            example = next((e for e in EXAMPLES if e["prompt"] == request.prompt), None)
            if not example:
                raise IntentError(
                    "clarification",
                    "Le mode démo rejoue uniquement les exemples enregistrés. Choisissez un exemple ou passez en direct pour une autre demande.",
                )
            path = RECORDS / example["id"]
            mission.model = Replay(path)
            mission.api = Public(path / "public.json")
            out.recorded_usage = Usage.model_validate(mission.model.row["usage"])
            out.recorded_at = mission.checked = next(iter(mission.api.cache.values()))[
                "utc"
            ]
            today = date.fromisoformat(out.recorded_at[:10])
        else:
            mission.model = service or Providers()
            mission.api = api or Public(
                ROOT / ".local/public.sqlite3",
                live=True,
                paris_timeout=float(os.getenv("CITYFLOW_PARIS_TIMEOUT", "10")),
                ign_timeout=float(os.getenv("CITYFLOW_IGN_TIMEOUT", "10")),
            )
        mission.understand(today or datetime.now(PARIS).date())
        content = mission.plan()
        if content:
            out.status = "success"
            out.message = "Programme vérifié sur les séances publiées."
        else:
            out.status = "incomplete"
            missing = mission.missing()
            if missing:
                reasons = Counter(
                    {
                        k: v
                        for k, v in out.counts.items()
                        if k not in ("séances", "admissibles")
                    }
                )
                out.message += f"Pas assez de séances admissibles pour {', '.join(missing)} dans les résultats consultés."
                if reasons:
                    out.message += (
                        " Motifs principaux — "
                        + " · ".join(f"{r} ({n})" for r, n in reasons.most_common(3))
                        + "."
                    )
            else:
                out.message += "Les trajets, les horaires et le retour à Châtelet ne permettent pas d’enchaîner les séances vérifiées dans les lots consultés."
    except IntentError as exc:
        out.status = exc.status
        out.message = str(exc)
    except Blocked as exc:
        out.status = "blocked"
        out.message = str(exc)
    except PublicError as exc:
        out.status = "error"
        out.message = {
            "rate_limited": "Quota du service public atteint (HTTP 429). Réessayez plus tard.",
            "timeout": "Le service public n’a pas répondu dans le délai prévu.",
            "replay_miss": "Cette requête manque dans les captures.",
        }.get(
            exc.code,
            "Données publiques inaccessibles ou invalides. Le programme ne peut pas être confirmé.",
        )
    except (
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        RuntimeError,
        IndexError,
        OSError,
        ArithmeticError,
    ):
        out.status = "error"
        out.message = (
            "Contrôle interrompu sur des données inattendues. Aucun programme confirmé."
        )
    mission.notify()
    return out, content
