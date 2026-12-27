from time import sleep

from fastapi.testclient import TestClient

from src.api import app
from src.flow import EXAMPLES


def test_local_dashboard_and_file(monkeypatch):
    monkeypatch.setenv("NEBIUS_API_KEY", "fake-local-token")
    with TestClient(app) as c:
        config = c.get("/api/config")
        assert "fake-local-token" not in config.text
        headers = {"X-CityFlow": "1"}
        body = {"prompt": EXAMPLES[0]["prompt"]}
        assert c.post("/api/missions", json=body).status_code == 403
        assert (
            c.post(
                "/api/missions",
                json=body,
                headers={**headers, "Origin": "https://unrelated.example"},
            ).status_code
            == 403
        )
        assert (
            c.post(
                "/api/missions", json={**body, "model": "untrusted"}, headers=headers
            ).status_code
            == 422
        )
        new = c.post("/api/missions", json=body, headers=headers)
        assert new.status_code == 202
        for _ in range(200):
            result = c.get("/api/missions/" + new.json()["id"]).json()
            if result["status"] != "running":
                break
            sleep(0.01)
        assert result["status"] == "success" and result["mode"] == "standard"
        resp = c.get(result["calendar_url"])
        assert b"BEGIN:VCALENDAR" in resp.content
        assert "attachment" in resp.headers["content-disposition"]
        assert c.get("/api/missions/not-a-job/calendar").status_code == 404


def test_private_values_not_echoed():
    with TestClient(app) as c:
        response = c.post(
            "/api/missions",
            headers={"X-CityFlow": "1"},
            json={"prompt": "a", "secret": "should-not-echo"},
        )
        assert response.status_code == 422 and "should-not-echo" not in response.text


def test_captured_tool_choice_is_separate_from_replay():
    with TestClient(app) as c:
        config = c.get("/api/config").json()
        trace = config["diagnostic"]
        assert trace["action"]["name"] == "search_official"
        assert len(trace["alternatives"]) == 5
        assert trace["newly_verified"] == 0
        assert trace["usage"]["tavily_credits"] == 1
        assert trace["candidates"] == 4
        assert "before" not in trace
