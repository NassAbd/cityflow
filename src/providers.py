"""One bounded, synchronous provider session per mission."""

import json
import os
import re
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import RLock

import httpx
import openai
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError

from src import budget
from src.budget import Blocked

MODEL = "Qwen/Qwen3-30B-A3B-Instruct-2507"
NEBIUS = "https://api.tokenfactory.nebius.com/v1"
TAVILY = "https://api.tavily.com"
MAX_TOKENS = 65_000
MAX_CALLS = 9
MAX_WEB = 4
MISSION_CAPS = {"TOKENS": MAX_TOKENS, "CALLS": MAX_CALLS, "TAVILY": MAX_WEB}
TIMEOUTS = {"nebius": 30, "tavily": 20}
ENV_VARS = (
    "NEBIUS_API_KEY",
    "NEBIUS_GRANT_USD",
    "NEBIUS_GRANT_ONLY",
    "NEBIUS_CHECKED_AT",
    "NEBIUS_GRANT_EXPIRES",
    "NEBIUS_INPUT_USD_PER_M",
    "NEBIUS_OUTPUT_USD_PER_M",
    "TAVILY_API_KEY",
    "TAVILY_PAYGO_OFF",
    *(v[2] for v in budget.LIMITS.values()),
    *("CITYFLOW_MISSION_" + name for name in MISSION_CAPS),
    *(f"CITYFLOW_{name.upper()}_TIMEOUT" for name in TIMEOUTS),
)


def _mission_cap(metric: str) -> int:
    maximum = MISSION_CAPS[metric]
    raw = os.getenv("CITYFLOW_MISSION_" + metric, str(maximum))
    if not re.fullmatch(r"[0-9]{1,5}", raw) or int(raw) > maximum:
        raise Blocked("Plafond de mission invalide.")
    return int(raw)


def _timeout(service: str) -> float:
    maximum = TIMEOUTS[service]
    try:
        value = float(os.getenv(f"CITYFLOW_{service.upper()}_TIMEOUT", str(maximum)))
    except ValueError:
        raise Blocked(f"Délai invalide pour {service}.") from None
    if not 0 < value <= maximum:
        raise Blocked(f"Délai invalide pour {service}.")
    return value


class Grant(BaseModel):
    amount: Decimal = Field(gt=0, allow_inf_nan=False)
    checked: AwareDatetime
    expires: AwareDatetime | None
    input_rate: Decimal
    output_rate: Decimal


class Account(BaseModel):
    model_config = ConfigDict(strict=True)
    current_plan: str
    paygo_usage: int
    paygo_limit: int | None
    plan_usage: int = Field(ge=0)
    plan_limit: int = Field(gt=0)


class KeyQuota(BaseModel):
    model_config = ConfigDict(strict=True)
    usage: int = Field(ge=0)
    limit: int | None


def _grant() -> int:
    if os.getenv("NEBIUS_GRANT_ONLY") != "1":
        raise Blocked("Couverture exclusive par crédits Nebius non attestée.")
    expiry = os.getenv("NEBIUS_GRANT_EXPIRES", "")
    try:
        g = Grant.model_validate(
            {
                "amount": os.getenv("NEBIUS_GRANT_USD"),
                "checked": os.getenv("NEBIUS_CHECKED_AT"),
                "expires": None if expiry == "no-expiry" else expiry,
                "input_rate": os.getenv("NEBIUS_INPUT_USD_PER_M", "0.1"),
                "output_rate": os.getenv("NEBIUS_OUTPUT_USD_PER_M", "0.3"),
            }
        )
    except ValidationError:
        raise Blocked("Solde, tarifs ou dates de contrôle Nebius incomplets.") from None
    now = datetime.now(UTC)
    if not timedelta(0) <= now - g.checked <= timedelta(hours=1) or (
        g.expires and g.expires <= now + timedelta(minutes=2)
    ):
        raise Blocked("Contrôle du compte périmé ou expiration imminente.")
    if (g.input_rate, g.output_rate) != (Decimal("0.1"), Decimal("0.3")):
        raise Blocked("Les tarifs Nebius doivent être vérifiés.")
    # Keep half the verified grant untouched, in addition to the cumulative study cap.
    maximum, carry_over, _ = budget.LIMITS["usd"]
    new_allowance = int(min(g.amount, Decimal(1)) * budget.USD_UNITS / 2)
    return min(maximum, carry_over + new_allowance)


def _nebius_request(key: str, body: dict | None) -> dict:
    # Disable SDK retries and redirects. A reservation covers exactly one attempt.
    transport = openai.DefaultHttpxClient(trust_env=False, follow_redirects=False)
    with openai.OpenAI(
        api_key=key,
        base_url=NEBIUS,
        http_client=transport,
        organization="",
        project="",
        max_retries=0,
        timeout=_timeout("nebius"),
    ) as client:
        if body is None:
            return client.models.list().model_dump()
        return client.chat.completions.create(**body).model_dump(exclude_none=True)


