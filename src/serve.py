"""Interactive session for local manual trials. Credentials stay in the environment."""

import os
from collections.abc import Callable
from datetime import UTC, datetime

import uvicorn

from src import budget
from src.providers import Providers


def attest(ask: Callable[[str], str]) -> dict[str, str]:
    answer = ask(
        "Avez-vous vérifié le solde, les tarifs Nebius (0,10 et 0,30 USD par million), l’absence de paiements automatiques, de recharges et de dépassement payant sur les deux comptes ? Saisir oui pour confirmer. "
    )
    if answer.strip().lower() != "oui":
        raise SystemExit("Vérification requise. Utilisez la démo hors ligne.")
    amount = (
        ask("Montant en USD couvert par les crédits Nebius restants (sans clé API) ")
        .strip()
        .replace(",", ".")
    )
    expiry = ask(
        "Expiration vérifiée au format ISO avec fuseau, ou no-expiry si sans échéance "
    ).strip()
    return {
        "NEBIUS_GRANT_ONLY": "1",
        "TAVILY_PAYGO_OFF": "1",
        "NEBIUS_GRANT_USD": amount,
        "NEBIUS_GRANT_EXPIRES": expiry,
        "NEBIUS_CHECKED_AT": datetime.now(UTC).isoformat(),
    }


def main() -> None:
    if not os.getenv("NEBIUS_API_KEY"):
        raise SystemExit("Clé Nebius absente. Lancez le serveur avec le fichier privé.")
    if budget.reserve("nebius")["calls"] == 0:
        raise SystemExit(
            "Plafond Nebius atteint. Lancez la démonstration avec make demo."
        )
    os.environ.update(attest(input))
    os.environ.setdefault("CITYFLOW_RECORD_LIVE", "1")
    status = Providers().local_status()
    if not status["nebius"]["ready"]:
        raise SystemExit(status["nebius"]["reason"])
    if not status["tavily"]["ready"]:
        print(status["tavily"]["reason"])
    uvicorn.run(
        "src.api:app",
        host="127.0.0.1",
        port=int(os.getenv("CITYFLOW_PORT", "8000")),
        access_log=False,
    )


if __name__ == "__main__":
    main()
