"""Websocket API and the picture view used by the sidebar panel."""

from __future__ import annotations

import secrets
import time
from datetime import timedelta
from typing import Any

import voluptuous as vol
from aiohttp import web

from homeassistant.components import websocket_api
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.http import KEY_HASS

from .const import CUES, DOMAIN, VERSION
from . import control
from .core import backup
from .platform_ha import HaPlatform

IMAGE_API = "/api/bildschema/image"
STILL_API = "/api/bildschema/still"
PHOTO_API = "/api/bildschema/photo"
HM = vol.Match(r"^\d{1,2}:\d{2}$")
BOARD = vol.Schema(
    {
        vol.Optional("id"): vol.Any(None, str),
        vol.Required("type"): vol.In(["highscore", "checklist", "photos", "web"]),
        vol.Optional("title", default=""): vol.All(str, vol.Length(max=120)),
        # high score
        vol.Optional("unit"): vol.All(str, vol.Length(max=30)),
        vol.Optional("order"): vol.In(["desc", "asc"]),
        vol.Optional("sep"): vol.In([".", ",", " ", "\u202f", ""]),
        vol.Optional("top"): vol.All(vol.Coerce(int), vol.Range(min=1, max=50)),
        vol.Optional("rows"): [vol.Schema({vol.Optional("id"): vol.Any(None, str), vol.Required("name"): vol.All(str, vol.Length(max=60)),
                                            vol.Optional("score", default=0): vol.Coerce(float)}, extra=vol.REMOVE_EXTRA)],
        # checklist
        vol.Optional("items"): [vol.Schema({vol.Optional("id"): vol.Any(None, str), vol.Required("text"): vol.All(str, vol.Length(max=200)),
                                             vol.Optional("image"): vol.Any(None, str)}, extra=vol.REMOVE_EXTRA)],
        vol.Optional("reset"): vol.In(["daily", "manual"]),
        vol.Optional("reset_time"): HM,
        # photo frame
        vol.Optional("images"): [str],
        vol.Optional("folder"): vol.Any(None, vol.All(str, vol.Length(max=400))),
        vol.Optional("subfolders"): bool,
        vol.Optional("seconds"): vol.All(vol.Coerce(int), vol.Range(min=4, max=3600)),
        vol.Optional("kenburns"): bool,
        vol.Optional("shuffle"): bool,
        # web page
        vol.Optional("url"): vol.Any(None, vol.All(str, vol.Length(max=2000))),
        vol.Optional("zoom"): vol.All(vol.Coerce(int), vol.Range(min=25, max=400)),
        vol.Optional("reload"): vol.All(vol.Coerce(int), vol.Range(min=0, max=1440)),
        vol.Optional("clock"): bool,
    },
    extra=vol.REMOVE_EXTRA,
)
PLACE = vol.Schema(
    {
        vol.Optional("boards", default=[]): [str],
        vol.Optional("mode", default="off"): vol.In(["off", "idle", "calendar", "schedule"]),
        vol.Optional("schedule", default=[]): [vol.Schema({vol.Optional("days", default=[]): [vol.All(vol.Coerce(int), vol.Range(min=0, max=6))],
                                                          vol.Required("from"): HM, vol.Required("to"): HM}, extra=vol.REMOVE_EXTRA)],
        vol.Optional("night", default=False): bool,
        vol.Optional("turn_on", default=False): bool,
        vol.Optional("rotate", default=30): vol.All(vol.Coerce(int), vol.Range(min=5, max=3600)),
    },
    extra=vol.REMOVE_EXTRA,
)
NIGHT = vol.Schema({vol.Optional("enabled", default=False): bool, vol.Optional("from", default="22:00"): HM, vol.Optional("to", default="06:00"): HM})

