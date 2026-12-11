"""The core's platform in Home Assistant: storage, clock, files, calendar … via Home Assistant."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from datetime import datetime, timedelta
import shutil
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_point_in_utc_time, async_track_time_interval
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .core import clock, errors
from .i18n import tr

# The core uses Home Assistant's own date/time functions, and its errors are HomeAssistantErrors
# (so services and the panel show them as before).
clock.use(dt_util)
errors.use(HomeAssistantError)


class HaPlatform:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    async def async_other_users(self) -> list[dict[str, str]]:
        """Home Assistant's own people who may use the remote control (not administrators – they may always)."""
        return [{"id": f"ha:{u.id}", "name": u.name or "", "kind": "ha"}
                for u in await self.hass.auth.async_get_users() if u.is_active and not u.system_generated and not u.is_admin]

    @classmethod
    def of(cls, hass: HomeAssistant) -> HaPlatform:
        """One per Home Assistant (kept beside the integration's data, survives reloads)."""
        key = f"{DOMAIN}_platform"
        if key not in hass.data:
            hass.data[key] = cls(hass)
        return hass.data[key]

    @property
    def language(self) -> str | None:
        return self.hass.config.language

    @property
    def time_zone(self) -> str:
        return self.hass.config.time_zone

    @property
    def media_dirs(self) -> dict[str, str]:
        return dict(getattr(self.hass.config, "media_dirs", None) or {})

    @property
    def objects(self) -> dict[str, Any]:
        return self.hass.data.get(DOMAIN) or {}

    def path(self, *parts: str) -> str:
        return self.hass.config.path(*parts)

    async def run(self, func: Callable[..., Any], *args: Any) -> Any:
        return await self.hass.async_add_executor_job(func, *args)

    def create_task(self, coro: Coroutine[Any, Any, Any]) -> Any:
        return self.hass.async_create_task(coro)

    def store(self, key: str, version: int = 1) -> Store:
        return Store(self.hass, version, key)

    def every(self, interval: timedelta, action: Callable[[datetime], Any]) -> Callable[[], None]:
        return async_track_time_interval(self.hass, action, interval)

    def at(self, when: datetime, action: Callable[[datetime], Any]) -> Callable[[], None]:
        return async_track_point_in_utc_time(self.hass, action, when)

    def local_host(self) -> str:
        from urllib.parse import urlparse  # noqa: PLC0415

        try:
            return urlparse(get_url(self.hass, allow_external=False, allow_cloud=False, prefer_external=False)).hostname
        except NoURLAvailableError as err:
            raise HomeAssistantError(tr(self.hass, "Home Assistant saknar intern adress (Inställningar → System → Nätverk)")) from err

    def speakers(self) -> list[dict[str, Any]]:
        """Home Assistant's media players (TVs and speakers), with whether they are on (for the remote control)."""
        from homeassistant.helpers import entity_registry as er  # noqa: PLC0415

        from .core.const import is_speaker  # noqa: PLC0415

        reg = er.async_get(self.hass)
        out = []
        for st in self.hass.states.async_all("media_player"):
            ent = reg.async_get(st.entity_id)
            out.append({"id": st.entity_id, "name": st.attributes.get("friendly_name") or st.entity_id,
                        "on": st.state not in ("off", "unavailable", "unknown", "standby"),
                        "speaker": is_speaker(ent.platform if ent else None, st.attributes.get("device_class"))})
        return out

    def admin_url(self) -> str | None:
        # In Home Assistant every remote control account is a plain user (Home Assistant's own accounts
        # decide who administers Bildschema), so the web page shows no link to an admin page.
        return None

    def notify(self, message: str, title: str, notification_id: str) -> None:
        persistent_notification.async_create(self.hass, message, title=title, notification_id=notification_id)

    def dismiss(self, notification_id: str) -> None:
        persistent_notification.async_dismiss(self.hass, notification_id)

    async def calendar_events(self, calendar: str, start: datetime, end: datetime) -> list[dict[str, Any]]:
        response = await self.hass.services.async_call(
            "calendar",
            "get_events",
            {"entity_id": calendar, "start_date_time": start, "end_date_time": end},
            blocking=True,
            return_response=True,
        )
        return (response or {}).get(calendar, {}).get("events", [])

    async def fetch_media(self, media_id: str, refresh_token_id: str | None) -> bytes:
        """A picture from a media source that isn't a local folder (e.g. a photo integration)."""
        from homeassistant.components import media_source  # noqa: PLC0415
        from homeassistant.components.http.auth import async_sign_path  # noqa: PLC0415
        from homeassistant.helpers.aiohttp_client import async_get_clientsession  # noqa: PLC0415
        from homeassistant.helpers.network import get_url  # noqa: PLC0415

        play = await media_source.async_resolve_media(self.hass, media_id, None)
        url = play.url
        if url.startswith("/"):
            url = get_url(self.hass, allow_external=False, allow_cloud=False, prefer_external=False) + async_sign_path(
                self.hass, url, timedelta(minutes=5), refresh_token_id=refresh_token_id
            )
        session = async_get_clientsession(self.hass, verify_ssl=False)
        async with session.get(url, timeout=30) as resp:
            resp.raise_for_status()
            return await resp.read()

    def find_ffmpeg(self) -> str | None:
        """Runs in the executor."""
        try:
            from homeassistant.components.ffmpeg import get_ffmpeg_manager  # noqa: PLC0415

            binary = get_ffmpeg_manager(self.hass).binary
            if binary and shutil.which(binary):
                return shutil.which(binary)
        except Exception:  # noqa: BLE001 – the ffmpeg integration is not loaded
            pass
        return shutil.which("ffmpeg")

    async def reload(self) -> None:
        entries = self.hass.config_entries.async_entries(DOMAIN)
        if entries:
            await self.hass.config_entries.async_reload(entries[0].entry_id)
