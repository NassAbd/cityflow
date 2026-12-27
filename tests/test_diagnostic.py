"""One isolated selector decision with mocked public pages and providers."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from src import diagnostic
from src.schema import Choice


@pytest.fixture
def injected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # Synthetic response fields, using only event IDs and URLs from the prior mission.
    stored = json.loads(diagnostic.SOURCE.read_text())["result"]
    pages = []
    for finding in stored["findings"]:
        url = finding["url"]
        pages.append(
            {
                "id": url.rsplit("-", 1)[1],
                "url": url,
                "title": "Exposition de test",
                "qfap_tags": "Exposition",
                "address_name": "Lieu fictif",
                "address_street": "1 rue fictive",
                "address_zipcode": "75011",
                "lat_lon": {"lon": 2.36, "lat": 48.86},
                "audience": "Public adultes.",
                "price_type": "gratuit",
                "access_type": "non",
                "restriction": False,
                "sessions": [
                    {
                        "raw_start": "2027-01-23T12:00:00+02:00",
                        "raw_end": "2027-01-23T13:00:00+02:00",
                    }
                ],
                "schedule_text": "",
            }
        )
    output = tmp_path / "evidence-check.json"
    monkeypatch.setattr(diagnostic, "OUTPUT", output)
    with (
        patch("src.diagnostic.Public") as public,
        patch("src.diagnostic.Providers") as providers,
        patch("src.diagnostic.choose") as choose,
    ):
        api = public.return_value
        api.cache_hits = 2
        api.n = 0
        api.page.side_effect = [(pages[:3], True), (pages[3:], True)]
        service = providers.return_value
        service.usage = {}
        service.preflight.return_value = {
            "nebius": {"ready": True},
            "tavily": {"ready": True},
        }
        yield pages, api, service, choose, output


@pytest.mark.parametrize("tool", ["search_official", "extract_official"])
def test_one_decision_only_and_no_untrusted_content(injected, tool: str) -> None:
    pages, api, service, choose, output = injected
    choose.side_effect = lambda _service, choices, _state: next(
        c for c in choices if c.name == tool
    )
    page = "Exposition de test\nLieu fictif\n1 rue fictive\nLe samedi 23 janvier 2027 de 12 h à 13 h\nDO_NOT_PERSIST"
    service.search.return_value = service.extract.return_value = {
        "results": [{"url": pages[0]["url"], "raw_content": page}]
    }
    assert diagnostic.main(["--live"]) == 0
    assert [call.args for call in api.page.call_args_list] == [
        ("2027-01-23", 0),
        ("2027-01-23", 1),
    ]
    choose.assert_called_once()
    service.preflight.assert_called_once()
    assert service.search.call_count + service.extract.call_count == 1
    summary = json.loads(output.read_text())
    assert len(summary["before"]) == 4
    assert summary["action"]["name"] == tool
    assert {a["name"] for a in summary["alternatives"]} == {
        "search_official",
        "extract_official",
    }
    assert summary["newly_verified"] == int(tool == "extract_official")
    assert (
        "DO_NOT_PERSIST" not in output.read_text()
        and "Lieu fictif" not in output.read_text()
    )
    api.route.assert_not_called()


def test_single_candidate_does_not_spend(injected) -> None:
    pages, api, service, choose, output = injected
    api.page.side_effect = [(pages[:1], True), ([], False)]
    assert diagnostic.main(["--live"]) == 1
    assert json.loads(output.read_text())["status"] == "no_choice"
    service.preflight.assert_not_called()
    choose.assert_not_called()


def test_preflight_blocked(injected) -> None:
    _, _, service, choose, output = injected
    service.preflight.return_value["tavily"]["ready"] = False
    assert diagnostic.main(["--live"]) == 1
    assert json.loads(output.read_text())["status"] == "blocked"
    choose.assert_not_called()
    service.extract.assert_not_called()
    service.search.assert_not_called()


def test_ineligible_action_never_executed(injected) -> None:
    _, _, service, choose, output = injected
    choose.return_value = Choice(name="next_page", target="3", reason="invalid")
    assert diagnostic.main(["--live"]) == 1
    assert json.loads(output.read_text())["status"] == "error"
    service.extract.assert_not_called()
    service.search.assert_not_called()


def test_no_implicit_run_or_overwrite(injected) -> None:
    _, api, _, _, output = injected
    with pytest.raises(SystemExit):
        diagnostic.main([])
    assert not output.exists()
    output.write_text("unchanged")
    assert diagnostic.main(["--live"]) == 1
    assert output.read_text() == "unchanged"
    api.page.assert_not_called()