CUE = vol.Schema(
    {
        vol.Optional("mode", default="off"): vol.In(["off", "sound", "tts", "inherit"]),
        vol.Optional("sound"): vol.Any(None, str),
        vol.Optional("text", default=""): vol.All(str, vol.Length(max=300)),
        vol.Optional("seconds"): vol.All(vol.Coerce(int), vol.Range(min=1, max=3600)),
    }
)
STEP_SOUND = vol.Schema(
    {
        vol.Optional("own_targets", default=False): bool,
        vol.Optional("players", default=[]): [str],
        vol.Optional("browser", default=False): bool,
        vol.Optional("volume"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100))),
        vol.Optional("cues", default={}): {vol.In(["start", "warn", "stop"]): CUE},
    }
)
VIEW = vol.Schema(
    {
        vol.Optional("fit", default="contain"): vol.In(["contain", "cover"]),
        vol.Optional("x", default=50): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
        vol.Optional("y", default=50): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
        vol.Optional("zoom", default=1): vol.All(vol.Coerce(float), vol.Range(min=1, max=4)),
        vol.Optional("lock_x", default=False): bool,
    }
)
LIGHT = vol.Schema(
    {
        vol.Optional("on", default=False): bool,
        vol.Optional("lights", default=[]): [vol.All(str, vol.Match(r"^light\.[a-z0-9_]+$"))],
        vol.Optional("duration", default=30): vol.All(vol.Coerce(float), vol.Range(min=0, max=180)),
        vol.Optional("offset", default=0): vol.All(vol.Coerce(float), vol.Range(min=-120, max=120)),
        vol.Optional("bri_from", default=0): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
        vol.Optional("bri_to", default=100): vol.All(vol.Coerce(float), vol.Range(min=1, max=100)),
        vol.Optional("k_from"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1000, max=10000))),
        vol.Optional("k_to", default=3000): vol.All(vol.Coerce(int), vol.Range(min=1000, max=10000)),
        vol.Optional("color", default=True): bool,
        vol.Optional("fade", default=2): vol.All(vol.Coerce(float), vol.Range(min=0, max=60)),
    },
    extra=vol.REMOVE_EXTRA,
)
STEP = vol.Schema(
    {
        vol.Optional("id"): vol.Any(None, str),
        vol.Optional("title", default=""): vol.All(str, vol.Length(max=120)),
        vol.Required("minutes"): vol.All(vol.Coerce(float), vol.Range(min=0, max=24 * 60)),
        vol.Optional("image"): vol.Any(None, str),
        vol.Optional("sound"): vol.Any(None, STEP_SOUND),
        vol.Optional("view"): vol.Any(None, {vol.Optional("row"): VIEW, vol.Optional("big"): VIEW}),
        vol.Optional("still"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=0))),
        vol.Optional("light"): vol.Any(None, LIGHT),
    }
)
SOUND = vol.Schema(
    {
        vol.Optional("players", default=[]): [str],
        vol.Optional("browser", default=False): bool,
        vol.Optional("volume"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100))),
        vol.Optional("cues", default={}): {vol.In(CUES): CUE},
    }
)
ROUTINE = vol.Schema(
    {
        vol.Optional("id"): vol.Any(None, str),
        vol.Required("name"): vol.All(str, vol.Length(min=1, max=120)),
        vol.Optional("steps", default=[]): [STEP],
        vol.Optional("sound"): vol.Any(None, SOUND),
        vol.Optional("screens"): vol.Any(None, [str]),
        vol.Optional("keep_light", default=False): bool,
        vol.Optional("agenda", default=False): bool,
    }
)
SCREEN = vol.Schema(
    {
        vol.Required("id"): str,
        vol.Optional("name", default=""): str,
        vol.Required("type"): vol.In(["webos", "android", "samsung", "pi"]),
        vol.Optional("enabled", default=True): bool,
        vol.Optional("routines", default=[]): [str],
        vol.Optional("minutes_before", default=2): vol.All(vol.Coerce(float), vol.Range(min=0, max=120)),
        vol.Optional("turn_off", default=False): bool,
        vol.Optional("entity", default=""): vol.Any(None, str),
        vol.Optional("mac", default=""): vol.Any(None, str),
        vol.Optional("off_source"): vol.Any(None, str),
        vol.Optional("press_ok", default=True): bool,
        # Volume during the routine, 0–100 (None = leave as it is); put back afterwards.
        vol.Optional("volume"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100))),
        vol.Optional("host", default=""): str,
        vol.Optional("port", default=22): vol.All(vol.Coerce(int), vol.Range(min=1, max=65535)),
        vol.Optional("username", default=""): str,
        vol.Optional("auth", default="key"): vol.In(["key", "password"]),
        vol.Optional("password", default=""): str,
        vol.Optional("cec", default=False): bool,
        vol.Optional("screen_power", default=True): bool,
    }
)
SETTINGS = vol.Schema(
    {
        vol.Optional("calendar"): vol.Any(None, str),
        vol.Optional("tts_engine"): vol.Any(None, str),
        vol.Optional("screens"): [SCREEN],
        vol.Optional("default_screens"): vol.Any(None, [str]),
        vol.Optional("idle_black"): bool,
        vol.Optional("port"): vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
        vol.Optional("http"): bool,
        vol.Optional("https"): bool,
        vol.Optional("https_port"): vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
        vol.Optional("cert_file"): str,
        vol.Optional("key_file"): str,
        vol.Optional("require_key"): bool,
        vol.Optional("theme"): vol.In(["dark", "light"]),
        vol.Optional("show_seconds"): bool,
        vol.Optional("show_total"): bool,
        vol.Optional("dim_done"): bool,
        vol.Optional("animate_row"): bool,
        vol.Optional("blur_bg"): bool,
        vol.Optional("lead_minutes"): vol.All(vol.Coerce(float), vol.Range(min=0, max=24 * 60)),
        vol.Optional("linger_minutes"): vol.All(vol.Coerce(float), vol.Range(min=0, max=24 * 60)),
    }
)


