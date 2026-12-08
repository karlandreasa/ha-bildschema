"""Screens in Home Assistant: the core plans when and does the steps (core/screens.py); this file says how a
single command reaches the TV – through its Home Assistant integration (+ Wake-on-LAN):

  - LG webOS ("LG webOS TV"),
  - Android TV / Google TV / Fire TV ("Android Debug Bridge" or "Android TV Remote"),
  - Samsung Tizen ("Samsung Smart TV"; the browser opens on its start page).

Raspberry Pi screens over SSH: in the core, with asyncssh installed by Home Assistant on first use.
"""

from __future__ import annotations

import importlib
import logging
import re
import shlex
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.requirements import async_process_requirements

from .const import DOMAIN
from .core.errors import error
from .core.remote_cmds import send_wol
from .core.screens import ScreenControl as _CoreScreens
from .core.screens import TvLink, _is_browser
from .i18n import tr
from .platform_ha import HaPlatform

_LOGGER = logging.getLogger(__name__)

ASYNCSSH = "asyncssh>=2.14.0"
WEBOS_BROWSER = "com.webos.app.browser"
SAMSUNG_BROWSER = "org.tizen.browser"
VOLUME_SET = 4  # MediaPlayerEntityFeature.VOLUME_SET
VOLUME_MUTE = 8