def _tavily_request(key: str, action: str, body: dict | None) -> dict:
    with (
        httpx.Client(
            base_url=TAVILY,
            trust_env=False,
            follow_redirects=False,
            timeout=_timeout("tavily"),
            headers={"Authorization": "Bearer " + key},
        ) as client,
        client.stream(
            "GET" if body is None else "POST", "/" + action, json=body
        ) as response,
    ):
        response.raise_for_status()
        raw = bytearray()
        for chunk in response.iter_bytes():
            if len(raw) + len(chunk) > 2_000_000:
                raise Blocked("Réponse Tavily trop volumineuse.")
            raw.extend(chunk)
        obj = json.loads(raw)
    if not isinstance(obj, dict):
        raise Blocked("Réponse Tavily invalide.")
    return obj


def _quota(data: dict) -> int:
    try:
        account = Account.model_validate(data.get("account"))
        key = KeyQuota.model_validate(data.get("key"))
    except ValidationError:
        raise Blocked("Quota ou dépassement payant Tavily indéterminé.") from None
    if (
        account.current_plan.casefold() not in ("researcher", "free")
        or account.paygo_usage != 0
        or account.paygo_limit not in (0, None)
        or (account.paygo_limit is None and os.getenv("TAVILY_PAYGO_OFF") != "1")
    ):
        raise Blocked("Offre gratuite et dépassement désactivé non établis.")
    available = account.plan_limit - account.plan_usage
    if key.limit is not None:
        available = min(available, key.limit - key.usage)
    if available <= 0:
        raise Blocked("Quota gratuit Tavily épuisé.")
    return available


