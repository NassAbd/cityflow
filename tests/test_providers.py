"""Offline checks. All credentials, remote usage and completions here are synthetic."""

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from src import budget, providers
from src.providers import MODEL, Blocked, Providers

PROMPT = [{"role": "user", "content": "Essai synthétique"}]
EVENT = "https://www.paris.fr/evenements/example-123"
QUOTA = {
    "account": {
        "current_plan": "Researcher",
        "paygo_limit": 0,
        "paygo_usage": 0,
        "plan_limit": 1000,
        "plan_usage": 120,
    },
    "key": {"limit": None, "usage": 2},
}


@pytest.fixture
def offline(tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "LEDGER", tmp_path / "test.sqlite3")
    # Simulate the opening of the manual trials in an isolated ledger.
    with sqlite3.connect(budget.LEDGER) as db:
        db.execute(
            "CREATE TABLE budget(metric TEXT PRIMARY KEY, spent INTEGER NOT NULL, ceiling INTEGER NOT NULL)"
        )
        db.executemany(
            "INSERT INTO budget VALUES(?,?,?)",
            [
                ("usd", 1_007_894, 1_500_000),
                ("calls", 235, 245),
                ("tokens", 932_390, 1_400_000),
                ("credits", 20, 30),
            ],
        )
    for name in providers.ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(
        providers, "_nebius_request", lambda *a: pytest.fail("unexpected network call")
    )
    monkeypatch.setattr(
        providers, "_tavily_request", lambda *a: pytest.fail("unexpected network call")
    )
    return Providers()


@pytest.fixture
def configured(offline, monkeypatch):
    for k, v in {
        "NEBIUS_API_KEY": "synthetic-key",
        "TAVILY_API_KEY": "synthetic-key",
        "CITYFLOW_MAX_USD": "0.15",
        "CITYFLOW_MAX_CALLS": "245",
        "CITYFLOW_MAX_TOKENS": "1400000",
        "CITYFLOW_MAX_TAVILY": "30",
        "CITYFLOW_TAVILY_FREE_ONLY": "1",
    }.items():
        monkeypatch.setenv(k, v)
    return offline


def model_stub(key, body):
    if body is None:
        return {"data": [{"id": MODEL}]}
    return {
        "choices": [{"message": {"content": "ok"}}],
        "usage": {"prompt_tokens": 20, "completion_tokens": 12},
    }


def web_stub(key, action, body):
    if action == "usage":
        return QUOTA
    return {"results": [], "usage": {"credits": int(action == "search")}}


def test_missing_credentials_do_not_send_requests(offline):
    assert not any(r["ready"] for r in offline.preflight().values())
    with pytest.raises(Blocked):
        offline.chat(PROMPT)
    with pytest.raises(Blocked):
        offline.search("Paris exposition")
    assert offline.usage == {
        "calls": 0,
        "tokens_in": 0,
        "tokens_out": 0,
        "cost_usd": 0.0,
        "tavily_credits": 0,
        "tavily_reserved": 0,
    }


def test_local_status_never_contacts_providers(configured):
    status = configured.local_status()
    assert status["nebius"]["remaining"]["calls"] == 10
    assert status["nebius"]["remaining"]["tokens"] == 467610
    assert status["nebius"]["remaining"]["usd"] == 0.0492106
    assert status["tavily"]["remaining"]["credits"] == 10
    assert "synthetic-key" not in json.dumps(status)


def test_only_keys_allow_generation_search_and_extraction(offline, monkeypatch):
    monkeypatch.setenv("NEBIUS_API_KEY", "synthetic")
    monkeypatch.setenv("TAVILY_API_KEY", "synthetic")
    monkeypatch.setattr(providers, "_nebius_request", model_stub)
    calls = []

    def record(*args):
        calls.append(args[1])
        return web_stub(*args)

    monkeypatch.setattr(providers, "_tavily_request", record)
    offline.chat(PROMPT)
    offline.search("Paris exposition")
    offline.extract(EVENT)
    assert calls == ["search", "extract"]
    assert offline.usage["calls"] == 1
    assert offline.usage["tavily_reserved"] == 2


