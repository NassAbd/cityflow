"""Public Paris Data and IGN reads, with immutable replay and a shared live TTL cache."""

import gzip
import io
import json
import math
import re
import sqlite3
import time
from contextlib import closing
from datetime import UTC, date, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode

import httpx

QFAP = "https://parisdata.opendatasoft.com/api/explore/v2.1/catalog/datasets/que-faire-a-paris-"
IGN = "https://data.geopf.fr"
GEOCODE = IGN + "/geocodage/search"
WALK = IGN + "/navigation/itineraire"
FIELDS = "id,url,title,address_name,address_street,address_zipcode,lat_lon,qfap_tags,occurrences,date_description,updated_at,price_type,access_type,audience,price_detail"
LICENSE = "Open Database License (ODbL)"
MAX_BYTES = 6_000_000


def utc() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class PublicError(ValueError):
    def __init__(self, code: str, retry_after: int | None = None):
        super().__init__(code)
        self.code = code
        self.retry_after = retry_after


def in_paris(point: object) -> bool:
    if not isinstance(point, dict):
        return False
    x, y = point.get("lon"), point.get("lat")
    return (
        isinstance(x, (float, int))
        and isinstance(y, (float, int))
        and 2.20 <= x <= 2.48
        and 48.80 <= y <= 48.91
    )


def _cooldown(value: str) -> int:
    if re.fullmatch(r"[0-9]{1,8}", value):
        return max(1, int(value))
    try:
        until = parsedate_to_datetime(value)
        return max(1, math.ceil((until - datetime.now(UTC)).total_seconds()))
    except (ValueError, TypeError, OverflowError):
        return 60


def _events(obj: dict, day: str) -> dict:
    rows = []
    for item in obj["results"]:
        # Allowlist the source fields. Never retain original terms or contact fields.
        row = {
            k: item.get(k)
            for k in FIELDS.split(",")
            if k not in ("price_detail", "occurrences", "date_description")
        }
        details = item.get("price_detail") or ""
        row["restriction"] = bool(
            re.search(
                r"inscription|réserv|payant|adhésion|€|euros?|sur invitation|sous condition|gratuit\w* (?:pour|sur|si|sous)|prix libre",
                details,
                re.IGNORECASE,
            )
        )
        row["schedule_text"] = item.get("date_description") or ""
        row["sessions"] = [
            {"raw_start": pair[0], "raw_end": pair[1]}
            for part in (item.get("occurrences") or "").split(";")
            if len(pair := part.split("_")) == 2 and pair[0][:10] == day
        ]
        rows.append(row)
    return {"results": rows, "total_count": obj["total_count"]}


def _project(endpoint: str, obj: dict, day: str) -> dict:
    if endpoint == QFAP:
        meta = obj["metas"]["default"]
        return {key: meta[key] for key in ("modified", "license", "publisher")}
    if endpoint == QFAP + "/records":
        return _events(obj, day)
    if endpoint == GEOCODE:
        feature = obj["features"][0]
        return {
            "coordinates": feature["geometry"]["coordinates"],
            "label": feature["properties"]["label"],
        }
    return {
        k: obj[k]
        for k in (
            "distanceUnit",
            "timeUnit",
            "profile",
            "distance",
            "duration",
            "resourceVersion",
        )
    }


def _validate(endpoint: str, data: dict) -> None:
    if endpoint == QFAP:
        if data.get("license") != LICENSE:
            raise PublicError("license_changed")
    elif endpoint == QFAP + "/records":
        if (
            type(data.get("total_count")) is not int
            or data["total_count"] < 0
            or not isinstance(data["results"], list)
            or len(data["results"]) > 100
            or any(
                not isinstance(r, dict) or not isinstance(r.get("sessions"), list)
                for r in data["results"]
            )
        ):
            raise PublicError("invalid_response")
    elif endpoint == GEOCODE:
        label = data["label"].casefold()
        if (
            "châtelet" not in label
            or "paris" not in label
            or not in_paris(dict(zip(("lon", "lat"), data["coordinates"], strict=True)))
        ):
            raise PublicError("invalid_response")
    else:
        if (data["distanceUnit"], data["timeUnit"], data["profile"]) != (
            "meter",
            "second",
            "pedestrian",
        ):
            raise PublicError("invalid_response")
        for key in ("duration", "distance"):
            if type(data[key]) not in (int, float) or not 0 < data[key] < 86400:
                raise PublicError("invalid_response")


