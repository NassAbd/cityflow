"""Reconcile the archived UI output, provider counters and SQLite deltas."""

import csv
import json
from decimal import Decimal
from pathlib import Path

from icalendar import Calendar

ROOT = Path(__file__).parent


def read(p):
    return json.loads(p.read_text())


def money(n):
    return format(Decimal(str(n)), "f").replace(".", ",") + " $"


def main():
    rows = []
    ids = set()
    for folder in sorted(ROOT.glob("*-*")):
        if not (folder / "trace.json").is_file():
            continue
        case, mode = folder.name.split("-")
        golden = read(ROOT / "cases.json")[case]
        d = read(folder / "trace.json")
        u = d["usage"]
        before = read(folder / "start.json")
        after = read(folder / "end.json")
        assert d["id"] == before["id"] and d["id"] not in ids
        ids.add(d["id"])
        delta = {k: v[0] - before["balances"][k][0] for k, v in after.items()}
        assert delta["calls"] == u["calls"] and delta["credits"] == u["tavily_reserved"]
        assert (u["tokens_in"] + 3 * u["tokens_out"]) / 1e7 == u["cost_usd"]
        assert delta["tokens"] >= u["tokens_in"] + u["tokens_out"]
        assert delta["usd"] / 1e7 >= u["cost_usd"]
        tools = sum(s["kind"] == "tool" for s in d["steps"])
        assert tools == d["tool_calls"]
        assert all(s["ms"] >= 0 and s["status"] != "pending" for s in d["steps"])
        assert sum(s["ms"] for s in d["steps"]) <= d["time_ms"] + len(d["steps"])
        prop = d["intent"]
        assert all(prop[k] == golden[k] for k in ("day", "goals"))
        assert (
            prop["start"][:5] == golden["start"]
            and prop["end"][:5] == golden["end"]
            and prop["return_before"] == golden["strict"]
        )
        assert (
            prop["modes"] == ["marche"]
            and prop["origin"] == prop["destination"] == "Châtelet"
            and prop["max_eur"] == 0
            and prop["min_minutes"] is None
            and not prop["preferences"]
        )
        raw = json.loads(read(folder / "model-1.json")["response"]["content"])
        faithful = (
            all(raw[k] == golden[k] for k in ("goals", "day", "start", "end"))
            and raw["issue"] == "supported"
        )
        icspath = folder / "plan.ics"
        assert icspath.exists() == (d["status"] == "success")
        if icspath.exists():
            events = Calendar.from_ical(icspath.read_bytes()).walk("VEVENT")
            assert (
                len(events)
                == len(d["segments"])
                == len({str(e["UID"]) for e in events})
            )
            for e, s in zip(events, d["segments"], strict=True):
                assert (
                    e.decoded("dtstart").isoformat() == s["start"]
                    and e.decoded("dtend").isoformat() == s["end"]
                )
                if s["id"]:
                    assert s["url"] == str(e["URL"]) and s["cents"] == 0
                    assert all(
                        p["status"] == "Verified"
                        for p in s["proofs"]
                        if p["label"]
                        in (
                            "Lieu",
                            "Tarif",
                            "Accès",
                            "Public",
                            "Date et heures locales",
                        )
                    )
        later = ROOT / (case + "-standard") / "comparison.txt"
        text = (
            later.read_text()
            .split("\nStandard\n", 1)[1]
            .split("\nAgentique\n")[int(mode == "agentic")]
        )
        ms = d["time_ms"]
        elapsed = (
            str(ms) + " ms"
            if ms < 1000
            else f"{ms / 1000:.2f}".replace(".", ",") + " s"
        )
        for value in [
            elapsed,
            money(u["cost_usd"]),
            f"{u['calls']} / {tools}",
            f"{u['tokens_in']} / {u['tokens_out']}",
            d["message"],
            f"Crédits Tavily\n{u['tavily_credits']}",
        ]:
            assert value in text, (folder, value)
        if mode == "agentic":
            panel = (folder / "panel.txt").read_text()
            for value in [
                d["id"],
                d["model"],
                f"{u['tavily_credits']} / {u['tavily_reserved']}",
                *(s["summary"] for s in d["steps"]),
            ]:
                assert value in panel, value
        pair = ROOT / (case + ("-agentic" if mode == "standard" else "-standard"))
        snap = read(folder / "public.json")
        other = read(pair / "public.json")
        assert set(snap) == set(other) and all(
            rec["data"] == other[k]["data"] for k, rec in snap.items()
        )
        rows.append(
            dict(
                case=case,
                mode=mode,
                status=d["status"],
                raw_fields_exact=faithful,
                intent_exact=True,
                activated=d["activated"],
                fallback=bool(d["trigger"]),
                decisions=sum(
                    bool(s["action"]) and s["tool"] == "select_tool" for s in d["steps"]
                ),
                recovered=d["recovered"],
                new_web_sessions=sum(
                    "désormais vérifiée" in s["summary"]
                    and not s["summary"].startswith("0 ")
                    for s in d["steps"]
                ),
                tools=tools,
                errors=sum(s["status"] == "error" for s in d["steps"]),
                ms=ms,
                ics=icspath.exists(),
                reserved_tokens=delta["tokens"],
                reserved_usd=delta["usd"] / 1e7,
                **u,
            )
        )
    with (ROOT / "results.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(
        "Reconciled",
        len(rows),
        "independent IDs",
        {
            k: sum(Decimal(str(r[k])) for r in rows)
            for k in (
                "calls",
                "tokens_in",
                "tokens_out",
                "tavily_credits",
                "tavily_reserved",
                "cost_usd",
                "reserved_usd",
            )
        },
    )


if __name__ == "__main__":
    main()