def test_missing_model(configured, monkeypatch):
    monkeypatch.setattr(providers, "_nebius_request", lambda key, p: {"data": []})
    with pytest.raises(Blocked, match="modèle"):
        configured.chat(PROMPT)
    assert configured.usage["calls"] == 0


def test_count_generations_and_keep_reservations_separate(configured, monkeypatch):
    monkeypatch.setattr(providers, "_nebius_request", model_stub)
    calls = []

    def record(*args):
        calls.append(args[1])
        return web_stub(*args)

    monkeypatch.setattr(providers, "_tavily_request", record)
    assert all(r["ready"] for r in configured.preflight().values())
    configured.chat(PROMPT)
    configured.search("Paris exposition")
    for _ in range(3):
        configured.extract(EVENT)
    with pytest.raises(Blocked):
        configured.extract(EVENT)
    assert calls == ["usage", "search", "extract", "extract", "extract"]
    assert configured.usage == {
        "calls": 1,
        "tokens_in": 20,
        "tokens_out": 12,
        "cost_usd": 0.0000056,
        "tavily_credits": 1,
        "tavily_reserved": 4,
    }
    assert Providers().local_status()["nebius"]["remaining"]["calls"] == 9


def test_study_caps_are_shared_and_atomic(configured, monkeypatch):
    monkeypatch.setattr(providers, "_nebius_request", model_stub)

    def generate(_):
        try:
            Providers().chat(PROMPT)
        except Blocked:
            return False
        return True

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(generate, range(12))) == 10
    assert not configured.local_status()["nebius"]["ready"]


def test_failed_reservation_preserves_usage_across_config_changes(
    configured, monkeypatch
):
    monkeypatch.setenv("CITYFLOW_MAX_TOKENS", "932391")
    monkeypatch.setattr(providers, "_nebius_request", model_stub)
    with pytest.raises(Blocked):
        configured.chat(PROMPT)
    monkeypatch.delenv("CITYFLOW_MAX_TOKENS")
    after = Providers().local_status()["nebius"]["remaining"]
    assert after == {"calls": 10, "usd": 0.0492106}


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost",
        EVENT + "?q=x",
        EVENT + "#secret",
        "https://www.paris.fr.evil/evenements/page-1",
        "https://www.paris.fr/",
    ],
)
def test_extract_allows_only_canonical_event_pages(configured, url):
    with pytest.raises(Blocked):
        configured.extract(url)
    assert configured.usage["tavily_reserved"] == 0


@pytest.mark.parametrize("key_value", [1, 80])
def test_paid_overage_blocked_in_personal_free_mode(configured, monkeypatch, key_value):
    def usage(key, action, body):
        assert action == "usage"
        return QUOTA | {"account": QUOTA["account"] | {"paygo_limit": key_value}}

    monkeypatch.setattr(providers, "_tavily_request", usage)
    with pytest.raises(Blocked):
        configured.search("Paris atelier")
    assert configured.usage["tavily_reserved"] == 0


@pytest.mark.parametrize("reason", ["timeout", "429"])
def test_failure_keeps_charge_and_only_stops_affected_provider(
    configured, monkeypatch, reason
):
    def fail(key, action, body):
        if action == "usage":
            return QUOTA
        if reason == "timeout":
            raise httpx.ReadTimeout("synthetic-key")
        response = httpx.Response(
            429, request=httpx.Request("POST", "https://api.tavily.com/search")
        )
        raise httpx.HTTPStatusError(
            "synthetic-key", request=response.request, response=response
        )

    monkeypatch.setattr(providers, "_tavily_request", fail)
    monkeypatch.setattr(providers, "_nebius_request", model_stub)
    with pytest.raises(Blocked) as exc:
        configured.search("Paris concert")
    assert "synthetic-key" not in str(exc.value)
    assert configured.usage["tavily_reserved"] == 1
    assert not Providers().local_status()["tavily"]["ready"]
    configured.chat(PROMPT)


