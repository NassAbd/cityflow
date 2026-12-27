"""Instrument the production mission entry point. This server is only for the frozen campaign."""

import json
import sqlite3
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

import uvicorn

from src import api, flow
from src.budget import LEDGER, Blocked
from src.flow import execute
from src.providers import Providers
from src.tools.corroborate import project
from src.tools.public import Public

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / "cases.json").read_text())


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2))


active_folder: ContextVar[Path | None] = ContextVar("active_folder", default=None)


def capture_projection(row, hit):
    facts = project(row, hit)
    folder = active_folder.get()
    if folder is not None:
        with (folder / "facts.jsonl").open("a") as out:
            out.write(json.dumps(facts, ensure_ascii=False) + "\n")
    return facts


def balance():
    with sqlite3.connect(LEDGER) as db:
        return {
            k: [v, c]
            for k, v, c in db.execute("SELECT metric,spent,ceiling FROM budget")
        }


def instrument(key, request, update):
    active_folder.set(None)
    if request.origin == "replay":
        return execute(key, request, update)
    name = next((k for k, v in CASES.items() if v["prompt"] == request.prompt), None)
    if name is None:
        return execute(key, request, update)
    folder = HERE / (name + "-" + request.mode)
    folder.mkdir(exist_ok=False)
    active_folder.set(folder)
    before = balance()
    save(
        folder / "start.json",
        {
            "id": key,
            "utc": datetime.now(UTC).isoformat(),
            "balances": before,
            "prompt": request.prompt,
        },
    )
    cap = 1 if request.mode == "standard" or name == "A" else 2 if name == "D" else 3

    class Model(Providers):
        def search(self, query):
            data = super().search(query)
            save(
                folder / "search.json",
                {"results": [{"url": r["url"]} for r in data["results"]]},
            )
            return data

        def chat(self, messages, **kwargs):
            if self.usage["calls"] >= cap:
                raise Blocked("Plafond de générations atteint pour cet essai.")
            response = super().chat(messages, **kwargs)
            msg = response["choices"][0]["message"]
            keep = {
                k: v for k, v in msg.items() if k in {"tool_calls", "content"} and v
            }
            if kwargs.get("tools"):
                keep.pop("content", None)
            save(
                folder / f"model-{self.usage['calls']}.json",
                {"response": keep, "usage": self.usage},
            )
            return response

    class REST(Public):
        def _get(self, endpoint, params, day=""):
            data = super()._get(endpoint, params, day)
            url = endpoint + ("?" + urlencode(params) if params else "")
            records[url] = {"utc": self.journal[-1]["utc"], "http": 200, "data": data}
            return data

    records = {}
    public = REST(Path(".local/public.sqlite3"), live=True)
    model = Model()
    result, calendar = execute(key, request, update, service=model, api=public)
    save(folder / "trace.json", result.model_dump(mode="json"))
    save(folder / "public.json", records)
    save(folder / "rest-log.json", public.journal)
    save(folder / "end.json", balance())
    if calendar:
        (folder / "plan.ics").write_bytes(calendar)
    return result, calendar


if __name__ == "__main__":
    with (
        patch.object(api, "execute", instrument),
        patch.object(flow, "project", capture_projection),
    ):
        uvicorn.run(api.app, host="127.0.0.1", port=8011, access_log=False)
