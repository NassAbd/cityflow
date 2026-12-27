"""Private, read-only snapshots of completed live missions."""

import os
import re
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import BaseModel

from src.schema import Result

DIRECTORY = Path(__file__).resolve().parents[1] / ".local/missions"


class Snapshot(BaseModel):
    saved_at: datetime
    result: Result


def folder(key: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{32}", key):
        raise ValueError("Identifiant de mission invalide.")
    return DIRECTORY / key


def save(result: Result, calendar: bytes | None) -> bool:
    if os.getenv("CITYFLOW_RECORD_LIVE") != "1" or result.origin != "live":
        return False
    if result.status == "running":
        raise ValueError("Mission en cours.")
    destination = folder(result.id)
    snapshot = Snapshot(saved_at=datetime.now(UTC), result=result.model_copy(deep=True))
    snapshot.result.calendar_url = None
    files = {}
    if result.status == "success" and calendar:
        snapshot.result.calendar_url = f"/api/archives/{result.id}/calendar"
        files["plan.ics"] = calendar
    files["mission.json"] = snapshot.model_dump_json(indent=2).encode()
    for payload in files.values():
        unfolded = re.sub(rb"\r?\n[ \t]", b"", payload)
        for key in ("NEBIUS_API_KEY", "TAVILY_API_KEY"):
            secret = os.environ.get(key)
            if secret and secret.encode() in unfolded:
                raise ValueError("Contenu privé détecté.")
    DIRECTORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DIRECTORY) as staging:
        for name, payload in files.items():
            path = Path(staging) / name
            path.touch(mode=0o600)
            path.write_bytes(payload)
        Path(staging).rename(destination)
    return True


def load(key: str) -> Snapshot:
    snapshot = Snapshot.model_validate_json((folder(key) / "mission.json").read_bytes())
    if (
        snapshot.result.id != key
        or snapshot.result.origin != "live"
        or snapshot.result.status == "running"
    ):
        raise ValueError("Archive invalide.")
    return snapshot
