"""One independent check against the public routing service for the released itinerary."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from src.tools.public import Public

root = Path(__file__).parent
segments = json.loads((root / "A-standard/trace.json").read_text())["segments"]
records = json.loads((root / "A-standard/public.json").read_text())
points = {
    str(row["id"]): row["lat_lon"]
    for rec in records.values()
    for row in rec["data"].get("results", [])
}
with TemporaryDirectory() as tmp:
    api = Public(Path(tmp) / "cold.sqlite3", live=True)
    points["Châtelet"] = api.anchor()
    verdict = []
    for s in segments:
        if s["type"] == "trajet":
            a, b = (points[s[k].split("-")[0]] for k in ("a", "b"))
            route = api.route(a, b)
            verdict.append(
                {
                    "a": s["a"],
                    "b": s["b"],
                    "route": route,
                    "identical": route["duration"] == s["seconds_engine"]
                    and route["distance"] == s["distance_m"],
                }
            )
    print(verdict)
    output = root / "ign.json"
    with output.open("x") as f:
        json.dump(
            {"routes": verdict, "journal": api.journal}, f, ensure_ascii=False, indent=2
        )
