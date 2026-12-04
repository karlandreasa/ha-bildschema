"""Bildschema – a picture timeline of routines, scheduled from a calendar and shown full screen."""

from __future__ import annotations

from pathlib import Path

import voluptuous as vol

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError

from . import websocket
from .const import DOMAIN, PANEL_COMPONENT, PANEL_ICON, PANEL_TITLE, PANEL_URL_PATH, STATIC_URL, VERSION
from .i18n import tr
from .manager import BildschemaManager, _norm
from .server import DisplayServer
from .screens import ScreenControl
from .tls import TlsHelper
from .sound import SoundScheduler, SoundView, UploadImageView, UploadSoundView


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    manager = BildschemaManager(hass)
    await manager.async_load()
    server = DisplayServer(hass, manager)
    sounds = SoundScheduler(hass, manager)
    screens = ScreenControl(hass, manager)
    await screens.async_load()
    tls = TlsHelper(hass, manager, server)
    hass.data[DOMAIN] = {"manager": manager, "server": server, "sounds": sounds, "screens": screens, "tls": tls}

    await _async_register_panel(hass)
    websocket.async_register(hass)
    await server.async_apply()
    if not hass.data.get(f"{DOMAIN}_sound_view"):
        hass.http.register_view(SoundView())
        hass.http.register_view(UploadSoundView())
        hass.http.register_view(UploadImageView())
        hass.data[f"{DOMAIN}_sound_view"] = True
    sounds.start()
    screens.start()
    tls.start()

    async def _start(call: ServiceCall) -> None:
        wanted = _norm(call.data["routine"])
        routine = next((r for r in manager.routines if r["id"] == call.data["routine"] or _norm(r["name"]) == wanted), None)
        if not routine:
            raise HomeAssistantError(tr(hass, "Rutinen finns inte"))
        await manager.async_start_now(routine["id"])

    async def _stop(_call: ServiceCall) -> None:
        await manager.async_stop_now()

    hass.services.async_register(DOMAIN, "start_routine", _start, schema=vol.Schema({vol.Required("routine"): str}))
    hass.services.async_register(DOMAIN, "stop_routine", _stop)
    entry.async_on_unload(lambda: hass.services.async_remove(DOMAIN, "start_routine"))
    entry.async_on_unload(lambda: hass.services.async_remove(DOMAIN, "stop_routine"))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    data = hass.data.pop(DOMAIN, None)
    if data:
        data["sounds"].stop()
        data["screens"].stop()
        data["tls"].stop()
        await data["server"].async_stop()
    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    return True


async def _async_register_panel(hass: HomeAssistant) -> None:
    static_key = f"{DOMAIN}_static_registered"
    if not hass.data.get(static_key):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), False)]
        )
        hass.data[static_key] = True

    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name=PANEL_COMPONENT,
        sidebar_title=tr(hass, PANEL_TITLE),
        sidebar_icon=PANEL_ICON,
        module_url=f"{STATIC_URL}/bildschema-panel.js?v={VERSION}",
        require_admin=True,
        config={},
    )