class HaTv(TvLink):
    """One TV through its Home Assistant integration."""

    def __init__(self, hass: HomeAssistant, screen: dict[str, Any], entity: str) -> None:
        self.hass = hass
        self.screen = screen
        self.entity = entity
        self.kind = screen["type"]

    # ------------------------------------------------------------ helpers
    def _attr(self, key: str) -> Any:
        state = self.hass.states.get(self.entity)
        return state.attributes.get(key) if state else None

    def _platform(self) -> str | None:
        entry = er.async_get(self.hass).async_get(self.entity)
        return entry.platform if entry else None

    def _sibling(self, domain: str) -> str | None:
        """Another entity of the same device, e.g. the TV's remote."""
        reg = er.async_get(self.hass)
        entry = reg.async_get(self.entity)
        if not entry or not entry.device_id:
            return None
        return next((e.entity_id for e in er.async_entries_for_device(reg, entry.device_id) if e.domain == domain and not e.disabled_by), None)

    async def _call(self, domain: str, service: str, data: dict[str, Any], quiet: bool = False) -> None:
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True)
        except Exception as err:  # noqa: BLE001
            if not quiet:
                raise
            _LOGGER.debug("Bildschema: %s.%s %s failed: %s", domain, service, data, err)

    def _features(self) -> int:
        return int(self._attr("supported_features") or 0)

    # ------------------------------------------------------------ the link
    async def state(self) -> dict[str, Any]:
        state = self.hass.states.get(self.entity)
        attrs = state.attributes if state else {}
        return {
            "on": bool(state and state.state not in ("off", "unavailable", "unknown", "standby")),
            "source": attrs.get("source"),
            "sources": list(attrs.get("source_list") or []),
            "app_id": attrs.get("app_id"),
            "volume": attrs.get("volume_level"),
            "muted": attrs.get("is_volume_muted"),
        }

    async def wake(self) -> None:
        if self.screen.get("mac"):
            await self.hass.async_add_executor_job(send_wol, self.screen["mac"])
        await self._call("media_player", "turn_on", {"entity_id": self.entity}, quiet=True)  # WoL may still work

    async def set_volume(self, level: float) -> None:
        if self._features() & VOLUME_SET:
            await self._call("media_player", "volume_set", {"entity_id": self.entity, "volume_level": level})

    async def set_muted(self, muted: bool) -> None:
        if self._features() & VOLUME_MUTE:
            await self._call("media_player", "volume_mute", {"entity_id": self.entity, "is_volume_muted": muted})

    async def open_url(self, url: str, attempt: int) -> None:
        if self.kind == "webos":
            if attempt % 2 == 1:
                # Older webOS: "open" a URL lets the system pick the browser.
                command, payload = "system.launcher/open", {"target": url}
            else:
                command, payload = "system.launcher/launch", {"id": WEBOS_BROWSER, "params": {"target": url}}
            await self._call("webostv", "command", {"entity_id": self.entity, "command": command, "payload": payload})
        elif self.kind == "android":
            # Opens the address in the TV's web browser (an app that opens web links must be installed,
            # e.g. TV Bro, Chrome or Silk on Fire TV).
            platform = self._platform()
            if platform == "androidtv":
                await self._call("androidtv", "adb_command", {"entity_id": self.entity, "command": f"am start -a android.intent.action.VIEW -d {shlex.quote(url)}"})
            elif platform == "androidtv_remote":
                await self._call("media_player", "play_media", {"entity_id": self.entity, "media_content_type": "url", "media_content_id": url})
            else:
                raise error(tr(self.hass, "Välj tv:n från integrationen Android Debug Bridge eller Android TV Remote"))
        else:
            # Samsung (Tizen): Home Assistant can start the browser but not give it an address, so
            # the browser's start page has to be set to the display page once, on the TV.
            browser = next((x for x in self._attr("source_list") or [] if _is_browser(x)), None)
            if browser:
                await self._call("media_player", "select_source", {"entity_id": self.entity, "source": browser})
            else:
                await self._call("media_player", "play_media", {"entity_id": self.entity, "media_content_type": "app", "media_content_id": SAMSUNG_BROWSER})

    def can_press_ok(self) -> bool:
        return self.kind != "samsung" or bool(self._sibling("remote"))

    async def press_ok(self, attempt: int) -> None:
        if self.kind == "webos":
            if attempt == 1:
                await self._call("webostv", "command", {"entity_id": self.entity, "command": "com.webos.service.ime/sendEnterKey"})
            else:
                await self._call("webostv", "button", {"entity_id": self.entity, "button": "ENTER"})
        elif self.kind == "android":
            if self._platform() == "androidtv":
                await self._call("androidtv", "adb_command", {"entity_id": self.entity, "command": "input keyevent 23"})
            elif remote := self._sibling("remote"):
                await self._call("remote", "send_command", {"entity_id": remote, "command": ["DPAD_CENTER"]})
        elif remote := self._sibling("remote"):
            await self._call("remote", "send_command", {"entity_id": remote, "command": ["KEY_ENTER"]})

    async def close_browser(self, snap: dict[str, Any] | None) -> None:
        if self.kind == "webos":
            await self._call("webostv", "command", {"entity_id": self.entity, "command": "system.launcher/close", "payload": {"id": WEBOS_BROWSER}})
        elif self.kind == "android":
            app = (snap or {}).get("browser_app")
            if self._platform() == "androidtv":
                if app and re.fullmatch(r"[A-Za-z0-9_.]+", app):
                    await self._call("androidtv", "adb_command", {"entity_id": self.entity, "command": f"am force-stop {app}"})
                else:
                    await self._call("androidtv", "adb_command", {"entity_id": self.entity, "command": "input keyevent 3"})  # HOME
            elif remote := self._sibling("remote"):
                await self._call("remote", "send_command", {"entity_id": remote, "command": ["HOME"]})
        elif remote := self._sibling("remote"):
            await self._call("remote", "send_command", {"entity_id": remote, "command": ["KEY_EXIT"]})

    async def return_to_app(self, snap: dict[str, Any]) -> None:
        if self._platform() == "androidtv_remote":
            await self._call("media_player", "play_media", {"entity_id": self.entity, "media_content_type": "app", "media_content_id": snap["app_id"]})
        elif snap.get("source"):
            await self._call("media_player", "select_source", {"entity_id": self.entity, "source": snap["source"]})

    async def select_source(self, source: str) -> None:
        await self._call("media_player", "select_source", {"entity_id": self.entity, "source": source})

    async def turn_off(self) -> None:
        await self._call("media_player", "turn_off", {"entity_id": self.entity})


class ScreenControl(_CoreScreens):
    """The core's screens, with the TVs reached through Home Assistant."""

    SSH_KEY_COMMENT = "bildschema@homeassistant"

    def __init__(self, hass: HomeAssistant, manager) -> None:
        super().__init__(HaPlatform.of(hass), manager)
        self.hass = hass

    def _tv_link(self, screen: dict[str, Any], entity: str) -> TvLink:
        return HaTv(self.hass, screen, entity)

    async def _asyncssh(self):
        await async_process_requirements(self.hass, f"{DOMAIN}.ssh", [ASYNCSSH])
        return await self.hass.async_add_executor_job(importlib.import_module, "asyncssh")