class Public:
    """One instance per mission. Lock the shared SQLite cache before checking a miss."""

    def __init__(
        self,
        path: Path,
        live: bool = False,
        *,
        paris_timeout: float = 10,
        ign_timeout: float = 10,
    ):
        if not (1 <= paris_timeout <= 15 and 1 <= ign_timeout <= 15):
            raise ValueError("timeout must be between 1 and 15 seconds")
        self.path = path
        self.live = live
        self.timeouts = {"paris": paris_timeout, "ign": ign_timeout}
        self.n = 0
        self.cache_hits = 0
        self.paris_modified: str | None = None
        self.truncated = False
        self.journal: list[dict] = []
        self.cache = (
            {}
            if live or not path.is_file()
            else json.loads(path.read_text(encoding="utf-8"))
        )

    def _fetch(self, url: str, service: str, log: dict) -> dict:
        if self.n >= 36:
            raise PublicError("request_limit")
        self.n += 1
        with httpx.stream(
            "GET",
            url,
            timeout=self.timeouts[service],
            follow_redirects=False,
            headers={"User-Agent": "CityFlow/1.0 (Paris walking planner)"},
        ) as res:
            log["http"] = res.status_code
            if res.status_code == 429:
                raise PublicError(
                    "rate_limited", _cooldown(res.headers.get("retry-after", ""))
                )
            if res.status_code != 200:
                raise PublicError("http_error")
            raw = bytearray()
            for chunk in res.iter_bytes(chunk_size=65_536):
                raw.extend(chunk)
                if len(raw) > MAX_BYTES:
                    raise PublicError("invalid_response")
            # Some Paris Data responses contain gzip without Content-Encoding.
            if raw.startswith(b"\x1f\x8b"):
                with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:
                    raw = gz.read(MAX_BYTES + 1)
                if len(raw) > MAX_BYTES:
                    raise PublicError("invalid_response")
            return json.loads(raw)

    def _live(self, endpoint: str, url: str, day: str, log: dict) -> dict:
        service = "ign" if endpoint.startswith(IGN) else "paris"
        ttl = 86400 if service == "ign" else 600
        db_path = self.path.with_suffix(".sqlite3")
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(db_path, timeout=16)) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "CREATE TABLE IF NOT EXISTS rest_cache (url TEXT PRIMARY KEY, expires REAL, data TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS rest_limits (service TEXT PRIMARY KEY, next_call REAL, blocked_until REAL)"
            )
            now = time.time()
            row = db.execute(
                "SELECT data FROM rest_cache WHERE url=? AND expires>?", (url, now)
            ).fetchone()
            if row:
                log.update(cached=True, http=200)
                self.cache_hits += 1
                return json.loads(row[0])
            limit = db.execute(
                "SELECT next_call,blocked_until FROM rest_limits WHERE service=?",
                (service,),
            ).fetchone()
            if limit:
                if limit[1] > now:
                    raise PublicError("rate_limited", math.ceil(limit[1] - now))
                if limit[0] > now:
                    time.sleep(min(0.16, limit[0] - now))
            try:
                payload = self._fetch(url, service, log)
            except PublicError as exc:
                if exc.retry_after:
                    db.execute(
                        "INSERT OR REPLACE INTO rest_limits VALUES (?,?,?)",
                        (service, 0, time.time() + exc.retry_after),
                    )
                    db.commit()
                raise
            data = _project(endpoint, payload, day)
            _validate(endpoint, data)
            db.execute("DELETE FROM rest_cache WHERE expires<=?", (now,))
            db.execute(
                "INSERT OR REPLACE INTO rest_cache VALUES (?,?,?)",
                (url, now + ttl, json.dumps(data, ensure_ascii=False)),
            )
            db.execute(
                "INSERT OR REPLACE INTO rest_limits VALUES (?,?,?)",
                (service, time.time() + 0.16, 0),
            )
            db.commit()
            return data

    def _get(self, endpoint: str, params: dict, day: str = "") -> dict:
        url = endpoint + ("?" + urlencode(params) if params else "")
        start = time.monotonic()
        log: dict = {
            "utc": utc(),
            "endpoint": endpoint,
            "http": None,
            "cached": False,
            "code": "ok",
        }
        try:
            if self.live:
                data = self._live(endpoint, url, day, log)
            else:
                if url not in self.cache:
                    raise PublicError("replay_miss")
                log.update(http=self.cache[url]["http"], cached=True)
                if log["http"] != 200:
                    raise PublicError("http_error")
                self.cache_hits += 1
                data = self.cache[url]["data"]
            _validate(endpoint, data)
            return data
        except PublicError as exc:
            log.update(code=exc.code, retry_after=exc.retry_after)
            raise
        except httpx.TimeoutException:
            log["code"] = "timeout"
            raise PublicError("timeout") from None
        except (httpx.HTTPError, sqlite3.Error, OSError):
            log["code"] = "unavailable"
            raise PublicError("unavailable") from None
        except (TypeError, KeyError, AttributeError, IndexError, ValueError, EOFError):
            log["code"] = "invalid_response"
            raise PublicError("invalid_response") from None
        finally:
            log["ms"] = round(1000 * (time.monotonic() - start))
            self.journal.append(log)

    def page(self, day: str, index: int) -> tuple[list[dict], bool]:
        if type(index) is not int or not 0 <= index <= 2:
            raise PublicError("page_limit")
        try:
            if date.fromisoformat(day).isoformat() != day:
                raise ValueError
        except (ValueError, TypeError):
            raise PublicError("invalid_day") from None
        self.paris_modified = self._get(QFAP, {}).get("modified")
        result = self._get(
            QFAP + "/records",
            {
                "select": FIELDS,
                "where": f"occurrences like '*{day}*' and startswith(address_zipcode,'75')",
                "limit": 100,
                "offset": index * 100,
                "order_by": "id",
            },
            day,
        )
        more = (index + 1) * 100 < result["total_count"]
        if more and index == 2:
            self.truncated = True
        return result["results"], more and index < 2

    def anchor(self) -> dict:
        data = self._get(
            GEOCODE,
            {"q": "Place du Châtelet 75001 Paris", "index": "address", "limit": 1},
        )
        return dict(zip(("lon", "lat"), data["coordinates"], strict=True))

    def route(self, a: dict, b: dict) -> dict:
        def xy(point: dict) -> str:
            if not in_paris(point):
                raise PublicError("invalid_point")
            return f"{point['lon']:.6f},{point['lat']:.6f}"

        return self._get(
            WALK,
            {
                "resource": "bdtopo-osrm",
                "start": xy(a),
                "end": xy(b),
                "profile": "pedestrian",
                "optimization": "fastest",
                "getSteps": "false",
                "timeUnit": "second",
                "distanceUnit": "meter",
            },
        )
