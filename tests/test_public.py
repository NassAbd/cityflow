"""Public REST regression tests. Real replay files and isolated HTTP fixtures."""

import json
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest

from src.agent.contracts import Draft
from src.tools.inputs import expand, inspect
from src.tools.public import Public, PublicError

ANCHOR = {"lon": 2.346758, "lat": 48.857614}
END = {"lon": 2.340481, "lat": 48.872592}
WALK = {
    "distanceUnit": "meter",
    "timeUnit": "second",
    "profile": "pedestrian",
    "distance": 400,
    "duration": 390,
    "resourceVersion": "demo",
}


@pytest.mark.parametrize(
    ("mission", "day", "goals", "ids", "pages"),
    [
        ("M1", "2027-02-06", ["culture", "culture"], ["128326-0", "126632-0"], 3),
        ("M3", "2027-01-29", ["concert"], ["92345-0"], 1),
    ],
)
def test_replay(
    mission: str, day: str, goals: list[str], ids: list[str], pages: int
) -> None:
    public = Public(Path("records") / mission / "public.json")
    req = Draft.model_validate(
        {
            "day": day,
            "timezone": "Europe/Paris",
            "start": "09:00",
            "end": "22:00",
            "origin": "Châtelet",
            "destination": "Châtelet",
            "goals": goals,
            "max_eur": 0,
            "modes": ["marche"],
            "min_minutes": None,
            "preferences": [],
        }
    )
    rows = {}
    for page in range(pages):
        events, more = public.page(day, page)
        assert more == (page < pages - 1)
        rows.update(expand(events, req))
    anchor = public.anchor()
    for key in ids:
        activity, proof = inspect(key, rows[key], "2026-12-26T16:00:00+00:00")
        assert activity and proof["status"] == "Verified"
        assert public.route(anchor, rows[key]["lat_lon"])["duration"] > 0
        anchor = rows[key]["lat_lon"]
    assert public.route(anchor, public.anchor())["profile"] == "pedestrian"
    assert public.n == 0


def test_replay_never_calls_network(tmp_path: Path) -> None:
    with patch("src.tools.public.httpx.stream") as network:
        with pytest.raises(PublicError, match="replay_miss"):
            Public(tmp_path / "absent.json").anchor()
        network.assert_not_called()


def test_shared_ttl_cache(tmp_path: Path) -> None:
    clock = 1_800_000_000
    with (
        patch(
            "src.tools.public.httpx.stream",
            side_effect=lambda *a, **k: nullcontext(httpx.Response(200, json=WALK)),
        ) as network,
        patch("src.tools.public.time.time", return_value=clock) as ts,
    ):
        path = tmp_path / "shared.sqlite3"
        api = Public(path, live=True)
        assert api.route(ANCHOR, END) == WALK
        second = Public(path, live=True)
        assert second.route(ANCHOR, END) == WALK
        assert second.cache_hits == 1
        ts.return_value = clock + 86401
        second.route(ANCHOR, END)
        assert network.call_count == 2


def test_quota_exhausted_does_not_retry(tmp_path: Path) -> None:
    with patch(
        "src.tools.public.httpx.stream",
        side_effect=lambda *a, **k: nullcontext(
            httpx.Response(429, headers={"Retry-After": "60"})
        ),
    ) as network:
        api = Public(tmp_path / "quota.sqlite3", live=True)
        with pytest.raises(PublicError, match="rate_limited") as error:
            api.route(ANCHOR, END)
        assert error.value.retry_after == 60
        with pytest.raises(PublicError, match="rate_limited"):
            api.route(END, ANCHOR)
        assert network.call_count == 1
        assert "tavily" not in json.dumps(api.journal)


@pytest.mark.parametrize(
    "reply",
    [WALK | {"profile": "car"}, WALK | {"duration": False}, WALK | {"distance": 0}],
)
def test_invalid_route_rejected(tmp_path: Path, reply: dict) -> None:
    with (
        patch(
            "src.tools.public.httpx.stream",
            return_value=nullcontext(httpx.Response(200, json=reply)),
        ),
        pytest.raises(PublicError, match="invalid_response"),
    ):
        Public(tmp_path / "invalid.sqlite3", live=True).route(ANCHOR, END)


def test_municipal_ttl_pagination_and_restriction(tmp_path: Path) -> None:
    from src.tools.public import LICENSE

    api = Public(tmp_path / "events.sqlite3", live=True, paris_timeout=4)
    start = 1_800_000_000
    meta = {
        "metas": {
            "default": {
                "license": LICENSE,
                "publisher": "fictif",
                "modified": "2027-01-02",
            }
        }
    }
    row = {
        "id": "1234",
        "price_detail": "10 euros",
        "date_description": "Le samedi 6 février 2027 de 10h00 à 11h30",
        "occurrences": "2027-02-05T10:00:00+02:00_2027-02-05T11:30:00+02:00;2027-02-06T10:00:00+02:00_2027-02-06T11:30:00+02:00",
        "secret": "discard",
    }

    def serve(_method, url, **kwargs):
        assert kwargs["timeout"] == 4
        data = {"total_count": 200, "results": [row]} if "/records?" in url else meta
        return nullcontext(httpx.Response(200, json=data))

    with (
        patch("src.tools.public.httpx.stream", side_effect=serve) as net,
        patch("src.tools.public.time.time", return_value=start) as clock,
        patch("src.tools.public.time.sleep"),
    ):
        events, more = api.page("2027-02-06", 0)
        assert events[0]["restriction"] and "secret" not in events[0]
        assert len(events[0]["sessions"]) == 1 and more
        assert api.page("2027-02-06", 0) == (events, True)
        assert net.call_count == 2
        clock.return_value = start + 601
        api.page("2027-02-06", 0)
        assert net.call_count == 4


def test_timeout_and_limits(tmp_path: Path) -> None:
    api = Public(tmp_path / "timeouts.sqlite3", live=True, ign_timeout=1)
    with patch(
        "src.tools.public.httpx.stream", side_effect=httpx.ReadTimeout("fake")
    ) as net:
        with pytest.raises(PublicError, match="timeout"):
            api.anchor()
        assert net.call_args.kwargs["timeout"] == 1
        with pytest.raises(PublicError, match="invalid_day"):
            api.page("invalid", 0)
        with pytest.raises(PublicError, match="page_limit"):
            api.page("2027-01-01", 3)
        api.n = 36
        with pytest.raises(PublicError, match="request_limit"):
            api.anchor()
        assert net.call_count == 1
