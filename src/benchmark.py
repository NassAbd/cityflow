"""Aggregate recorded CityFlow judgments offline, without contacting any provider."""

import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parents[1] / "datasets"
LOT_NAMES = {"test": "0.1 test", "history": "0.2 regression", "final": "0.2 final"}
BOOLEANS = {"True": True, "False": False}
Row = dict[str, str]


def ratio(rows: list[Row], key: str) -> str:
    values = [BOOLEANS[row[key]] for row in rows if row.get(key)]
    return f"{sum(values)}/{len(values)}" if values else "—"


def aggregate(rows: list[Row], version: str) -> dict:
    """Null judgments have no denominator. A correct refusal still counts as a task."""
    plans = [row for row in rows if row["expected"] == "success"]
    refusals = [row for row in rows if row["expected"] != "success"]
    totals = {
        field: sum(int(row[field]) for row in rows)
        for field in ("calls", "tokens_in", "tokens_out")
    }
    usd = sum((Decimal(row["cost_usd"]) for row in rows), Decimal(0))
    if version == "0.2":
        # Historical tariff in USD per million prompt/completion tokens.
        expected = (
            totals["tokens_in"] * Decimal("0.10")
            + totals["tokens_out"] * Decimal("0.30")
        ) / 1_000_000
        if abs(usd - expected) > Decimal("0.000000001"):
            raise ValueError("Cost and token totals disagree")
    return {
        "intent": ratio(rows, "intent_ok"),
        "tasks": ratio(rows, "task_ok"),
        "plans": ratio(plans, "task_ok"),
        "refusals": ratio(refusals, "task_ok"),
        "constraints": ratio(rows, "constraints_ok"),
        "false": ratio(rows, "false_confirmation"),
        "evidence": ratio(rows, "evidence_ok"),
        "tools": ratio(rows, "tools_ok"),
        "conflicts": ratio(rows, "conflict_ok"),
        "recovery": ratio(rows, "recovery_ok"),
        "rescues": ratio(rows, "rescue_ok"),
        "activation": ratio(rows, "activated"),
        "simulated_reads": sum(int(row.get("web_calls", "0")) for row in rows),
        **totals,
        "median_ms": median(int(row["ms"]) for row in rows),
        "mean_usd": usd / len(rows),
    }


def summarize(directory: Path = DATA) -> dict[tuple[str, str], dict]:
    summaries = {}
    for version, lots, arms in [
        ("0.1", ("test",), "ABC"),
        ("0.2", ("history", "final"), "BCD"),
    ]:
        groups: dict[tuple[str, str], list[Row]] = defaultdict(list)
        with (directory / f"phase-{version}.csv").open(
            encoding="utf-8", newline=""
        ) as stream:
            for row in csv.DictReader(stream):
                lot = row.get("lot", "test")
                arm = row.get("approach") or row["arm"]
                if (
                    lot not in lots
                    or arm not in arms
                    or row.get("measured", "True") != "True"
                ):
                    raise ValueError("Unexpected or unmeasured trial")
                groups[lot, arm].append(row)
        for lot in lots:
            prefix = "F" if lot == "final" else "T"
            expected = {f"{prefix}{i:02}" for i in range(1, 21)}
            for arm in arms:
                rows = groups[lot, arm]
                ids = {r.get("case_id") or r["id"] for r in rows}
                if ids != expected or len(rows) != len(ids):
                    raise ValueError(f"{lot} {arm}: expected each trial exactly once")
                summaries[LOT_NAMES[lot], arm] = aggregate(rows, version)
    return summaries


def main() -> None:
    print("Historical scores on synthetic catalogs. Recorded model calls only.")
    print("0.1 A deterministic, B/C local Qwen2.5 3B via Ollama")
    print("0.2 B/C/D Qwen3-30B-A3B-Instruct-2507 via Nebius")
    results = summarize()
    for title, fields in [
        (
            "Correct judgments",
            [
                "intent",
                "tasks",
                "plans",
                "refusals",
                "constraints",
                "false",
                "evidence",
                "tools",
            ],
        ),
        (
            "Adaptive cases",
            ["conflicts", "recovery", "rescues", "activation", "simulated_reads"],
        ),
        (
            "Attributed model usage",
            ["calls", "tokens_in", "tokens_out", "median_ms", "mean_usd"],
        ),
    ]:
        print(f"\n{title}")
        widths = {key: 13 if key == "mean_usd" else max(8, len(key)) for key in fields}
        header = " ".join(key.rjust(widths[key]) for key in fields)
        print(f"{'Phase and lot':<16} Arm  {header}")
        for (lot, arm), metrics in results.items():
            cells = []
            for key in fields:
                value = metrics[key]
                if key == "mean_usd":
                    cells.append(f"{value:13.9f}")
                else:
                    cells.append(str(value).rjust(widths[key]))
            print(f"{lot:<16} {arm}    " + " ".join(cells))
    print(
        "\nFalse counts unsupported confirmations. Costs include the shared extraction in each arm."
    )


if __name__ == "__main__":
    main()