class Providers:
    def __init__(self) -> None:
        self.usage = {
            "calls": 0,
            "tokens_in": 0,
            "tokens_out": 0,
            "cost_usd": 0.0,
            "tavily_credits": 0,
            "tavily_reserved": 0,
        }
        self._tokens = 0
        self._catalog_key = ""
        self._web_key: tuple[str, str | None] = ("", None)
        self._web_verified_until = 0.0
        self._stopped: set[str] = set()
        self._lock = RLock()

    def _request(
        self, service: str, key: str, action: str, body: dict | None = None
    ) -> dict:
        self._stopped.add(service)
        try:
            if service == "nebius":
                result = _nebius_request(key, body)
            else:
                result = _tavily_request(key, action, body)
        except (openai.APIStatusError, httpx.HTTPStatusError) as exc:
            code = exc.response.status_code
            if code == 429:
                retry = exc.response.headers.get("Retry-After", "")
                seconds = int(retry) if re.fullmatch(r"\d{1,8}", retry) else 60
                budget.pause(service, max(60, seconds))
            raise Blocked(f"{service} a répondu HTTP {code}.") from None
        except (openai.APITimeoutError, httpx.TimeoutException, TimeoutError):
            budget.pause(service, 60)
            raise Blocked(f"Délai de réponse dépassé pour {service}.") from None
        except (
            openai.OpenAIError,
            httpx.HTTPError,
            OSError,
            ValueError,
            TypeError,
            AttributeError,
        ):
            raise Blocked(f"Réponse ou transport invalide pour {service}.") from None
        self._stopped.remove(service)
        return result

    def _check(self, service: str, remote: bool) -> dict:
        if service in self._stopped:
            raise Blocked(f"Service {service} interrompu pour cette mission.")
        key = os.getenv(service.upper() + "_API_KEY", "").strip()
        if not key:
            raise Blocked(f"Clé {service} absente.")
        _timeout(service)
        if service == "nebius":
            remaining = budget.reserve(service, grant=_grant())
            if (
                not all(remaining.values())
                or self.usage["calls"] >= _mission_cap("CALLS")
                or self._tokens >= _mission_cap("TOKENS")
            ):
                raise Blocked("Plafond Nebius atteint.")
            if remote and self._catalog_key != key:
                items = self._request(service, key, "models").get("data")
                if not isinstance(items, list) or not any(
                    isinstance(i, dict) and i.get("id") == MODEL for i in items
                ):
                    raise Blocked("Le modèle Nebius requis est indisponible.")
                self._catalog_key = key
        else:
            remaining = budget.reserve(service)
            if not remaining["credits"] or self.usage[
                "tavily_reserved"
            ] >= _mission_cap("TAVILY"):
                raise Blocked("Plafond Tavily atteint.")
            signature = (key, os.getenv("TAVILY_PAYGO_OFF"))
            if remote and (
                self._web_key != signature
                or time.monotonic() >= self._web_verified_until
            ):
                available = _quota(self._request(service, key, "usage"))
                self._web_key = signature
                # Only cache when the account could cover the entire local study.
                self._web_verified_until = time.monotonic() + (
                    60 if available >= 30 else 0
                )
        return remaining

    def _status(self, remote: bool) -> dict:
        result = {}
        with self._lock:
            for service in ("nebius", "tavily"):
                try:
                    left = self._check(service, remote)
                    result[service] = {
                        "ready": True,
                        "remaining": left,
                        "reason": "Accès vérifié."
                        if remote
                        else "Configuration locale valide, accès distant à vérifier.",
                    }
                except Blocked as exc:
                    result[service] = {"ready": False, "reason": str(exc)}
        return result

    def local_status(self) -> dict:
        """Local eligibility only, without contacting any provider."""
        return self._status(False)

    def preflight(self) -> dict:
        """Check model visibility and free quota independently. No inference."""
        return self._status(True)

    def chat(
        self,
        messages: list[dict],
        *,
        tools: list[dict] | None = None,
        response_format: dict | None = None,
        max_tokens: int = 512,
    ) -> dict:
        if type(max_tokens) is not int or not 1 <= max_tokens <= 1024:
            raise Blocked("Plafond de sortie Nebius invalide.")
        body = {
            "messages": messages,
            "model": MODEL,
            "max_tokens": max_tokens,
            "temperature": 0,
            "store": False,
        }
        if tools:
            body.update(tools=tools, tool_choice="auto")
        if response_format:
            body["response_format"] = response_format
        allowance = len(json.dumps(body, ensure_ascii=False).encode()) + 2048
        estimated = allowance + max_tokens
        with self._lock:
            if self._tokens + estimated > _mission_cap("TOKENS"):
                raise Blocked("Plafond de tokens de cette mission atteint.")
            self._check("nebius", True)
            budget.reserve(
                "nebius",
                tokens=estimated,
                units=allowance + 3 * max_tokens,
                grant=_grant(),
            )
            self._tokens += estimated
            self.usage["calls"] += 1
            reply = self._request("nebius", self._catalog_key, "chat", body)
            usage = reply.get("usage")
            a = usage.get("prompt_tokens") if isinstance(usage, dict) else None
            b = usage.get("completion_tokens") if isinstance(usage, dict) else None
            if (
                type(a) is not int
                or type(b) is not int
                or not 0 <= a <= allowance
                or not 0 <= b <= max_tokens
            ):
                self._stopped.add("nebius")
                raise Blocked("Compteurs de tokens Nebius absents ou hors enveloppe.")
            self.usage["tokens_in"] += a
            self.usage["tokens_out"] += b
            self.usage["cost_usd"] = (
                self.usage["tokens_in"] + 3 * self.usage["tokens_out"]
            ) / budget.USD_UNITS
            return reply

    def _web(self, action: str, payload: dict) -> dict:
        with self._lock:
            self._check("tavily", True)
            budget.reserve("tavily", web=True)
            self.usage["tavily_reserved"] += 1
            reply = self._request(
                "tavily", self._web_key[0], action, payload | {"include_usage": True}
            )
            usage = reply.get("usage")
            credits = usage.get("credits") if isinstance(usage, dict) else None
            if type(credits) is not int or credits not in (0, 1):
                self._stopped.add("tavily")
                raise Blocked("Compteur de crédits Tavily absent ou inattendu.")
            self.usage["tavily_credits"] += credits
            if not isinstance(reply.get("results"), list):
                self._stopped.add("tavily")
                raise Blocked("Résultats Tavily invalides.")
            reply["results"] = [
                hit
                for hit in reply["results"]
                if isinstance(hit, dict)
                and isinstance(hit.get("url"), str)
                and re.match(r"https://(?:www\.)?paris\.fr(?:/|$)", hit["url"])
                and (action == "search" or hit["url"] in payload["urls"])
            ]
            return reply

    def search(self, query: str) -> dict:
        if not 3 <= len(query.strip()) <= 300 or re.search(
            r"https?://|@|tvly-|bearer |[\r\n]", query, re.IGNORECASE
        ):
            raise Blocked("Requête de recherche refusée.")
        return self._web(
            "search",
            {
                "query": query,
                "search_depth": "basic",
                "include_domains": ["paris.fr"],
                "max_results": 3,
                "auto_parameters": False,
                "include_raw_content": False,
            },
        )

    def extract(self, url: str) -> dict:
        if not re.fullmatch(
            r"https://www\.paris\.fr/evenements/[\w-]+-[0-9]{1,10}/?", url
        ):
            raise Blocked(
                "Seules les fiches événementielles de la Ville de Paris sont admises."
            )
        return self._web("extract", {"urls": [url], "extract_depth": "basic"})
