"""One local SQLite ledger shared by all missions and worker processes."""

import argparse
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

# Defaults apply only to inserts in a new installation.
LIMITS = {
    "usd": (400_000, "CITYFLOW_MAX_USD"),
    "calls": (30, "CITYFLOW_MAX_CALLS"),
    "tokens": (200_000, "CITYFLOW_MAX_TOKENS"),
    "credits": (6, "CITYFLOW_MAX_TAVILY"),
}


class Blocked(RuntimeError):
    """Safe explanatory message, with no request body, credentials or account IDs."""


def _ceiling(metric: str) -> int:
    default, variable = LIMITS[metric]
    raw = os.getenv(variable)
    if raw is None:
        return default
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
            for metric, (_, variable) in LIMITS.items():
                db.execute(
                    "INSERT INTO budget VALUES(?,0,?) ON CONFLICT(metric) DO UPDATE SET ceiling=min(budget.ceiling,excluded.ceiling) WHERE ?",
                    (metric, _ceiling(metric), variable in os.environ),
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


def raise_ceiling(metric: str, previous: int, approved: int) -> None:
    """Apply one explicit local authorization without altering reservations."""
    if metric not in LIMITS or not 0 <= previous < approved <= 2**53 - 1:
        raise Blocked("Relèvement du plafond invalide.")
    with _transaction() as db:
        changed = db.execute(
            "UPDATE budget SET ceiling=? WHERE metric=? AND ceiling=?",
            (approved, metric, previous),
        )
        if changed.rowcount != 1:
            raise Blocked("Le plafond a changé. Vérifiez le registre.")


def attested_grant(checked: str, allowance: int) -> int:
    """Anchor a verified remaining grant to a single persistent opening balance."""
    with _transaction() as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS grant_session(checked TEXT PRIMARY KEY, opening INTEGER NOT NULL)"
        )
        db.execute(
            "INSERT OR IGNORE INTO grant_session SELECT ?,spent FROM budget WHERE metric='usd'",
            (checked,),
        )
        opening = db.execute(
            "SELECT opening FROM grant_session WHERE checked=?", (checked,)
        ).fetchone()[0]
        return opening + allowance


def main() -> None:
    parser = argparse.ArgumentParser(description="Local CityFlow reservation ledger")
    parser.add_argument(
        "--raise-calls", nargs=2, type=int, metavar=("CURRENT", "APPROVED")
    )
    args = parser.parse_args()
    try:
        if args.raise_calls:
            raise_ceiling("calls", *args.raise_calls)
        with _transaction() as db:
            for metric, spent, ceiling in db.execute(
                "SELECT metric,spent,ceiling FROM budget ORDER BY metric"
            ):
                if metric == "usd":
                    print(
                        f"{metric}: {spent / USD_UNITS:.7f} / {ceiling / USD_UNITS:.7f}"
                    )
                else:
                    print(f"{metric}: {spent} / {ceiling}")
    except Blocked as exc:
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()
