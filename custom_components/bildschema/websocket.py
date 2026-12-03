"""Websocket API and the picture view used by the sidebar panel."""

from __future__ import annotations

import secrets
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
from homeassistant.util import dt as dt_util

from .const import DOMAIN, VERSION
from .i18n import tr

IMAGE_API = "/api/bildschema/image"

STEP = vol.Schema(
    {
        vol.Optional("id"): vol.Any(None, str),
        vol.Optional("title", default=""): vol.All(str, vol.Length(max=120)),
        vol.Required("minutes"): vol.All(vol.Coerce(float), vol.Range(min=0, max=24 * 60)),
        vol.Optional("image"): vol.Any(None, str),
    }
)
ROUTINE = vol.Schema(
    {
        vol.Optional("id"): vol.Any(None, str),
        vol.Required("name"): vol.All(str, vol.Length(min=1, max=120)),
        vol.Optional("steps", default=[]): [STEP],
    }
)
SETTINGS = vol.Schema(
    {
        vol.Optional("calendar"): vol.Any(None, str),
        vol.Optional("port"): vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
        vol.Optional("https"): bool,
        vol.Optional("cert_file"): str,
        vol.Optional("key_file"): str,
        vol.Optional("require_key"): bool,
        vol.Optional("theme"): vol.In(["dark", "light"]),
        vol.Optional("show_seconds"): bool,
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
        ws_events,
        ws_add_event,
        ws_start_now,
        ws_stop_now,
    ):
        websocket_api.async_register_command(hass, handler)
    hass.http.register_view(ImageView())


def _payload(hass: HomeAssistant, connection) -> dict[str, Any]:
    mgr = _mgr(hass)
    data = mgr.export()
    for image in data["images"]:
        image["url"] = async_sign_path(
            hass, f"{IMAGE_API}/{image['id']}", timedelta(days=1), refresh_token_id=connection.refresh_token_id
        )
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
@websocket_api.websocket_command(
    {vol.Required("type"): "bildschema/events", vol.Optional("days", default=14): vol.All(int, vol.Range(min=1, max=62))}
)
@websocket_api.async_response
async def ws_events(hass, connection, msg) -> None:
    async def events():
        start = dt_util.start_of_local_day()
        found = await _mgr(hass).async_get_events(start, start + timedelta(days=msg["days"]))
        return {
            "events": [
                {
                    **e,
                    "start": e["start"].isoformat() if e["start"] else None,
                    "end": e["end"].isoformat() if e["end"] else None,
                }
                for e in found
            ]
        }

    await _run(connection, msg, events(), hass)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "bildschema/add_event", vol.Required("routine_id"): str, vol.Required("start"): str}
)
@websocket_api.async_response
async def ws_add_event(hass, connection, msg) -> None:
    start = dt_util.parse_datetime(msg["start"])
    if start is None:
        connection.send_error(msg["id"], "invalid", tr(hass, "Ogiltig tid"))
        return
    if start.tzinfo is None:
        start = start.replace(tzinfo=dt_util.get_default_time_zone())
    await _run(connection, msg, _mgr(hass).async_create_event(msg["routine_id"], start), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/start_now", vol.Required("routine_id"): str})
@websocket_api.async_response
async def ws_start_now(hass, connection, msg) -> None:
    await _run(connection, msg, _mgr(hass).async_start_now(msg["routine_id"]), hass)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bildschema/stop_now"})
@websocket_api.async_response
async def ws_stop_now(hass, connection, msg) -> None:
    await _run(connection, msg, _mgr(hass).async_stop_now(), hass)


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
