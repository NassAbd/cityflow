"""Loopback-only API. Active jobs are held in memory. Live sessions can archive completed results."""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from threading import RLock
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from src import manual_records
from src.flow import EXAMPLES, ROOT, execute
from src.providers import MODEL, Providers
from src.schema import Request as MissionRequest
from src.schema import Result

app = FastAPI(title="CityFlow", version="1.0", docs_url=None, redoc_url=None)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "testserver", "[::1]"],
)
workers = ThreadPoolExecutor(max_workers=3, thread_name_prefix="cityflow")
lock = RLock()


@dataclass
class Job:
    created: float
    snapshot: Result
    calendar: bytes | None = None


jobs: dict[str, Job] = {}


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse({"detail": "Requête incomplète ou paramètres interdits."}, 422)


@app.middleware("http")
async def local(request: Request, call_next) -> Response:
    if request.method == "POST":
        origin = request.headers.get("origin")
        if request.headers.get("X-CityFlow") != "1" or (
            origin and origin != f"{request.url.scheme}://{request.headers.get('host')}"
        ):
            return JSONResponse({"detail": "Requête locale requise."}, 403)
        if int(request.headers.get("content-length", "0")) > 8192:
            return JSONResponse({"detail": "Requête trop longue."}, 413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'"
    )
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/config")
def config() -> dict:
    record = json.loads((ROOT / "records" / "evidence-check.json").read_text())
    diagnostic = {
        k: record[k]
        for k in (
            "utc",
            "model",
            "alternatives",
            "action",
            "newly_verified",
            "usage",
            "total_ms",
            "day",
        )
    }
    diagnostic["candidates"] = len(record["before"])
    return {
        "model": MODEL,
        "examples": EXAMPLES,
        "services": Providers().local_status(),
        "diagnostic": diagnostic,
    }


def process(job: Job, request: MissionRequest) -> None:
    def update(state: Result) -> None:
        if state.status == "running":
            with lock:
                job.snapshot = state

    result: Result | None = None
    raw = None
    try:
        result, raw = execute(job.snapshot.id, request, update)
    finally:
        if result is None:
            with lock:
                result = job.snapshot.model_copy(deep=True)
            result.status = "error"
            result.message = "Impossible de terminer la mission. Vérifiez la configuration locale."
        try:
            if manual_records.save(result, raw):
                result.recording = "saved"
        except (OSError, ValueError):
            result.recording = "failed"
        with lock:
            job.calendar = raw
            job.snapshot = result


@app.get("/api/archives/{key}")
def archive(key: str) -> manual_records.Snapshot:
    try:
        return manual_records.load(key)
    except (OSError, ValueError):
        raise HTTPException(404, "Archive locale indisponible.") from None


@app.get("/api/archives/{key}/calendar")
def archived_calendar(key: str) -> Response:
    result = archive(key).result
    if result.status != "success" or not result.calendar_url:
        raise HTTPException(404, "Calendrier indisponible.")
    try:
        raw = (manual_records.folder(key) / "plan.ics").read_bytes()
    except OSError:
        raise HTTPException(404, "Calendrier indisponible.") from None
    return Response(
        raw,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="cityflow-{key}.ics"'},
    )


def expire() -> None:
    for key in list(jobs):
        if time.monotonic() - jobs[key].created > 3600:
            jobs.pop(key)


@app.post("/api/missions", status_code=202)
def start(body: MissionRequest) -> dict:
    with lock:
        expire()
        if sum(j.snapshot.status == "running" for j in jobs.values()) >= 3:
            raise HTTPException(429, "Trois missions sont déjà en cours.")
        if len(jobs) >= 100:
            jobs.pop(
                next(key for key, j in jobs.items() if j.snapshot.status != "running")
            )
        key = uuid4().hex
        job = Job(time.monotonic(), Result(id=key, mode=body.mode, origin=body.origin))
        jobs[key] = job
        workers.submit(process, job, body)
        return {"id": key}


@app.get("/api/missions/{key}")
def poll(key: str) -> Result:
    with lock:
        expire()
        if key not in jobs:
            raise HTTPException(404, "Mission inconnue ou expirée.")
        return jobs[key].snapshot


@app.get("/api/missions/{key}/calendar")
def calendar(key: str) -> Response:
    with lock:
        expire()
        job = jobs.get(key)
        if (
            not job
            or not job.calendar
            or job.snapshot.status != "success"
            or not job.snapshot.intent
        ):
            raise HTTPException(404, "Calendrier indisponible.")
        name = f"cityflow-{job.snapshot.intent.day}.ics"
        return Response(
            job.calendar,
            media_type="text/calendar",
            headers={"Content-Disposition": f'attachment; filename="{name}"'},
        )


if (ROOT / "web/dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "web/dist", html=True), name="web")
