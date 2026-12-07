"""Backup download / restore over HTTP for the panel (admins only). The backup itself is in the core."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from aiohttp import web
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.exceptions import HomeAssistantError

from .core.backup import MAX_RESTORE_BYTES, async_make_zip, async_restore, password_header
from .i18n import tr
from .platform_ha import HaPlatform


def _admin(request: web.Request) -> bool:
    user = request.get("hass_user")
    return user is not None and user.is_admin


class BackupView(HomeAssistantView):
    """GET: the backup as a .zip file (admins only). POST {"password": …}: the same, protected with the password."""

    url = "/api/bildschema/backup"
    name = "api:bildschema:backup"
    requires_auth = True

    async def get(self, request: web.Request) -> web.StreamResponse:
        return await self._send(request, None)

    async def post(self, request: web.Request) -> web.StreamResponse:
        try:
            password = str((await request.json()).get("password") or "") or None
        except ValueError:
            password = None
        return await self._send(request, password)

    async def _send(self, request: web.Request, password: str | None) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        if not _admin(request):
            return self.json_message("Admin only", status_code=403)
        tmp = Path(tempfile.mkstemp(suffix=".zip")[1])
        try:
            await async_make_zip(HaPlatform.of(hass), tmp, password=password)
            name = f"bildschema-{time.strftime('%Y-%m-%d-%H%M')}{'-skyddad' if password else ''}.zip"
            resp = web.StreamResponse(headers={"Content-Type": "application/zip", "Content-Disposition": f'attachment; filename="{name}"',
                                               "Content-Length": str(tmp.stat().st_size)})
            await resp.prepare(request)
            with tmp.open("rb") as fh:  # noqa: ASYNC230 – small reads
                while chunk := await hass.async_add_executor_job(fh.read, 1024 * 1024):
                    await resp.write(chunk)
            await resp.write_eof()
            return resp
        finally:
            await hass.async_add_executor_job(lambda: tmp.unlink(missing_ok=True))


class RestoreView(HomeAssistantView):
    """POST: the .zip file as the body (admins only). Everything in Bildschema is replaced."""

    url = "/api/bildschema/restore"
    name = "api:bildschema:restore"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass = request.app[KEY_HASS]
        if not _admin(request):
            return self.json_message("Admin only", status_code=403)
        tmp = Path(tempfile.mkstemp(suffix=".zip")[1])
        try:
            size = 0
            with tmp.open("wb") as fh:  # noqa: ASYNC230
                while chunk := await request.content.read(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_RESTORE_BYTES:
                        return self.json_message(tr(hass, "Filen är för stor."), status_code=413)
                    await hass.async_add_executor_job(fh.write, chunk)
            await async_restore(HaPlatform.of(hass), tmp, password=password_header(request.headers.get("X-Bildschema-Password")))
        except HomeAssistantError as err:
            return self.json_message(str(err), status_code=400)
        finally:
            await hass.async_add_executor_job(lambda: tmp.unlink(missing_ok=True))
        return self.json({"ok": True})