@pytest.mark.parametrize(
    ("service", "code"), [("nebius", 402), ("tavily", 432), ("tavily", 433)]
)
def test_provider_credit_errors_keep_reservation_and_hide_remote_body(
    configured, monkeypatch, service, code
):
    def refused(*args):
        if service == "nebius" and args[1] is None:
            return model_stub(*args)
        if service == "tavily" and args[1] == "usage":
            return QUOTA
        response = httpx.Response(
            code, request=httpx.Request("POST", "https://example.invalid")
        )
        raise httpx.HTTPStatusError(
            "synthetic-key", request=response.request, response=response
        )

    monkeypatch.setattr(providers, "_" + service + "_request", refused)
    with pytest.raises(Blocked, match=f"HTTP {code}") as error:
        if service == "nebius":
            configured.chat(PROMPT)
        else:
            configured.search("Paris exposition")
    assert "synthetic-key" not in str(error.value)
    assert configured.usage["calls"] + configured.usage["tavily_reserved"] == 1


def test_sdk_sends_the_selected_model_to_nebius_only(monkeypatch):
    # The OpenAI client uses its own HTTP transport. Replace the transport, keeping the SDK.
    import httpx2
    from openai import DefaultHttpxClient

    visited = []

    def handle(request):
        visited.append(str(request.url))
        if request.method == "GET":
            return httpx2.Response(
                200,
                json={
                    "data": [
                        {
                            "id": MODEL,
                            "object": "model",
                            "created": 0,
                            "owned_by": "synthetic",
                        }
                    ],
                    "object": "list",
                },
            )
        payload = json.loads(request.content)
        assert payload["model"] == MODEL
        assert payload["store"] is False
        return httpx2.Response(
            200,
            json={
                "id": "response",
                "object": "chat.completion",
                "created": 0,
                "model": MODEL,
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "ok"},
                    }
                ],
                "usage": {
                    "prompt_tokens": 12,
                    "completion_tokens": 1,
                    "total_tokens": 13,
                },
            },
        )

    monkeypatch.setattr(
        providers.openai,
        "DefaultHttpxClient",
        lambda **options: DefaultHttpxClient(
            transport=httpx2.MockTransport(handle), **options
        ),
    )
    assert providers._nebius_request("synthetic", None)["data"][0]["id"] == MODEL
    reply = providers._nebius_request(
        "synthetic",
        {"model": MODEL, "messages": PROMPT, "max_tokens": 20, "store": False},
    )
    assert reply["usage"]["prompt_tokens"] == 12
    assert visited == [
        providers.NEBIUS + "/models",
        providers.NEBIUS + "/chat/completions",
    ]


def test_unknown_consume_and_no_automatic_retry(configured, monkeypatch):
    def missing_counters(key, body):
        return model_stub(key, body) if body is None else {"choices": []}

    monkeypatch.setattr(providers, "_nebius_request", missing_counters)
    with pytest.raises(Blocked, match="Compteurs"):
        configured.chat(PROMPT)
    with pytest.raises(Blocked, match="interrompu"):
        configured.chat(PROMPT)
    assert configured.usage["calls"] == 1
    assert Providers().local_status()["nebius"]["remaining"]["calls"] == 9


def test_reduced_quota_requires_a_fresh_check(configured, monkeypatch):
    checks = []

    def limited(key, action, body):
        if action == "usage":
            checks.append(action)
            return QUOTA | {"key": {"limit": 5, "usage": 3 + len(checks)}}
        return web_stub(key, action, body)

    monkeypatch.setattr(providers, "_tavily_request", limited)
    configured.search("Paris exposition")
    with pytest.raises(Blocked, match="épuisé"):
        configured.search("Paris concert")
    assert configured.usage["tavily_reserved"] == 1


