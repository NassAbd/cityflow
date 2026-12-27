import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src import api, manual_records
from src.schema import Request, Result, Step


def test_record_live_result_and_reopen_without_job(tmp_path, monkeypatch):
    monkeypatch.setattr(manual_records, "DIRECTORY", tmp_path / "missions")
    monkeypatch.setenv("CITYFLOW_RECORD_LIVE", "1")
    key = "a" * 32
    result = Result(
        id=key,
        mode="agentic",
        origin="live",
        status="incomplete",
        steps=[Step(label="Recherche", kind="tool", tool="search")],
    )
    monkeypatch.setattr(api, "execute", lambda *args: (result, None))
    req = Request(prompt="Une sortie à Paris", origin="live", mode="agentic")
    job = api.Job(0.0, result.model_copy(update={"status": "running"}))
    api.process(job, req)
    data = json.loads((tmp_path / "missions" / key / "mission.json").read_text())
    assert data["result"]["steps"][0]["tool"] == "search"
    assert data["result"]["usage"]["calls"] == 0
    assert req.prompt not in str(data)
    with TestClient(api.app) as client:
        assert (
            client.get("/api/archives/" + key).json()["result"]["status"]
            == "incomplete"
        )
        assert client.get("/api/archives/" + key + "/calendar").status_code == 404


def test_archive_refuses_secret_and_ignores_replay(tmp_path, monkeypatch):
    directory = tmp_path / "missions"
    monkeypatch.setattr(manual_records, "DIRECTORY", directory)
    monkeypatch.setenv("NEBIUS_API_KEY", "synthetic-private-value")
    monkeypatch.setenv("CITYFLOW_RECORD_LIVE", "1")
    result = Result(id="b" * 32, origin="replay", mode="standard", status="error")
    manual_records.save(result, None)
    assert not directory.exists()
    result.origin = "live"
    result.message = "synthetic-private-value"

    with pytest.raises(ValueError):
        manual_records.save(result, None)
    assert not directory.exists()


def test_saved_calendar_survives_restart_and_can_be_disabled(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    fixture = root / "validation/phase1.1/A-standard"
    result = Result.model_validate_json((fixture / "trace.json").read_bytes())
    raw = (fixture / "plan.ics").read_bytes()
    directory = tmp_path / "missions"
    monkeypatch.setattr(manual_records, "DIRECTORY", directory)
    monkeypatch.setenv("CITYFLOW_RECORD_LIVE", "0")
    assert not manual_records.save(result, raw)
    assert not directory.exists()
    monkeypatch.setenv("CITYFLOW_RECORD_LIVE", "1")
    assert manual_records.save(result, raw)
    assert (directory / result.id / "mission.json").stat().st_mode & 0o077 == 0
    with TestClient(api.app) as client:
        saved = client.get("/api/archives/" + result.id).json()
        assert saved["result"]["usage"] == result.usage.model_dump()
        assert client.get(saved["result"]["calendar_url"]).content == raw
