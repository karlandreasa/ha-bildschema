"""Date and time functions with the same names and behaviour as Home Assistant's `homeassistant.util.dt`
(the ones the core uses). The time zone is the computer's, and changes when it is changed in the settings."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC = dt.timezone.utc
DEFAULT_TIME_ZONE: dt.tzinfo = UTC


def system_time_zone() -> str:
    """The computer's time zone (IANA name), "UTC" if it can't be found."""
    try:
        name = Path("/etc/timezone").read_text().strip()
        if name:
            ZoneInfo(name)
            return name
    except (OSError, ZoneInfoNotFoundError, ValueError):
        pass
    try:
        target = str(Path("/etc/localtime").resolve())
        if "zoneinfo/" in target:
            name = target.split("zoneinfo/", 1)[1]
            ZoneInfo(name)
            return name
    except (OSError, ZoneInfoNotFoundError, ValueError):
        pass
    return "UTC"


def set_default_time_zone(name: str) -> None:
    global DEFAULT_TIME_ZONE  # noqa: PLW0603
    DEFAULT_TIME_ZONE = ZoneInfo(name)


def get_default_time_zone() -> dt.tzinfo:
    return DEFAULT_TIME_ZONE


def utcnow() -> dt.datetime:
    return dt.datetime.now(UTC)


def now(time_zone: dt.tzinfo | None = None) -> dt.datetime:
    return dt.datetime.now(time_zone or DEFAULT_TIME_ZONE)


def as_utc(dattim: dt.datetime) -> dt.datetime:
    if dattim.tzinfo is None:
        dattim = dattim.replace(tzinfo=DEFAULT_TIME_ZONE)
    return dattim.astimezone(UTC)


def as_local(dattim: dt.datetime) -> dt.datetime:
    if dattim.tzinfo is None:
        dattim = dattim.replace(tzinfo=DEFAULT_TIME_ZONE)
    return dattim.astimezone(DEFAULT_TIME_ZONE)


def utc_from_timestamp(timestamp: float) -> dt.datetime:
    return dt.datetime.fromtimestamp(timestamp, UTC)


def start_of_local_day(dt_or_d: dt.date | dt.datetime | None = None) -> dt.datetime:
    if dt_or_d is None:
        date = now().date()
    elif isinstance(dt_or_d, dt.datetime):
        date = as_local(dt_or_d).date()
    else:
        date = dt_or_d
    return dt.datetime.combine(date, dt.time(), tzinfo=DEFAULT_TIME_ZONE)


def parse_datetime(dt_str: str) -> dt.datetime | None:
    try:
        return dt.datetime.fromisoformat(dt_str.replace("Z", "+00:00") if isinstance(dt_str, str) else dt_str)
    except (TypeError, ValueError):
        return None