def _mgr(hass: HomeAssistant):
    return hass.data[DOMAIN]["manager"]


@callback
def async_register(hass: HomeAssistant) -> None:
    if hass.data.get(f"{DOMAIN}_ws"):
        return
    hass.data[f"{DOMAIN}_ws"] = True
    for handler in (
        ws_get,
        ws_save_routines,
        ws_save_settings,
        ws_new_key,
        ws_upload_image,
        ws_delete_image,
        ws_delete_sound,
        ws_test_sound,
        ws_test_screen,
        ws_light_test,
        ws_import_media,
        ws_frame,
        ws_preview_state,
        ws_ssh_key,
        ws_start_now,
        ws_stop_now,
        ws_tls_status,
        ws_tls_setup,
        ws_save_boards,
        ws_boards,
        ws_board_show,
        ws_board_stop,
        ws_board_check,
        ws_board_reset,
        ws_media_folders,
        ws_preview_board,
        ws_agenda,
        ws_backup_info,
        ws_backup_undo,
        ws_agenda_check,
        ws_agenda_close,
    ):
        websocket_api.async_register_command(hass, handler)
    hass.http.register_view(ImageView())
    hass.http.register_view(StillView())
    hass.http.register_view(PhotoView())


# ---------------------------------------------------------------- backup
@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/backup_info"})
@websocket_api.async_response
async def ws_backup_info(hass, connection, msg) -> None:
    """Whether the last restore can be undone (and when the copy was made)."""
    connection.send_result(msg["id"], {"undo": await backup.async_undo_info(HaPlatform.of(hass))})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/backup_undo"})
@websocket_api.async_response
async def ws_backup_undo(hass, connection, msg) -> None:
    async def run():
        await backup.async_undo(HaPlatform.of(hass))
        return {"ok": True}

    await _run(connection, msg, run(), hass)


