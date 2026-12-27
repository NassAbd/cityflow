"""Deterministic extraction of explicit French dates and clock intervals."""

import re
import unicodedata
from datetime import datetime

from src.validation.occurrences import DAYS, MONTHS

MONTH_PATTERN = "|".join(MONTHS)
DAY_PATTERN = "|".join(DAYS)
DATE = rf"\b(?:(?P<weekday>{DAY_PATTERN})\s+)?(?P<day>\d{{1,2}})(?:er)?\s+(?P<month>{MONTH_PATTERN})\s+(?P<year>20\d\d)\b"
CLOCK = r"([01]?\d|2[0-3])\s*(?:h|:)\s*([0-5]\d)?"
SLOT = re.compile(
    rf"{DATE}\s*(?:de|,|-)?\s*{CLOCK}\s*(?:à|–|-)\s*{CLOCK}\b", re.IGNORECASE
)


def norm(text: str) -> str:
    ascii_text = (
        unicodedata.normalize("NFKD", text.casefold())
        .encode("ascii", "ignore")
        .decode()
    )
    return " ".join(re.findall(r"[a-z0-9]+", ascii_text))


def read_slots(text: str) -> list[dict]:
    text = " ".join(text.split())
    dates = []
    for m in SLOT.finditer(text):
        weekday, day, month, year, h, minute, hh, end_minute = m.groups()
        try:
            start = datetime(
                int(year),
                MONTHS.index(month.lower()) + 1,
                int(day),
                int(h),
                int(minute or 0),
            )
            end = start.replace(hour=int(hh), minute=int(end_minute or 0))
        except ValueError:
            continue
        if weekday and weekday.casefold() != DAYS[start.weekday()]:
            continue
        dates.append({"raw": m[0], "start": start.isoformat(), "end": end.isoformat()})
    return dates
