"""Select the first date with a natural choice; never inspect or select final activities."""

import json
from datetime import date, time
from pathlib import Path

from src.agent.contracts import Draft
from src.flow import Mission
from src.schema import Request
from src.tools.public import Public

root = Path(__file__).parent
rows = []
for day in (
    "2027-01-09",
    "2027-01-10",
    "2027-01-16",
    "2027-01-17",
    "2027-01-23",
    "2027-01-24",
    "2027-01-30",
):
    m = Mission(
        "screen",
        Request(prompt="Exposition et concert", origin="live", mode="agentic"),
        lambda _: None,
    )
    m.intent = Draft(
        day=date.fromisoformat(day),
        start=time(8),
        end=time(23),
        goals=["exposition", "concert"],
        origin="Châtelet",
        destination="Châtelet",
        modes=["marche"],
        max_eur=0,
        min_minutes=None,
        preferences=[],
        timezone="Europe/Paris",
    )
    m.day = day
    m.api = Public(Path(".local/public.sqlite3"), live=True)
    for page in range(3):
        m.discover()
        m.verify()
        opts = m.choices()
        rows.append(
            {
                "day": day,
                "page": page + 1,
                "missing": m.missing(),
                "options": [o.name for o in opts],
            }
        )
        if m.batch() or len(opts) != 1 or opts[0].name != "next_page":
            break
    if not m.batch() and len(opts) > 1:
        break
print(rows)
(root / "screen.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
