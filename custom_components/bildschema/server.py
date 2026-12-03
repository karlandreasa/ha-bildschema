"""The display's own small web server: no Home Assistant login, plain HTTP or optional HTTPS."""

from __future__ import annotations

import hmac
import secrets
import json
import logging
import ssl
from pathlib import Path
from urllib.parse import quote

from aiohttp import web

from homeassistant.core import HomeAssistant

from .const import SOUND_MIME, VERSION
from .i18n import is_swedish, tr
from .manager import BildschemaManager

_LOGGER = logging.getLogger(__name__)

DISPLAY_HTML = Path(__file__).parent / "frontend" / "display.html"


class DisplayServer:
    def __init__(self, hass: HomeAssistant, manager: BildschemaManager) -> None:
        self.hass = hass
        self.manager = manager
        self._runner: web.AppRunner | None = None
        self._config: tuple | None = None
        self._html: str | None = None
        # Changes on every start of HA/the integration; open displays reload when they see a new value.
        self.boot = secrets.token_hex(6)

    def _wanted(self) -> tuple:
        s = self.manager.settings
        return (int(s["port"]), bool(s["https"]), s["cert_file"], s["key_file"])

    async def async_apply(self) -> None:
        """Start, or restart if port/HTTPS settings changed."""
        wanted = self._wanted()
        if self._runner and wanted == self._config:
            return
        await self.async_stop()
        port, use_https, cert, key = wanted
        status = self.manager.server_status
        status.update(running=False, error=None, url=None, port=port, https=use_https)
        ssl_ctx = None
        if use_https:
            try:
                ssl_ctx = await self.hass.async_add_executor_job(_make_ssl, cert, key)
            except Exception as err:  # noqa: BLE001
                status["error"] = tr(self.hass, "Certifikatet kunde inte läsas: {err}", err=err)
                _LOGGER.error(status["error"])
                return
        app = web.Application()
        app.router.add_get("/", self._display)
        app.router.add_get("/state", self._state)
        app.router.add_get("/image/{image_id}", self._image)
        app.router.add_get("/sound/{sound_id}", self._sound)
        app.router.add_get("/still/{image_id}/{frame}", self._still)
        runner = web.AppRunner(app, access_log=None)
        await runner.setup()
        try:
            await web.TCPSite(runner, host=None, port=port, ssl_context=ssl_ctx).start()
        except OSError as err:
            await runner.cleanup()
            status["error"] = tr(self.hass, "Webbservern kunde inte starta på port {port}: {err}", port=port, err=err)
            _LOGGER.error(status["error"])
            return
        self._runner = runner
        self._config = wanted
        status["running"] = True
        _LOGGER.info("Bildschema display server listening on port %s (%s)", port, "https" if use_https else "http")

    async def async_stop(self) -> None:
        if self._runner:
            await self._runner.cleanup()
        self._runner = None
        self._config = None
        self.manager.server_status["running"] = False

    # ---------------------------------------------------------------- handlers
    def _allowed(self, request: web.Request) -> bool:
        s = self.manager.settings
        if not s.get("require_key"):
            return True
        return hmac.compare_digest(request.query.get("k", ""), s.get("key", ""))

    def _forbidden(self) -> web.Response:
        text = "Fel eller saknad nyckel i adressen." if is_swedish(self.hass) else "Wrong or missing key in the address."
        return web.Response(status=403, text=text, content_type="text/plain", charset="utf-8")

    async def _display(self, request: web.Request) -> web.Response:
        if not self._allowed(request):
            return self._forbidden()
        if self._html is None:
            self._html = await self.hass.async_add_executor_job(DISPLAY_HTML.read_text, "utf-8")
        lang = "sv" if is_swedish(self.hass) else "en"
        boot = json.dumps({"lang": lang, "key": request.query.get("k", ""), "version": VERSION, "boot": self.boot})
        html = self._html.replace("/*BOOT*/null", boot).replace('lang="sv"', f'lang="{lang}"')
        return web.Response(text=html, content_type="text/html", charset="utf-8", headers={"Cache-Control": "no-store"})

    async def _state(self, request: web.Request) -> web.Response:
        if not self._allowed(request):
            return self._forbidden()
        key = request.query.get("k", "")
        suffix = f"?k={quote(key)}" if key else ""
        state = await self.manager.async_display_state(
            lambda image_id: f"image/{image_id}{suffix}",
            lambda sound_id: f"sound/{sound_id}{suffix}",
            lambda image_id, frame: f"still/{image_id}/{frame}{suffix}",
        )
        state["version"] = VERSION
        state["boot"] = self.boot
        return web.json_response(state, headers={"Cache-Control": "no-store"})

    async def _image(self, request: web.Request) -> web.StreamResponse:
        if not self._allowed(request):
            return self._forbidden()
        path = self.manager.image_path(request.match_info["image_id"])
        if path is None or not await self.hass.async_add_executor_job(path.is_file):
            raise web.HTTPNotFound()
        # Picture ids never change content, so they can be cached for a long time.
        return web.FileResponse(path, headers={"Cache-Control": "public, max-age=604800, immutable"})

    async def _still(self, request: web.Request) -> web.StreamResponse:
        if not self._allowed(request):
            return self._forbidden()
        try:
            frame = int(request.match_info["frame"])
        except ValueError as err:
            raise web.HTTPNotFound() from err
        path = await self.manager.async_still_path(request.match_info["image_id"], frame)
        if path is None:
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "public, max-age=604800, immutable"})

    async def _sound(self, request: web.Request) -> web.StreamResponse:
        if not self._allowed(request):
            return self._forbidden()
        path = self.manager.sound_path(request.match_info["sound_id"])
        if path is None or not await self.hass.async_add_executor_job(path.is_file):
            raise web.HTTPNotFound()
        mime = SOUND_MIME.get(path.suffix.lstrip("."), "application/octet-stream")
        return web.FileResponse(path, headers={"Content-Type": mime, "Cache-Control": "public, max-age=86400"})


def _make_ssl(cert: str, key: str) -> ssl.SSLContext:
    ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    ctx.load_cert_chain(cert, key)
    return ctx
