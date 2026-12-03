"""Storage, pictures, calendar lookups and the schedule shown on the display."""

from __future__ import annotations

import base64
import binascii
import copy
import logging
import secrets
import time
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    DEFAULT_SETTINGS,
    DISPLAY_LOOKAHEAD_HOURS,
    DISPLAY_LOOKBACK_HOURS,
    EVENT_CACHE_SECONDS,
    IMAGE_DIR,
    IMAGE_TYPES,
    MAX_IMAGE_BYTES,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .i18n import tr

_LOGGER = logging.getLogger(__name__)


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _norm(text: str | None) -> str:
    return " ".join((text or "").split()).casefold()


def _to_dt(value: Any) -> datetime | None:
    """Calendar start/end to an aware datetime; None for all-day events."""
    if isinstance(value, datetime):
        return dt_util.as_local(value) if value.tzinfo else value.replace(tzinfo=dt_util.get_default_time_zone())
    if isinstance(value, date):
        return None
    if isinstance(value, str) and "T" in value:
        parsed = dt_util.parse_datetime(value)
        if parsed is None:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
        return dt_util.as_local(parsed)
    return None


def _ms(value: datetime) -> int:
    return int(value.timestamp() * 1000)


class BildschemaManager:
    """Holds routines, pictures and settings, and works out what the display shows."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.routines: list[dict[str, Any]] = []
        self.images: list[dict[str, Any]] = []
        self.settings: dict[str, Any] = dict(DEFAULT_SETTINGS)
        self.override: dict[str, Any] | None = None  # {"routine": id, "start": epoch seconds}
        self.image_dir = Path(hass.config.path(IMAGE_DIR))
        self._events: list[dict[str, Any]] = []
        self._events_at = 0.0
        self._events_error: str | None = None
        self.server_status: dict[str, Any] = {"running": False, "error": None, "url": None}
        self._listeners: list[Callable[[], None]] = []

    # ------------------------------------------------------------------ storage
    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.routines = data.get("routines", [])
        self.images = data.get("images", [])
        self.settings = {**DEFAULT_SETTINGS, **data.get("settings", {})}
        self.override = data.get("override")
        if not self.settings.get("key"):
            self.settings["key"] = secrets.token_urlsafe(12)
        await self.hass.async_add_executor_job(self.image_dir.mkdir, 0o755, True, True)

    async def async_save(self) -> None:
        await self._store.async_save(
            {"routines": self.routines, "images": self.images, "settings": self.settings, "override": self.override}
        )
        self._events_at = 0  # routines/calendar may have changed: refresh matches
        for listener in list(self._listeners):
            listener()

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def export(self) -> dict[str, Any]:
        return {
            "routines": copy.deepcopy(self.routines),
            "images": copy.deepcopy(self.images),
            "settings": dict(self.settings),
            "override": self.override,
            "server": dict(self.server_status),
        }

    # ------------------------------------------------------------------ routines
    def routine(self, routine_id: str) -> dict[str, Any] | None:
        return next((r for r in self.routines if r["id"] == routine_id), None)

    def match_routine(self, summary: str | None) -> dict[str, Any] | None:
        """The routine an event belongs to: same name, or the longest routine name found in the title."""
        title = _norm(summary)
        if not title:
            return None
        for routine in self.routines:
            if _norm(routine.get("name")) == title:
                return routine
        best = None
        for routine in self.routines:
            name = _norm(routine.get("name"))
            if name and name in title and (best is None or len(name) > len(_norm(best["name"]))):
                best = routine
        return best

    async def async_set_routines(self, routines: list[dict[str, Any]]) -> None:
        for routine in routines:
            routine["id"] = routine.get("id") or _new_id()
            for step in routine.get("steps", []):
                step["id"] = step.get("id") or _new_id()
        self.routines = routines
        if self.override and not self.routine(self.override["routine"]):
            self.override = None
        await self.async_save()

    # ------------------------------------------------------------------ pictures
    def image_path(self, image_id: str) -> Path | None:
        image = next((i for i in self.images if i["id"] == image_id), None)
        if not image:
            return None
        return self.image_dir / f"{image['id']}.{image['ext']}"

    async def async_add_image(self, name: str, data_url: str) -> dict[str, Any]:
        try:
            header, payload = data_url.split(",", 1)
            mime = header.split(":", 1)[1].split(";", 1)[0].lower()
        except (ValueError, IndexError) as err:
            raise HomeAssistantError(tr(self.hass, "Bilden kunde inte läsas")) from err
        if mime not in IMAGE_TYPES:
            raise HomeAssistantError(tr(self.hass, "Filtypen stöds inte"))
        try:
            raw = base64.b64decode(payload, validate=True)
        except (binascii.Error, ValueError) as err:
            raise HomeAssistantError(tr(self.hass, "Bilden kunde inte läsas")) from err
        if len(raw) > MAX_IMAGE_BYTES:
            raise HomeAssistantError(tr(self.hass, "Bilden är för stor (max {mb} MB)", mb=MAX_IMAGE_BYTES // 1048576))
        image = {"id": _new_id(), "ext": IMAGE_TYPES[mime], "name": (name or "").strip()[:80]}
        path = self.image_dir / f"{image['id']}.{image['ext']}"
        await self.hass.async_add_executor_job(path.write_bytes, raw)
        self.images.append(image)
        await self.async_save()
        return image

    async def async_delete_image(self, image_id: str) -> None:
        path = self.image_path(image_id)
        if path is None:
            raise HomeAssistantError(tr(self.hass, "Bilden finns inte"))
        self.images = [i for i in self.images if i["id"] != image_id]
        for routine in self.routines:
            for step in routine.get("steps", []):
                if step.get("image") == image_id:
                    step["image"] = None
        await self.hass.async_add_executor_job(lambda: path.unlink(missing_ok=True))
        await self.async_save()

    # ------------------------------------------------------------------ calendar
    async def async_get_events(self, start: datetime, end: datetime) -> list[dict[str, Any]]:
        calendar = self.settings.get("calendar")
        if not calendar:
            raise HomeAssistantError(tr(self.hass, "Ingen kalender är vald"))
        try:
            response = await self.hass.services.async_call(
                "calendar",
                "get_events",
                {"entity_id": calendar, "start_date_time": start, "end_date_time": end},
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # noqa: BLE001 – shown to the user
            raise HomeAssistantError(tr(self.hass, "Kunde inte läsa kalendern: {err}", err=err)) from err
        events = (response or {}).get(calendar, {}).get("events", [])
        result = []
        for event in events:
            ev_start = _to_dt(event.get("start"))
            ev_end = _to_dt(event.get("end"))
            routine = self.match_routine(event.get("summary"))
            result.append(
                {
                    "summary": event.get("summary") or "",
                    "start": ev_start,
                    "end": ev_end,
                    "all_day": ev_start is None,
                    "date": str(event.get("start")) if ev_start is None else None,
                    "routine": routine["id"] if routine else None,
                }
            )
        result.sort(key=lambda e: (e["start"] or dt_util.start_of_local_day(), e["summary"]))
        return result

    async def async_create_event(self, routine_id: str, start: datetime) -> None:
        routine = self.routine(routine_id)
        if not routine:
            raise HomeAssistantError(tr(self.hass, "Rutinen finns inte"))
        total = self.total_minutes(routine)
        if total <= 0:
            raise HomeAssistantError(tr(self.hass, "Rutinen har inga moment"))
        calendar = self.settings.get("calendar")
        if not calendar:
            raise HomeAssistantError(tr(self.hass, "Ingen kalender är vald"))
        try:
            await self.hass.services.async_call(
                "calendar",
                "create_event",
                {
                    "entity_id": calendar,
                    "summary": routine["name"],
                    "start_date_time": start,
                    "end_date_time": start + timedelta(minutes=total),
                },
                blocking=True,
            )
        except Exception as err:  # noqa: BLE001
            raise HomeAssistantError(tr(self.hass, "Kunde inte lägga in händelsen: {err}", err=err)) from err
        self._events_at = 0

    async def _async_display_events(self) -> list[dict[str, Any]]:
        if time.monotonic() - self._events_at < EVENT_CACHE_SECONDS:
            return self._events
        self._events_at = time.monotonic()
        now = dt_util.now()
        try:
            self._events = await self.async_get_events(
                now - timedelta(hours=DISPLAY_LOOKBACK_HOURS), now + timedelta(hours=DISPLAY_LOOKAHEAD_HOURS)
            )
            self._events_error = None
        except HomeAssistantError as err:
            # Keep showing what we had if the calendar is briefly unreachable.
            self._events_error = str(err)
            if not self.settings.get("calendar"):
                self._events = []
        return self._events

    # ------------------------------------------------------------------ schedule
    @staticmethod
    def total_minutes(routine: dict[str, Any]) -> float:
        return sum(max(0.0, float(s.get("minutes") or 0)) for s in routine.get("steps", []))

    def _instances(self, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out = []
        if self.override and (routine := self.routine(self.override["routine"])):
            start = dt_util.utc_from_timestamp(self.override["start"])
            out.append({"routine": routine, "start": start, "manual": True})
        for event in events:
            if event["all_day"] or not event["routine"]:
                continue
            routine = self.routine(event["routine"])
            if routine:
                out.append({"routine": routine, "start": event["start"], "manual": False})
        for inst in out:
            inst["end"] = inst["start"] + timedelta(minutes=self.total_minutes(inst["routine"]))
        return [i for i in out if i["end"] > i["start"]]

    async def async_display_state(self, image_url: Callable[[str], str]) -> dict[str, Any]:
        events = await self._async_display_events()
        now = dt_util.utcnow()
        lead = timedelta(minutes=float(self.settings.get("lead_minutes") or 0))
        linger = timedelta(minutes=float(self.settings.get("linger_minutes") or 0))
        instances = self._instances(events)

        # A manual start that has finished is cleared once its linger time has passed.
        if self.override and not any(i["manual"] and now < i["end"] + linger for i in instances):
            self.override = None
            self.hass.async_create_task(self.async_save())
            instances = [i for i in instances if not i["manual"]]

        running = [i for i in instances if i["start"] <= now < i["end"]]
        upcoming = sorted((i for i in instances if now < i["start"] <= now + lead), key=lambda i: i["start"])
        finished = sorted((i for i in instances if i["end"] <= now < i["end"] + linger), key=lambda i: i["end"])
        current = None
        if running:
            # Manual start wins; otherwise the one that started last.
            current = max(running, key=lambda i: (i["manual"], i["start"]))
        elif upcoming:
            current = upcoming[0]
        elif finished:
            current = finished[-1]
        nxt = min((i for i in instances if i["start"] > now and i is not current), key=lambda i: i["start"], default=None)

        def routine_json(inst: dict[str, Any]) -> dict[str, Any]:
            routine = inst["routine"]
            return {
                "id": routine["id"],
                "name": routine.get("name", ""),
                "start": _ms(inst["start"]),
                "manual": inst["manual"],
                "steps": [
                    {
                        "title": s.get("title", ""),
                        "minutes": float(s.get("minutes") or 0),
                        "image": image_url(s["image"]) if s.get("image") and self.image_path(s["image"]) else None,
                    }
                    for s in routine.get("steps", [])
                    if float(s.get("minutes") or 0) > 0
                ],
            }

        return {
            "now": _ms(now),
            "time_zone": self.hass.config.time_zone,
            "routine": routine_json(current) if current else None,
            "next": {"name": nxt["routine"].get("name", ""), "start": _ms(nxt["start"])} if nxt else None,
            "theme": self.settings.get("theme", "dark"),
            "show_seconds": bool(self.settings.get("show_seconds", True)),
            "error": self._events_error,
        }

    async def async_start_now(self, routine_id: str) -> None:
        routine = self.routine(routine_id)
        if not routine:
            raise HomeAssistantError(tr(self.hass, "Rutinen finns inte"))
        if self.total_minutes(routine) <= 0:
            raise HomeAssistantError(tr(self.hass, "Rutinen har inga moment"))
        self.override = {"routine": routine_id, "start": time.time()}
        await self.async_save()

    async def async_stop_now(self) -> None:
        self.override = None
        await self.async_save()