# ---------------------------------------------------------------- agendas (open to every user)
async def _agenda_list(hass, connection) -> list[dict[str, Any]]:
    mgr = _mgr(hass)
    out = []
    for inst in await mgr.async_agendas_now():
        r = inst["routine"]
        steps = []
        for st in r.get("steps", []):
            img = st.get("image") if st.get("image") and mgr.image_path(st["image"]) else None
            url = None
            if img:
                path = f"{STILL_API}/{img}/{int(st.get('still') or 0)}" if mgr.frames(img) > 1 else f"{IMAGE_API}/{img}"
                url = async_sign_path(hass, path, timedelta(hours=2), refresh_token_id=connection.refresh_token_id)
            steps.append({"id": st.get("id"), "title": st.get("title", ""), "image": url, "done": st.get("id") in inst["done"]})
        out.append({"key": inst["key"], "id": r["id"], "name": r.get("name", ""), "start": inst["start"].isoformat(),
                    "end": None if inst["manual"] else inst["end"].isoformat(), "manual": inst["manual"], "steps": steps})
    return out


@websocket_api.websocket_command({vol.Required("type"): "bildschema/agenda"})
@websocket_api.async_response
async def ws_agenda(hass, connection, msg) -> None:
    """The agendas on the screens now, with what has been ticked off."""
    connection.send_result(msg["id"], {"agendas": await _agenda_list(hass, connection)})


@websocket_api.websocket_command(
    {vol.Required("type"): "bildschema/agenda_check", vol.Required("key"): str, vol.Required("step"): str, vol.Required("done"): bool}
)
@websocket_api.async_response
async def ws_agenda_check(hass, connection, msg) -> None:
    async def run():
        await _mgr(hass).async_agenda_check(msg["key"], msg["step"], msg["done"])
        return {"agendas": await _agenda_list(hass, connection)}

    await _run(connection, msg, run(), hass)


@websocket_api.websocket_command({vol.Required("type"): "bildschema/agenda_close", vol.Required("key"): str})
@websocket_api.async_response
async def ws_agenda_close(hass, connection, msg) -> None:
    async def run():
        await _mgr(hass).async_agenda_close(msg["key"])
        hass.async_create_task(hass.data[DOMAIN]["screens"].async_after_stop())
        return {"agendas": await _agenda_list(hass, connection)}

    await _run(connection, msg, run(), hass)


def _payload(hass: HomeAssistant, connection) -> dict[str, Any]:
    mgr = _mgr(hass)
    data = mgr.export()
    if boards := hass.data[DOMAIN].get("boards"):
        data["boards"] = boards.export()
    for image in data["images"]:
        image["url"] = async_sign_path(
            hass, f"{IMAGE_API}/{image['id']}", timedelta(days=1), refresh_token_id=connection.refresh_token_id
        )
        if int(image.get("frames") or 1) > 1:
            # Moving pictures are shown still in the panel (they move when the pointer is over them).
            image["still_url"] = async_sign_path(
                hass, f"{STILL_API}/{image['id']}/0", timedelta(days=1), refresh_token_id=connection.refresh_token_id
            )
    for sound in data["sounds"]:
        sound["url"] = f"/api/bildschema/sound/{sound['id']}"
    data["screen_status"] = dict(hass.data[DOMAIN]["screens"].last)
    data["screen_seen"] = dict(hass.data[DOMAIN]["screens"].seen)
    data["ssh_public_key"] = hass.data[DOMAIN]["screens"].public_key
    data["version"] = VERSION
    return data


async def _run(connection, msg, coro, hass) -> None:
    try:
        result = await coro
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "failed", str(err))
        return
    connection.send_result(msg["id"], result if result is not None else _payload(hass, connection))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/get"})
@callback
def ws_get(hass, connection, msg) -> None:
    connection.send_result(msg["id"], _payload(hass, connection))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/save_routines", vol.Required("routines"): [ROUTINE]})
