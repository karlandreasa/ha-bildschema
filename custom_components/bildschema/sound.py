"""Sound cues on Home Assistant speakers (Sonos, AirPlay via Music Assistant/Apple TV, Chromecast, …).

Cues are worked out from the same schedule as the display and played by HA itself,
so they sound even when no display is open.
"""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path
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
from .core.sound_cues import cue_times, fill

_LOGGER = logging.getLogger(__name__)

SOUND_API = "/api/bildschema/sound"
MAX_UPLOAD = 50 * 1024 * 1024
MAX_IMAGE_UPLOAD = 30 * 1024 * 1024
PLAN_EVERY = timedelta(seconds=20)
PLAN_AHEAD = timedelta(seconds=90)
LATE_OK = timedelta(seconds=5)       # a cue this late still plays (e.g. just after a restart)
MEDIA_ANNOUNCE = 1048576             # MediaPlayerEntityFeature.MEDIA_ANNOUNCE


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
            if routine.get("agenda"):
                continue  # agendas have no times: no sounds, no wake-up light
            for item in cue_times(routine, inst["start"]):
                if not item["players"]:
                    continue
                key = f"{routine['id']}|{inst['start'].timestamp():.0f}|{item['index']}|{item['kind']}"
                if key in self._timers or key in self._fired:
                    continue
                if now - LATE_OK <= item["at"] <= now + PLAN_AHEAD:
                    self._timers[key] = async_track_point_in_utc_time(self.hass, self._fire_cb(key, item), max(item["at"], now))

    def _fire_cb(self, key: str, item: dict[str, Any]):
        @callback
        def _fire(_now: datetime) -> None:
            self._timers.pop(key, None)
            self._fired[key] = dt_util.utcnow()
            self.hass.async_create_task(self.async_play(item["players"], item["cue"], item["volume"], dict(item["values"])))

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
        screens = self.hass.data.get(DOMAIN, {}).get("screens")
        if screens and not raise_errors:
            # A TV that shows the display page would open its media player on top of the page;
            # the page on that TV plays the sound itself instead (see the display state).
            players = [p for p in players if not screens.showing_on(p)]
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


class UploadSoundView(HomeAssistantView):
    """Upload of sound clips (multipart, field "file"), streamed to disk; admins only."""

    url = "/api/bildschema/upload_sound"
    name = "api:bildschema:upload_sound"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass = request.app[KEY_HASS]
        user = request.get("hass_user")
        if user is None or not user.is_admin:
            return self.json_message("Admin only", status_code=403)
        mgr = hass.data.get(DOMAIN, {}).get("manager")
        if mgr is None:
            return self.json_message("Not loaded", status_code=503)
        reader = await request.multipart()
        field = await reader.next()
        while field is not None and field.name != "file":
            field = await reader.next()
        if field is None:
            return self.json_message("No file", status_code=400)
        name = Path(field.filename or "clip").stem
        suffix = Path(field.filename or "").suffix.lower()[:8]
        tmp = Path(await hass.async_add_executor_job(lambda: tempfile.mkstemp(suffix=suffix, dir=mgr.sound_dir)[1]))
        size = 0
        try:
            with await hass.async_add_executor_job(tmp.open, "wb") as out:
                while chunk := await field.read_chunk(256 * 1024):
                    size += len(chunk)
                    if size > MAX_UPLOAD:
                        return self.json_message(tr(hass, "Filen är för stor (max {mb} MB)", mb=MAX_UPLOAD // 1048576), status_code=413)
                    await hass.async_add_executor_job(out.write, chunk)
            try:
                sound = await mgr.async_import_sound(tmp, name)
            except HomeAssistantError as err:
                return self.json_message(str(err), status_code=400)
        finally:
            await hass.async_add_executor_job(lambda: tmp.unlink(missing_ok=True))
        return self.json({"sound": sound})


class UploadImageView(HomeAssistantView):
    """Upload of picture files (multipart, field "file"); admins only. Moving GIFs keep their animation."""

    url = "/api/bildschema/upload_image"
    name = "api:bildschema:upload_image"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass = request.app[KEY_HASS]
        user = request.get("hass_user")
        if user is None or not user.is_admin:
            return self.json_message("Admin only", status_code=403)
        mgr = hass.data.get(DOMAIN, {}).get("manager")
        if mgr is None:
            return self.json_message("Not loaded", status_code=503)
        reader = await request.multipart()
        field = await reader.next()
        while field is not None and field.name != "file":
            field = await reader.next()
        if field is None:
            return self.json_message("No file", status_code=400)
        chunks, size = [], 0
        while chunk := await field.read_chunk(256 * 1024):
            size += len(chunk)
            if size > MAX_IMAGE_UPLOAD:
                return self.json_message(tr(hass, "Filen är för stor (max {mb} MB)", mb=MAX_IMAGE_UPLOAD // 1048576), status_code=413)
            chunks.append(chunk)
        try:
            image = await mgr.async_add_image_bytes(b"".join(chunks), Path(field.filename or "").stem, photo=request.query.get("photo") == "1")
        except HomeAssistantError as err:
            return self.json_message(str(err), status_code=400)
        return self.json({"image": image})