def test_only_verified_domains_returned(configured, monkeypatch):
    def unexpected_sites(key, action, body):
        if action == "usage":
            return QUOTA
        if action == "search":
            assert body["include_domains"] == ["paris.fr"]
        return {
            "results": [
                {"url": "https://www.paris.fr.example.invalid/evenements/example-123"},
                {"url": EVENT},
                {"url": "https://www.paris.fr/"},
            ],
            "usage": {"credits": 1},
        }

    monkeypatch.setattr(providers, "_tavily_request", unexpected_sites)
    assert len(configured.search("Visite à Paris")["results"]) == 2
    assert configured.extract(EVENT)["results"] == [{"url": EVENT}]


@pytest.mark.parametrize(
    ("name", "value", "service"),
    [
        ("CITYFLOW_MISSION_CALLS", "0", "nebius"),
        ("CITYFLOW_MISSION_CALLS", "10", "nebius"),
        ("CITYFLOW_MISSION_TOKENS", "65001", "nebius"),
        ("CITYFLOW_MISSION_TAVILY", "-1", "tavily"),
        ("CITYFLOW_MISSION_TAVILY", "5", "tavily"),
        ("CITYFLOW_NEBIUS_TIMEOUT", "0", "nebius"),
        ("CITYFLOW_NEBIUS_TIMEOUT", "30.1", "nebius"),
        ("CITYFLOW_TAVILY_TIMEOUT", "NaN", "tavily"),
        ("CITYFLOW_TAVILY_TIMEOUT", "21", "tavily"),
    ],
)
def test_invalid_or_disabled_only_blocks_that_service(
    configured, monkeypatch, name, value, service
):
    monkeypatch.setenv(name, value)
    status = configured.local_status()
    assert not status[service]["ready"]
    assert sum(s["ready"] for s in status.values()) == 1
    with pytest.raises(Blocked):
        if service == "nebius":
            configured.chat(PROMPT)
        else:
            configured.search("Paris exposition")
    assert configured.usage["calls"] == configured.usage["tavily_reserved"] == 0


@pytest.mark.parametrize(
    ("name", "value"),
    [("CITYFLOW_MISSION_CALLS", "1"), ("CITYFLOW_MISSION_TOKENS", "4000")],
)
def test_mission_limits_count_reservations_then_reset(
    configured, monkeypatch, name, value
):
    monkeypatch.setenv(name, value)
    monkeypatch.setenv("CITYFLOW_MISSION_TAVILY", "1")
    monkeypatch.setattr(providers, "_nebius_request", model_stub)
    monkeypatch.setattr(providers, "_tavily_request", web_stub)
    configured.chat(PROMPT)
    configured.extract(EVENT)
    with pytest.raises(Blocked):
        configured.chat(PROMPT)
    with pytest.raises(Blocked):
        configured.search("Paris atelier")
    assert configured.usage["calls"] == configured.usage["tavily_reserved"] == 1
    second = Providers()
    second.chat(PROMPT)
    second.search("Paris atelier")
    remaining = second.local_status()
    assert not remaining["tavily"]["ready"]
    assert budget.reserve("tavily")["credits"] == 8
    assert budget.reserve("nebius")["calls"] == 8


def test_timeouts_reach_real_clients_without_network(monkeypatch):
    import httpx2
    from openai import DefaultHttpxClient

    def nebius(request):
        assert request.extensions["timeout"]["read"] == 2.5
        return httpx2.Response(200, json={"data": [], "object": "list"})

    def tavily(request):
        assert request.extensions["timeout"]["read"] == 3.5
        return httpx.Response(200, json=QUOTA)

    client = httpx.Client
    monkeypatch.setenv("CITYFLOW_NEBIUS_TIMEOUT", "2.5")
    monkeypatch.setenv("CITYFLOW_TAVILY_TIMEOUT", "3.5")
    monkeypatch.setattr(
        providers.openai,
        "DefaultHttpxClient",
        lambda **kw: DefaultHttpxClient(transport=httpx2.MockTransport(nebius), **kw),
    )
    assert providers._nebius_request("synthetic", None)["data"] == []
    monkeypatch.setattr(
        providers.httpx,
        "Client",
        lambda **kw: client(transport=httpx.MockTransport(tavily), **kw),
    )
    assert providers._tavily_request("synthetic", "usage", None) == QUOTA
