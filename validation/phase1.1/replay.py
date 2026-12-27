"""Recompute the live policies offline using recorded decisions and projected web facts."""

import json
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from src.budget import Blocked
from src.flow import execute
from src.schema import Request
from src.tools.public import Public

ROOT = Path(__file__).parent


def read(p):
    return json.loads(p.read_text())


def replay(folder):
    case, mode = folder.name.split("-")
    params = read(ROOT / "cases.json")[case]
    expected = read(folder / "trace.json")
    inputs = iter(sorted(folder.glob("model-*.json")))
    facts = (
        [json.loads(line) for line in (folder / "facts.jsonl").read_text().splitlines()]
        if (folder / "facts.jsonl").exists()
        else []
    )

    class Tape:
        def __init__(self):
            self.usage: dict = {}

        def chat(self, messages, **kwargs):
            item = next(inputs, None)
            if not item:
                raise Blocked("Plafond de générations atteint pour cet essai.")
            return {"choices": [{"message": read(item)["response"]}]}

        def search(self, query):
            return read(folder / "search.json")

        def extract(self, url):
            if not any(f["url"] == url for f in facts):
                raise Blocked("Plafond Tavily atteint.")
            return {"results": [{"url": url}]}

    def projection(row, hit):
        return next(
            f
            for f in facts
            if f["url"] == hit["url"]
            and f["id"] == str(row["id"])
            and f["session"] == row["session"]
        )

    stamp = datetime.fromisoformat(read(folder / "start.json")["utc"])
    with (
        patch("src.flow.datetime", wraps=datetime) as clock,
        patch("src.flow.project", projection),
    ):
        clock.now.side_effect = lambda zone: stamp.astimezone(zone)
        result, ics = execute(
            "offline",
            Request(prompt=params["prompt"], mode=mode, origin="live"),
            service=Tape(),
            api=Public(folder / "public.json"),
            today=stamp.date(),
        )
    assert result.status == expected["status"] and result.message == expected["message"]
    assert [(s.tool, s.action, s.status) for s in result.steps] == [
        (s["tool"], s["action"], s["status"]) for s in expected["steps"]
    ]
    assert [(s.start, s.end, s.id) for s in result.segments] == [
        (s["start"], s["end"], s["id"]) for s in expected["segments"]
    ]
    assert bool(ics) == (folder / "plan.ics").exists()
    print(folder.name, result.status, "replayed")


def restrictive_fixture():
    params = read(ROOT / "cases.json")["D"]

    class Synthetic:
        def __init__(self):
            self.usage: dict = {}

        def search(self, query: str) -> dict:
            raise AssertionError("Unexpected search")

        def extract(self, url: str) -> dict:
            raise AssertionError("Unexpected extract")

        def chat(self, *args, **kwargs):
            msg = {k: params[k] for k in ("day", "start", "end", "goals")} | {
                "issue": "supported"
            }
            return {"choices": [{"message": {"content": json.dumps(msg)}}]}

    with patch("src.flow.datetime", wraps=datetime) as clock:
        clock.now.side_effect = lambda zone: datetime(2026, 12, 27, 10, tzinfo=zone)
        out, ics = execute(
            "D-offline",
            Request(prompt=params["prompt"], mode="agentic", origin="live"),
            service=Synthetic(),
            api=Public(ROOT.parents[1] / "records/M3/public.json"),
        )
    assert out.status == "incomplete" and out.intent and not ics
    print("D: historical catalogue + synthetic model", out.message)


if __name__ == "__main__":
    for p in sorted(ROOT.glob("*/trace.json")):
        replay(p.parent)
    restrictive_fixture()
