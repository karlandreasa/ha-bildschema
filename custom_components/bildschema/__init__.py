"""Bildschema – a picture timeline of routines, scheduled from a calendar and shown full screen."""

from __future__ import annotations

from pathlib import Path

import voluptuous as vol

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError

from . import control, websocket
from .const import DOMAIN, PANEL_COMPONENT, PANEL_ICON, PANEL_TITLE, PANEL_URL_PATH, STATIC_URL, VERSION
from .i18n import tr
from .boards import BoardManager
from .manager import BildschemaManager, _norm
from .server import DisplayServer
from .screens import ScreenControl
from .backup import BackupView, RestoreView
from .tls import TlsHelper
from .wakelight import WakeLight
from .core.users import Users
from .platform_ha import HaPlatform

PLATFORMS = ["select", "switch"]
from .core.showing import Showing
from .sound import SoundScheduler, SoundView, UploadImageView, UploadSoundView


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    manager = BildschemaManager(hass)
    await manager.async_load()
    server = DisplayServer(hass, manager)
    sounds = SoundScheduler(hass, manager)
    screens = ScreenControl(hass, manager)
    await screens.async_load()
    tls = TlsHelper(hass, manager, server)
    boards = BoardManager(hass, manager)
    await boards.async_load()
    wakelight = WakeLight(hass, manager)
    await wakelight.async_load()
    users = Users(HaPlatform.of(hass))
    await users.async_load()
    hass.data[DOMAIN] = {"manager": manager, "server": server, "sounds": sounds, "screens": screens, "tls": tls, "boards": boards,
                         "wakelight": wakelight, "users": users, "showing": Showing(HaPlatform.of(hass))}

    await _async_register_panel(hass)
    websocket.async_register(hass)
    await server.async_apply()
    if not hass.data.get(f"{DOMAIN}_sound_view"):
        hass.http.register_view(SoundView())
        hass.http.register_view(UploadSoundView())
        hass.http.register_view(UploadImageView())
        hass.http.register_view(BackupView())
        hass.http.register_view(RestoreView())
        hass.data[f"{DOMAIN}_sound_view"] = True
    sounds.start()
    boards.start()
    screens.start()
    tls.start()
    wakelight.start()

    async def _on_stop(_event) -> None:
        # Home Assistant is stopping: answer the displays' waiting requests and close the
        # display server at once, so the restart isn't kept waiting.
        boards.stop()
        await server.async_stop()

    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _on_stop))

    async def _start(call: ServiceCall) -> None:
        wanted = _norm(call.data["routine"])
        routine = next((r for r in manager.routines if r["id"] == call.data["routine"] or _norm(r["name"]) == wanted), None)
        if not routine:
            raise HomeAssistantError(tr(hass, "Rutinen finns inte"))
        await control.async_show(hass, f"r:{routine['id']}")

    async def _stop(_call: ServiceCall) -> None:
        await control.async_stop(hass, "r:")

    # Boards: tick off checklist items and give points from automations (boards by title or id).
    async def _check(call: ServiceCall) -> None:
        board = boards.find(call.data["board"], "checklist")
        await boards.async_check(board["id"], call.data["item"], call.data.get("done", True))

    async def _reset(call: ServiceCall) -> None:
        await boards.async_reset(boards.find(call.data["board"], "checklist")["id"])

    async def _points(call: ServiceCall) -> None:
        board = boards.find(call.data["board"], "highscore")
        await boards.async_score(board["id"], call.data["name"], float(call.data["points"]), "add" if call.service == "add_points" else "set")

    # Boards and screens from automations and scripts (places and screens by name or id).
    async def _show(call: ServiceCall) -> None:
        sid = control.find_place(hass, call.data["place"]).split(":", 1)[1]
        await control.async_show(hass, f"b:{boards.find(call.data['board'])['id']}", [sid])

    async def _unshow(call: ServiceCall) -> None:
        await control.async_stop(hass, "b:", [control.find_place(hass, call.data["place"]).split(":", 1)[1]])

    async def _screen(call: ServiceCall) -> None:
        await control.async_screen(hass, control.find_screen(hass, call.data["screen"]), call.service == "screen_on")

    services = {
        "show_board": (_show, vol.Schema({vol.Required("board"): str, vol.Required("place"): str})),
        "stop_board": (_unshow, vol.Schema({vol.Required("place"): str})),
        "screen_on": (_screen, vol.Schema({vol.Required("screen"): str})),
        "screen_off": (_screen, vol.Schema({vol.Required("screen"): str})),
        "start_routine": (_start, vol.Schema({vol.Required("routine"): str})),
        "stop_routine": (_stop, None),
        "check_item": (_check, vol.Schema({vol.Required("board"): str, vol.Required("item"): str, vol.Optional("done", default=True): bool})),
        "reset_checklist": (_reset, vol.Schema({vol.Required("board"): str})),
        "add_points": (_points, vol.Schema({vol.Required("board"): str, vol.Required("name"): str, vol.Optional("points", default=1): vol.Coerce(float)})),
        "set_score": (_points, vol.Schema({vol.Required("board"): str, vol.Required("name"): str, vol.Required("points"): vol.Coerce(float)})),
    }
    for name, (handler, schema) in services.items():
        hass.services.async_register(DOMAIN, name, handler, schema=schema)
        entry.async_on_unload(lambda name=name: hass.services.async_remove(DOMAIN, name))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    data = hass.data.pop(DOMAIN, None)
    if data:
        data["sounds"].stop()
        data["boards"].stop()
        data["screens"].stop()
        data["tls"].stop()
        data["wakelight"].stop()
        await data["server"].async_stop()
    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    return True


async def _async_register_panel(hass: HomeAssistant) -> None:
    static_key = f"{DOMAIN}_static_registered"
    if not hass.data.get(static_key):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "core" / "web"), False)]
        )
        hass.data[static_key] = True
        # The card for ticking off agendas, on every dashboard.
        frontend.add_extra_js_url(hass, f"{STATIC_URL}/bildschema-agenda-card.js?v={VERSION}")

    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name=PANEL_COMPONENT,
        sidebar_title=tr(hass, PANEL_TITLE),
        sidebar_icon=PANEL_ICON,
        module_url=f"{STATIC_URL}/bildschema-panel.js?v={VERSION}",
        # Everyone may open it: those who aren't administrators only see the remote control tab
        # (and the server refuses them everything else).
        require_admin=False,
        config={},
    )
