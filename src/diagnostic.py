"""One optional check on discarded municipal records. Never resume the original plan."""

import argparse
import json
from time import perf_counter

from src.agent.policy import choose
from src.flow import RECORDS, ROOT, Mission
from src.providers import MODEL, Blocked, Providers
from src.schema import Choice, Request, Result, Usage
from src.tools.public import Public, PublicError, utc

SOURCE = RECORDS / "live-agentic-compact.json"
OUTPUT = RECORDS / "evidence-check.json"


def _selection(m: Mission, previous: Result) -> list[Choice]:
    discarded = {f.url for f in previous.findings if f.status == "Unknown" and f.url}
    for _ in range(2):
        if m.more:
            m.discover()
    m.rows = {k: r for k, r in m.rows.items() if r.get("url") in discarded}
    m.verify()
    # Prefer the fewest missing fields, then preserve municipal listing order.
    # Mission.choices checks the requested window, duration and official URL.
    m.proofs = dict(sorted(m.proofs.items(), key=lambda p: len(p[1]["repairable"])))
    eligible = {c.target for c in m.choices() if c.name == "extract_official"}
    batch = {}
    for key, proof in m.proofs.items():
        row = m.rows[key]
        event = str(row["id"])
        if event not in eligible or not proof["repairable"]:
            continue
        slot = row["session"]
        if (
            slot["raw_start"][11:16] >= str(m.intent.start)[:5]
            and slot["raw_end"][11:16] <= str(m.intent.end)[:5]
        ):
            batch[key] = row
            eligible.remove(event)
    m.rows = batch
    m.proofs = {k: p for k, p in m.proofs.items() if k in m.rows}
    return [c for c in m.choices() if c.name in {"extract_official", "search_official"}]


def _snapshot(m: Mission) -> dict:
    return {
        key: {
            "status": proof["status"],
            "missing": proof["repairable"],
            "fields": {
                k: proof["fields"][k]["status"]
                for k in ("local_time", "raw_offset", "access", "price_cents")
            },
        }
        for key, proof in m.proofs.items()
    }


def _check(m: Mission, report: dict) -> None:
    report["stage"] = "source"
    prior = Result.model_validate(json.loads(SOURCE.read_text())["result"])
    intent = prior.intent
    if (
        not intent
        or not intent.complete()
        or intent.day is None
        or prior.origin != "live"
        or prior.mode != "agentic"
    ):
        raise ValueError
    m.intent = intent
    m.day = intent.day.isoformat()
    report.update(source_id=prior.id, day=m.day, stage="catalog")
    m.api = Public(ROOT / ".local/public.sqlite3", live=True)
    options = _selection(m, prior)
    report["before"] = _snapshot(m)
    report["alternatives"] = [c.model_dump(exclude={"reason"}) for c in options]
    if {c.name for c in options} != {"search_official", "extract_official"}:
        report["status"] = "no_choice"
        return
    report["stage"] = "preflight"
    model = Providers()
    m.model = model
    ready = model.preflight()
    if not all(ready[k]["ready"] for k in ("nebius", "tavily")):
        raise Blocked("Accès non vérifié.")
    report["stage"] = "selector"
    state = {
        "motif": "Vérifier les preuves manquantes de fiches municipales écartées",
        "jour": m.day,
        "options": [[c.name, c.target, c.reason] for c in options],
        "actions_restantes": 1,
    }
    start = perf_counter()
    try:
        selected = choose(model, options, state)
    finally:
        report["selector_ms"] = round((perf_counter() - start) * 1000)
    if selected not in options:
        raise ValueError
    report.update(action=selected.model_dump(exclude={"reason"}), stage="investigation")
    m.investigate(selected)
    report.update(
        after=_snapshot(m),
        matching_ids=sorted(m.preferred),
        newly_verified=sum(p["status"] == "Verified" for p in m.proofs.values()),
        status="completed",
        stage="finished",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--live", action="store_true", required=True)
    parser.parse_args(argv)
    try:
        dest = OUTPUT.open("x", encoding="utf-8")
    except FileExistsError:
        print("Capture existante conservée. Aucun appel exécuté.")
        return 1
    with dest:
        m = Mission(
            "diagnostic",
            Request(prompt="Contrôle isolé", origin="live", mode="agentic"),
            lambda _: None,
        )
        report = {"utc": utc(), "model": MODEL, "status": "error"}
        try:
            _check(m, report)
        except Blocked:
            report["status"] = "blocked"
        except PublicError as exc:
            report["public_error"] = exc.code
        except (ValueError, KeyError, TypeError, IndexError, OSError, RuntimeError):
            # Never serialize exception text, tool outputs or messages.
            report["status"] = "error"
        report.update(
            usage=Usage.model_validate(
                m.model.usage if hasattr(m, "model") else {}
            ).model_dump(),
            public_calls=m.api.n if hasattr(m, "api") else 0,
            cache_hits=m.out.cache_hits,
            total_ms=round((perf_counter() - m.started) * 1000),
            steps=[s.model_dump(include={"tool", "ms", "status"}) for s in m.out.steps],
        )
        json.dump(report, dest, ensure_ascii=False, indent=2)
        dest.write("\n")
    print(report["status"], report["stage"])
    return 0 if report["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
