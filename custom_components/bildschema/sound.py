"""Sound cues on Home Assistant speakers (Sonos, AirPlay via Music Assistant/Apple TV, Chromecast, …).

Cues are worked out from the same schedule as the display and played by HA itself,
so they sound even when no display is open.
"""

from __future__ import annotations

import asyncio

import logging
from typing import Any

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.http import KEY_HASS
from homeassistant.helpers.network import NoURLAvailableError, get_url

from .i18n import tr
from .core import files
from .core.sound import SoundScheduler as _CoreSounds
from .core.sound_cues import fill
from .platform_ha import HaPlatform

_LOGGER = logging.getLogger(__name__)

SOUND_API = "/api/bildschema/sound"
MEDIA_ANNOUNCE = 1048576             # MediaPlayerEntityFeature.MEDIA_ANNOUNCE


class SoundScheduler(_CoreSounds):
    """The core's sound planning, played on Home Assistant's speakers (media players, TTS)."""

    def __init__(self, hass: HomeAssistant, manager) -> None:
        super().__init__(HaPlatform.of(hass), manager)
        self.hass = hass

    def sound_url(self, sound_id: str) -> str:
        base = get_url(self.hass, allow_external=False, allow_cloud=False, prefer_external=False)
        return f"{base}{SOUND_API}/{sound_id}"

    async def _deliver(self, players: list[str], cue: dict[str, Any], volume: float | None, values: dict[str, Any], raise_errors: bool) -> None:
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
        async def one(player: str) -> None:
            state = self.hass.states.get(player)
            features = int(state.attributes.get("supported_features", 0)) if state else 0
            data: dict[str, Any] = {"entity_id": player, "media_content_id": url, "media_content_type": "music"}
            # "Announce" pauses music, plays the sound and resumes (Sonos, Music Assistant, …).
            if features & MEDIA_ANNOUNCE:
                data["announce"] = True
                if volume:
                    data["extra"] = {"volume": max(0.0, min(1.0, float(volume) / 100))}
            await self.hass.services.async_call("media_player", "play_media", data, blocking=raise_errors)

        # All at once (one after the other, each speaker's start-up added up).
        results = await asyncio.gather(*(one(pl) for pl in players), return_exceptions=True)
        if raise_errors:
            for res in results:
                if isinstance(res, BaseException):
                    raise res


class SoundView(HomeAssistantView):
    """Sound files for speakers. No login: speakers can't log in, and the files are not private."""

    url = SOUND_API + "/{sound_id}"
    name = "api:bildschema:sound"
    requires_auth = False

    async def get(self, request: web.Request, sound_id: str) -> web.StreamResponse:
        return await files.sound(HaPlatform.of(request.app[KEY_HASS]), sound_id)


def _admin(request: web.Request) -> bool:
    user = request.get("hass_user")
    return user is not None and user.is_admin


class UploadSoundView(HomeAssistantView):
    """Upload of sound clips (multipart, field "file"), streamed to disk; admins only."""

    url = "/api/bildschema/upload_sound"
    name = "api:bildschema:upload_sound"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        if not _admin(request):
            return self.json_message("Admin only", status_code=403)
        return await files.upload_sound(HaPlatform.of(request.app[KEY_HASS]), request)


class UploadImageView(HomeAssistantView):
    """Upload of picture files (multipart, field "file"); admins only. Moving GIFs keep their animation."""

    url = "/api/bildschema/upload_image"
    name = "api:bildschema:upload_image"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        if not _admin(request):
            return self.json_message("Admin only", status_code=403)
        return await files.upload_image(HaPlatform.of(request.app[KEY_HASS]), request)
