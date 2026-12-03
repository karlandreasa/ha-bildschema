"""Sound cues on Home Assistant speakers (Sonos, AirPlay via Music Assistant/Apple TV, Chromecast, …).

Cues are worked out from the same schedule as the display and played by HA itself,
so they sound even when no display is open.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Callable

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_point_in_utc_time, async_track_time_interval
from homeassistant.helpers.http import KEY_HASS
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SOUND_MIME
from .i18n import is_swedish, tr

_LOGGER = logging.getLogger(__name__)

SOUND_API = "/api/bildschema/sound"
PLAN_EVERY = timedelta(seconds=20)
PLAN_AHEAD = timedelta(seconds=90)
LATE_OK = timedelta(seconds=5)       # a cue this late still plays (e.g. just after a restart)
START_AFTER_STOP = timedelta(seconds=3)
MEDIA_ANNOUNCE = 1048576             # MediaPlayerEntityFeature.MEDIA_ANNOUNCE


def fill(text: str, values: dict[str, Any]) -> str:
    """{moment}/{step}, {nasta}/{next}, {sekunder}/{seconds}, {rutin}/{routine}."""
    aliases = {"moment": "step", "nasta": "next", "nästa": "next", "sekunder": "seconds", "rutin": "routine"}
    for sv, en in aliases.items():
        values.setdefault(sv, values.get(en, ""))
    out = text or ""
    for key, value in values.items():
        out = out.replace("{" + key + "}", str(value))
    return out


def cue_times(routine: dict[str, Any], start: datetime) -> list[tuple[datetime, str, int, dict[str, Any]]]:
    """(when, cue, step index, text values) for every enabled cue of one run of a routine."""
    cfg = (routine.get("sound") or {}).get("cues") or {}
    on = {k: c for k, c in cfg.items() if c.get("mode") in ("sound", "tts")}
    steps = [s for s in routine.get("steps", []) if float(s.get("minutes") or 0) > 0]
    out = []
    t = start
    for i, step in enumerate(steps):
        length = timedelta(minutes=float(step["minutes"]))
        end = t + length
        last = i == len(steps) - 1
        values = {
            "step": step.get("title", ""),
            "next": steps[i + 1].get("title", "") if not last else "",
            "routine": routine.get("name", ""),
        }
        if "start" in on:
            # When a step's end is also announced, the next start waits a moment.
            delay = START_AFTER_STOP if (i > 0 and "stop" in on) else timedelta()
            out.append((t + delay, "start", i, values))
        if "warn" in on:
            secs = max(1, int(on["warn"].get("seconds") or 10))
            if length.total_seconds() > secs:
                out.append((end - timedelta(seconds=secs), "warn", i, {**values, "seconds": secs}))
        if "stop" in on and not (last and "done" in on):
            out.append((end, "stop", i, values))
        if last and "done" in on:
            out.append((end, "done", i, values))
        t = end
    return out


class SoundScheduler:
    def __init__(self, hass: HomeAssistant, manager) -> None:
        self.hass = hass
        self.manager = manager
        self._timers: dict[str, CALLBACK_TYPE] = {}
        self._fired: dict[str, datetime] = {}
        self._unsub: list[Callable[[], None]] = []

    @callback
    def start(self) -> None:
        self._unsub.append(async_track_time_interval(self.hass, self._plan, PLAN_EVERY))
        self._unsub.append(self.manager.async_add_listener(self._reset))
        self.hass.async_create_task(self._plan())

    @callback
    def stop(self) -> None:
        for unsub in self._unsub:
            unsub()
        self._unsub.clear()
        self._cancel()

    @callback
    def _cancel(self) -> None:
        for unsub in self._timers.values():
            unsub()
        self._timers.clear()

    @callback
    def _reset(self) -> None:
        """Routines or settings changed: plan again from scratch."""
        self._cancel()
        self.hass.async_create_task(self._plan())

    async def _plan(self, _now: datetime | None = None) -> None:
        events = await self.manager._async_display_events()  # noqa: SLF001 – shared cache
        now = dt_util.utcnow()
        for key, when in list(self._fired.items()):
            if now - when > timedelta(days=1):
                del self._fired[key]
        for inst in self.manager._instances(events):  # noqa: SLF001
            routine = inst["routine"]
            if not (routine.get("sound") or {}).get("players"):
                continue
            for when, cue, index, values in cue_times(routine, inst["start"]):
                key = f"{routine['id']}|{inst['start'].timestamp():.0f}|{index}|{cue}"
                if key in self._timers or key in self._fired:
                    continue
                if now - LATE_OK <= when <= now + PLAN_AHEAD:
                    self._timers[key] = async_track_point_in_utc_time(
                        self.hass, self._fire_cb(key, routine["id"], cue, values), max(when, now)
                    )

    def _fire_cb(self, key: str, routine_id: str, cue: str, values: dict[str, Any]):
        @callback
        def _fire(_now: datetime) -> None:
            self._timers.pop(key, None)
            self._fired[key] = dt_util.utcnow()
            routine = self.manager.routine(routine_id)
            if not routine:
                return
            cfg = routine.get("sound") or {}
            self.hass.async_create_task(self.async_play(cfg.get("players") or [], (cfg.get("cues") or {}).get(cue) or {}, cfg.get("volume"), values))

        return _fire

    # ---------------------------------------------------------------- playing
    def sound_url(self, sound_id: str) -> str:
        base = get_url(self.hass, allow_external=False, allow_cloud=False, prefer_external=False)
        return f"{base}{SOUND_API}/{sound_id}"

    async def async_play(self, players: list[str], cue: dict[str, Any], volume: float | None, values: dict[str, Any]) -> None:
        """Play one cue on the chosen speakers. Errors are logged, never raised."""
        try:
            await self._async_play(players, cue, volume, values, raise_errors=False)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Bildschema: could not play a sound")

    async def _async_play(self, players: list[str], cue: dict[str, Any], volume: float | None, values: dict[str, Any], raise_errors: bool) -> None:
        if not players:
            return
        mode = cue.get("mode")
        if mode == "tts":
            engine = self.manager.settings.get("tts_engine")
            if not engine:
                raise HomeAssistantError(tr(self.hass, "Ingen uppläsningstjänst (TTS) är vald"))
            message = fill(cue.get("text") or "", dict(values))
            await self.hass.services.async_call(
                "tts", "speak", {"entity_id": engine, "media_player_entity_id": players, "message": message}, blocking=raise_errors
            )
            return
        if mode != "sound" or not self.manager.sound_path(cue.get("sound")):
            return
        try:
            url = self.sound_url(cue["sound"])
        except NoURLAvailableError as err:
            raise HomeAssistantError("Home Assistant has no internal URL (Settings → System → Network)") from err
        for player in players:
            state = self.hass.states.get(player)
            features = int(state.attributes.get("supported_features", 0)) if state else 0
            data: dict[str, Any] = {"entity_id": player, "media_content_id": url, "media_content_type": "music"}
            # "Announce" pauses music, plays the sound and resumes (Sonos, Music Assistant, …).
            if features & MEDIA_ANNOUNCE:
                data["announce"] = True
                if volume:
                    data["extra"] = {"volume": max(0.0, min(1.0, float(volume) / 100))}
            await self.hass.services.async_call("media_player", "play_media", data, blocking=raise_errors)

    async def async_test(self, players: list[str], cue: dict[str, Any], volume: float | None, routine_name: str) -> None:
        values = {"step": "Frukost" if is_swedish(self.hass) else "Breakfast", "next": "Borsta tänderna" if is_swedish(self.hass) else "Brush teeth",
                  "routine": routine_name, "seconds": int(cue.get("seconds") or 10)}
        await self._async_play(players, cue, volume, values, raise_errors=True)


class SoundView(HomeAssistantView):
    """Sound files for speakers. No login: speakers can't log in, and the files are not private."""

    url = SOUND_API + "/{sound_id}"
    name = "api:bildschema:sound"
    requires_auth = False

    async def get(self, request: web.Request, sound_id: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        mgr = hass.data.get(DOMAIN, {}).get("manager")
        path = mgr.sound_path(sound_id) if mgr else None
        if path is None or not await hass.async_add_executor_job(path.is_file):
            raise web.HTTPNotFound()
        mime = SOUND_MIME.get(path.suffix.lstrip("."), "application/octet-stream")
        return web.FileResponse(path, headers={"Content-Type": mime, "Cache-Control": "public, max-age=86400"})
