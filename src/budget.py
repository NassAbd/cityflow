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

LIMITS = {
    "usd": "CITYFLOW_MAX_USD",
    "calls": "CITYFLOW_MAX_CALLS",
    "tokens": "CITYFLOW_MAX_TOKENS",
    "credits": "CITYFLOW_MAX_TAVILY",
}

# Legacy registries require a non-null SQLite ceiling.
UNLIMITED = -1


class Blocked(RuntimeError):
    """Safe explanatory message, with no request body, credentials or account IDs."""


def _ceiling(metric: str) -> int:
    raw = os.getenv(LIMITS[metric])
    if raw is None:
        return UNLIMITED
    try:
        value = Decimal(raw)
        if not value.is_finite() or not 0 <= value <= 2**53 - 1:
            raise ValueError
        if metric == "usd":
            value *= USD_UNITS
        if value > 2**53 - 1 or value != value.to_integral_value():
            raise ValueError
        return int(value)
    except (ValueError, InvalidOperation):
        raise Blocked("Plafond budgétaire invalide.") from None


@contextmanager
def _transaction() -> Generator[sqlite3.Connection]:
    try:
        LEDGER.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with closing(sqlite3.connect(LEDGER, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "CREATE TABLE IF NOT EXISTS budget(metric TEXT PRIMARY KEY, spent INTEGER NOT NULL, ceiling INTEGER NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS cooldown(service TEXT PRIMARY KEY, until REAL NOT NULL)"
            )
            for metric in LIMITS:
                db.execute(
                    "INSERT INTO budget VALUES(?,0,?) ON CONFLICT(metric) DO UPDATE SET ceiling=excluded.ceiling WHERE budget.ceiling != excluded.ceiling",
                    (metric, _ceiling(metric)),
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
    web: bool = False,
) -> dict:
    """Atomically reserve usage. Return headroom for configured limits only."""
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
            if metric not in charges or ceiling == UNLIMITED:
                continue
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


def main() -> None:
    try:
        with _transaction() as db:
            for metric, spent, ceiling in db.execute(
                "SELECT metric,spent,ceiling FROM budget ORDER BY metric"
            ):
                used = f"{spent / USD_UNITS:.7f}" if metric == "usd" else str(spent)
                limit = "sans plafond global"
                if ceiling != UNLIMITED:
                    limit = (
                        f"{ceiling / USD_UNITS:.7f}"
                        if metric == "usd"
                        else str(ceiling)
                    )
                print(f"{metric}: {used} / {limit}")
    except Blocked as exc:
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()
