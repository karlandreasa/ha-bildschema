"""The panel's commands in Home Assistant's websocket (the commands themselves are in the core: core/api.py),
and the addresses that give the panel its pictures."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from aiohttp import web

from homeassistant.components import websocket_api
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.http import KEY_HASS

from .const import DOMAIN
from .core import api
from .core.api import (  # noqa: F401 – the schemas are also used elsewhere in the integration
    BOARD, CUE, IMAGE_API, LIGHT, NIGHT, PHOTO_API, PLACE, ROUTINE, SCREEN, SETTINGS, STEP, STILL_API,
)
from .platform_ha import HaPlatform


def _caller(hass: HomeAssistant, connection) -> api.Caller:
    token = connection.refresh_token_id
    return api.Caller(
        admin=bool(connection.user and connection.user.is_admin),
        token=token,
        sign=lambda path, ttl: async_sign_path(hass, path, ttl, refresh_token_id=token),
        user=f"ha:{connection.user.id}" if connection.user else None,
    )


def _ha_command(cmd: api.Command):
    """One core command as a Home Assistant websocket command (errors are sent as "failed", as before)."""

    async def handle(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
        try:
            result = await api.run(HaPlatform.of(hass), _caller(hass, connection), msg)
        except HomeAssistantError as err:  # the core's errors are HomeAssistantErrors
            connection.send_error(msg["id"], "failed", str(err))
            return
        connection.send_result(msg["id"], result)

    handler = websocket_api.websocket_command(_schema(cmd))(websocket_api.async_response(handle))
    return websocket_api.require_admin(handler) if cmd.admin else handler


def _schema(cmd: api.Command) -> dict:
    import voluptuous as vol  # noqa: PLC0415

    return {vol.Required("type"): cmd.type, **cmd.schema}


@callback
def async_register(hass: HomeAssistant) -> None:
    if hass.data.get(f"{DOMAIN}_ws"):
        return
    hass.data[f"{DOMAIN}_ws"] = True
    for cmd in api.COMMANDS.values():
        websocket_api.async_register_command(hass, _ha_command(cmd))
    hass.http.register_view(ImageView())
    hass.http.register_view(StillView())
    hass.http.register_view(PhotoView())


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