@websocket_api.async_response
async def ws_save_routines(hass, connection, msg) -> None:
    await _run(connection, msg, _mgr(hass).async_set_routines(msg["routines"]), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/save_settings", vol.Required("settings"): SETTINGS})
@websocket_api.async_response
async def ws_save_settings(hass, connection, msg) -> None:
    mgr = _mgr(hass)

    async def save():
        mgr.settings.update(msg["settings"])
        await mgr.async_save()
        await hass.data[DOMAIN]["server"].async_apply()

    await _run(connection, msg, save(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/new_key"})
@websocket_api.async_response
async def ws_new_key(hass, connection, msg) -> None:
    mgr = _mgr(hass)
    mgr.settings["key"] = secrets.token_urlsafe(12)
    await _run(connection, msg, mgr.async_save(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "bildschema/upload_image", vol.Optional("name", default=""): str, vol.Required("data"): str}
)
@websocket_api.async_response
async def ws_upload_image(hass, connection, msg) -> None:
    async def upload():
        image = await _mgr(hass).async_add_image(msg["name"], msg["data"])
        return {"image": image, **_payload(hass, connection)}

    await _run(connection, msg, upload(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/delete_image", vol.Required("image_id"): str})
@websocket_api.async_response
async def ws_delete_image(hass, connection, msg) -> None:
    await _run(connection, msg, _mgr(hass).async_delete_image(msg["image_id"]), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/start_now", vol.Required("routine_id"): str})
@websocket_api.async_response
async def ws_start_now(hass, connection, msg) -> None:
    await _run(connection, msg, _mgr(hass).async_start_now(msg["routine_id"]), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/stop_now"})
@websocket_api.async_response
async def ws_stop_now(hass, connection, msg) -> None:
    async def run():
        await _mgr(hass).async_stop_now()
        hass.async_create_task(hass.data[DOMAIN]["screens"].async_after_stop())

    await _run(connection, msg, run(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/delete_sound", vol.Required("sound_id"): str})
@websocket_api.async_response
async def ws_delete_sound(hass, connection, msg) -> None:
    await _run(connection, msg, _mgr(hass).async_delete_sound(msg["sound_id"]), hass)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "bildschema/test_sound",
        vol.Required("players"): [str],
        vol.Required("cue"): CUE,
        vol.Optional("volume"): vol.Any(None, vol.Coerce(float)),
        vol.Optional("routine", default=""): str,
    }
)
@websocket_api.async_response
async def ws_test_sound(hass, connection, msg) -> None:
    async def test():
        await hass.data[DOMAIN]["sounds"].async_test(msg["players"], msg["cue"], msg.get("volume"), msg["routine"])
        return {"ok": True}

    try:
        await _run(connection, msg, test(), hass)
    except Exception as err:  # noqa: BLE001 – e.g. a speaker that refuses the URL
        connection.send_error(msg["id"], "failed", str(err))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/light_test", vol.Required("light"): LIGHT})
@websocket_api.async_response
async def ws_light_test(hass, connection, msg) -> None:
    """The whole wake-up light in 30 seconds, then the lamps go back as they were (runs on by itself)."""
    hass.async_create_task(hass.data[DOMAIN]["wakelight"].async_test(msg["light"]))
    connection.send_result(msg["id"], {"ok": True})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "bildschema/test_screen", vol.Required("screen"): SCREEN, vol.Required("action"): vol.In(["on", "off", "test"])}
)
@websocket_api.async_response
async def ws_test_screen(hass, connection, msg) -> None:
    try:
        text = await hass.data[DOMAIN]["screens"].async_run(msg["screen"], msg["action"])
    except Exception as err:  # noqa: BLE001 – shown in the panel
        connection.send_error(msg["id"], "failed", str(err))
        return
    connection.send_result(msg["id"], {"text": text})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "bildschema/import_media", vol.Required("media_content_id"): str, vol.Optional("name", default=""): str}
)
@websocket_api.async_response
async def ws_import_media(hass, connection, msg) -> None:
    async def run():
        image = await _mgr(hass).async_import_media(msg["media_content_id"], msg["name"], connection.refresh_token_id)
        return {"image": image, **_payload(hass, connection)}

    await _run(connection, msg, run(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "bildschema/frame", vol.Required("image_id"): str, vol.Required("frame"): vol.Coerce(int)}
)
@websocket_api.async_response
async def ws_frame(hass, connection, msg) -> None:
    async def run():
        return {"url": await _mgr(hass).async_still_data_url(msg["image_id"], msg["frame"])}

    await _run(connection, msg, run(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "bildschema/preview_state",
        vol.Optional("routine"): vol.Any(None, str),
        vol.Optional("position", default=0): vol.Coerce(float),
        vol.Optional("place"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def ws_preview_state(hass, connection, msg) -> None:
    """The display page's state for the panel's preview; pictures as signed addresses in HA."""

    # The same signed address is reused for a while, so the preview doesn't redraw every second.
    cache = hass.data.setdefault(f"{DOMAIN}_signed", {})
    now = time.monotonic()

    def signed(path: str) -> str:
        key = (connection.refresh_token_id, path)
        hit = cache.get(key)
        if hit and now - hit[1] < 1800:
            return hit[0]
        url = async_sign_path(hass, path, timedelta(hours=1), refresh_token_id=connection.refresh_token_id)
        cache[key] = (url, now)
        return url

    async def run():
        preview = {"routine": msg.get("routine"), "position": msg["position"]} if msg.get("routine") else None
        state = await _mgr(hass).async_display_state(
            lambda image_id: signed(f"{IMAGE_API}/{image_id}"),
            None,
            lambda image_id, frame: signed(f"{STILL_API}/{image_id}/{frame}"),
            preview=preview,
        )
        if not preview and (boards := hass.data[DOMAIN].get("boards")):
            # "As the screens show it now": with that place's boards (or night), like the real page.
            await boards.async_apply(
                state, msg.get("place") or "http:full",
                lambda image_id: signed(f"{IMAGE_API}/{image_id}"), lambda board_id, key: signed(f"{PHOTO_API}/{board_id}/{key}"),
            )
        return state

    await _run(connection, msg, run(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/ssh_key"})
@websocket_api.async_response
async def ws_ssh_key(hass, connection, msg) -> None:
    try:
        key = await hass.data[DOMAIN]["screens"].async_public_key()
    except Exception as err:  # noqa: BLE001
        connection.send_error(msg["id"], "failed", str(err))
        return
    connection.send_result(msg["id"], {"key": key})


class ImageView(HomeAssistantView):
    """Pictures for the panel (logged-in users, or a signed path)."""

    url = IMAGE_API + "/{image_id}"
    name = "api:bildschema:image"
    requires_auth = True

    async def get(self, request: web.Request, image_id: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        mgr = hass.data.get(DOMAIN, {}).get("manager")
        path = mgr.image_path(image_id) if mgr else None
        if path is None or not await hass.async_add_executor_job(path.is_file):
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})


class StillView(HomeAssistantView):
    """Still frames of moving pictures, for the panel's preview (logged-in users, or a signed path)."""

    url = STILL_API + "/{image_id}/{frame}"
    name = "api:bildschema:still"
    requires_auth = True

    async def get(self, request: web.Request, image_id: str, frame: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        mgr = hass.data.get(DOMAIN, {}).get("manager")
        try:
            path = await mgr.async_still_path(image_id, int(frame)) if mgr else None
        except ValueError:
            path = None
        if path is None:
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/tls_status"})
@websocket_api.async_response
async def ws_tls_status(hass, connection, msg) -> None:
    await _run(connection, msg, hass.data[DOMAIN]["tls"].async_status(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "bildschema/tls_setup",
        vol.Required("name"): str,
        vol.Required("token"): str,
        vol.Optional("replace", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_tls_setup(hass, connection, msg) -> None:
    tls = hass.data[DOMAIN]["tls"]

    async def go():
        tls.async_start_setup(msg["name"], msg["token"], msg["replace"])
        return await tls.async_status()

    await _run(connection, msg, go(), hass)


def _boards(hass):
    return hass.data[DOMAIN]["boards"]


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "bildschema/save_boards", vol.Required("boards"): [BOARD], vol.Required("places"): {str: PLACE}, vol.Required("night"): NIGHT}
)
@websocket_api.async_response
async def ws_save_boards(hass, connection, msg) -> None:
    async def run():
        await _boards(hass).async_set(msg["boards"], msg["places"], msg["night"])
        return _boards(hass).export()

    await _run(connection, msg, run(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "bildschema/board_check", vol.Required("board"): str, vol.Required("item"): str, vol.Optional("done"): vol.Any(None, bool)}
)
@websocket_api.async_response
async def ws_board_check(hass, connection, msg) -> None:
    async def run():
        await _boards(hass).async_check(msg["board"], msg["item"], msg.get("done"))
        return _boards(hass).export()

    await _run(connection, msg, run(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/board_reset", vol.Required("board"): str})
@websocket_api.async_response
async def ws_board_reset(hass, connection, msg) -> None:
    async def run():
        await _boards(hass).async_reset(msg["board"])
        return _boards(hass).export()

    await _run(connection, msg, run(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/media_folders"})
@websocket_api.async_response
async def ws_media_folders(hass, connection, msg) -> None:
    async def run():
        return {"folders": await _boards(hass).async_media_folders()}

    await _run(connection, msg, run(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/preview_board", vol.Required("boards"): [str], vol.Optional("rotate", default=30): vol.Coerce(int)})
@websocket_api.async_response
async def ws_preview_board(hass, connection, msg) -> None:
    """The display state with these boards, for the preview in the panel (signed addresses)."""
    cache = hass.data.setdefault(f"{DOMAIN}_signed", {})
    now = time.monotonic()

    def signed(path: str) -> str:
        key = (connection.refresh_token_id, path)
        hit = cache.get(key)
        if hit and now - hit[1] < 1800:
            return hit[0]
        url = async_sign_path(hass, path, timedelta(hours=1), refresh_token_id=connection.refresh_token_id)
        cache[key] = (url, now)
        return url

    async def run():
        state = await _mgr(hass).async_display_state(lambda image_id: signed(f"{IMAGE_API}/{image_id}"))
        state["routine"] = None
        state["board"] = await _boards(hass).async_board_state(
            {"rotate": msg["rotate"]},
            lambda image_id: signed(f"{IMAGE_API}/{image_id}"),
            lambda board_id, key: signed(f"{PHOTO_API}/{board_id}/{key}"),
            force=msg["boards"],
        )
        return state

    await _run(connection, msg, run(), hass)


class PhotoView(HomeAssistantView):
    """Photos from a board's folder, for the panel's preview (logged-in users, or a signed path)."""

    url = PHOTO_API + "/{board_id}/{key}"
    name = "api:bildschema:photo"
    requires_auth = True

    async def get(self, request: web.Request, board_id: str, key: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        boards = hass.data.get(DOMAIN, {}).get("boards")
        path = await boards.async_photo(board_id, key) if boards else None
        if path is None:
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/boards"})
@callback
def ws_boards(hass, connection, msg) -> None:
    connection.send_result(msg["id"], _boards(hass).export())


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/board_show", vol.Required("board"): str, vol.Required("place"): str})
@websocket_api.async_response
async def ws_board_show(hass, connection, msg) -> None:
    """Show a board now on one address or screen (a screen that is off is turned on)."""

    async def run():
        await control.async_show(hass, msg["place"], msg["board"])
        return _boards(hass).export()

    await _run(connection, msg, run(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/board_stop", vol.Required("place"): str})
@websocket_api.async_response
async def ws_board_stop(hass, connection, msg) -> None:
    """Stop "show now"; a screen is put back (and turned off if it was off before)."""

    async def run():
        await control.async_stop(hass, msg["place"])
        return _boards(hass).export()

    await _run(connection, msg, run(), hass)
