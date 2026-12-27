"""One local SQLite ledger shared by all missions and worker processes."""

import os
import sqlite3
import time
from collections.abc import Generator
from contextlib import closing, contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path

LEDGER = Path(__file__).resolve().parents[1] / ".local/budget.sqlite3"
USD_UNITS = (
    10_000_000  # Units of $0.0000001. Per-token prices are integral in this unit.
)

# Each tuple gives the cumulative ceiling, carry-over after Phase 1.1, and optional override.
LIMITS = {
    "usd": (1_500_000, 1_053_386, "CITYFLOW_MAX_USD"),
    "calls": (245, 245, "CITYFLOW_MAX_CALLS"),
    "tokens": (1_400_000, 972_602, "CITYFLOW_MAX_TOKENS"),
    "credits": (30, 24, "CITYFLOW_MAX_TAVILY"),
}


class Blocked(RuntimeError):
    """Safe explanatory message, with no request body, credentials or account IDs."""


def _ceiling(metric: str) -> int:
    maximum, _, variable = LIMITS[metric]
    raw = os.getenv(variable)
    if raw is None:
        return maximum
    try:
        value = Decimal(raw)
        if not value.is_finite() or value < 0 or value > maximum:
            raise ValueError
        if metric == "usd":
            value *= USD_UNITS
        if value > maximum or value != value.to_integral_value():
            raise ValueError
        return int(value)
    except (ValueError, InvalidOperation):
        raise Blocked("Plafond budgétaire invalide.") from None


@contextmanager
def _transaction() -> Generator[sqlite3.Connection]:
    try:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(LEDGER, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "CREATE TABLE IF NOT EXISTS budget(metric TEXT PRIMARY KEY, spent INTEGER NOT NULL, ceiling INTEGER NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS cooldown(service TEXT PRIMARY KEY, until REAL NOT NULL)"
            )
            for metric, (_, initial, _) in LIMITS.items():
                db.execute(
                    "INSERT INTO budget VALUES(?,?,?) ON CONFLICT(metric) DO UPDATE SET ceiling=min(budget.ceiling,excluded.ceiling)",
                    (metric, initial, _ceiling(metric)),
                )
            yield db
    except (sqlite3.Error, OSError):
        raise Blocked("Registre budgétaire indisponible.") from None


def pause(service: str, seconds: int) -> None:
    with _transaction() as db:
        db.execute(
            "INSERT INTO cooldown VALUES(?,?) ON CONFLICT(service) DO UPDATE SET until=max(cooldown.until,excluded.until)",
            (service, time.time() + seconds),
        )


def reserve(
    service: str,
    *,
    tokens: int = 0,
    units: int = 0,
    grant: int | None = None,
    web: bool = False,
) -> dict:
    """Check all dimensions and debit them together, or debit nothing.

    Returning from the transaction before raising a cap error preserves any
    configured reduction even when the requested reservation fails.
    """
    if service not in ("nebius", "tavily") or tokens < 0 or units < 0:
        raise Blocked("Réservation budgétaire invalide.")
    if service == "nebius":
        charges = {"calls": int(tokens > 0), "tokens": tokens, "usd": units}
    else:
        charges = {"credits": int(web)}
    failure = None
    with _transaction() as db:
        if db.execute(
            "SELECT 1 FROM cooldown WHERE service=? AND until>?", (service, time.time())
        ).fetchone():
            failure = "Service temporairement suspendu après un incident réseau."
        remaining = {}
        for metric, spent, ceiling in db.execute(
            "SELECT metric,spent,ceiling FROM budget"
        ):
            if metric not in charges:
                continue
            if metric == "usd" and grant is not None:
                ceiling = min(ceiling, grant)
            remaining[metric] = max(0, ceiling - spent)
            if charges[metric] > remaining[metric]:
                failure = "Plafond global atteint pour " + service + "."
        if not failure:
            for metric, charge in charges.items():
                if charge:
                    db.execute(
                        "UPDATE budget SET spent=spent+? WHERE metric=?",
                        (charge, metric),
                    )
    if failure:
        raise Blocked(failure)
    if "usd" in remaining:
        remaining["usd"] /= USD_UNITS
    return remaining
