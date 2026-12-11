"""The display's own small web server: no Home Assistant login, plain HTTP or optional HTTPS."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import timedelta, timezone
import hmac
import json
import logging
import os
import secrets
import ssl
import time
from pathlib import Path
from urllib.parse import quote

from aiohttp import web

from . import api
from .errors import BildschemaError
from .platform import Platform
from .users import SESSION_DAYS

from .const import DOMAIN, SOUND_MIME, VERSION
from .i18n import is_swedish, tr
from .manager import BildschemaManager

_LOGGER = logging.getLogger(__name__)

CERT_CHECK_SECONDS = 60
LONG_POLL_SECONDS = 20
DONE_SHOWN_MS = 60000

DISPLAY_HTML = Path(__file__).parent / "web" / "display.html"
REMOTE_HTML = Path(__file__).parent / "web" / "remote.html"
REMOTE_COOKIE = "bildschema_session"


def _remote_sign(path: str, _ttl) -> str:
    """The panel's picture addresses, as the remote control page's own (the login cookie is the permission)."""
    for api_path, own in ((api.IMAGE_API, "image"), (api.STILL_API, "still")):
        if path.startswith(api_path + "/"):
            return f"/fjarrkontroll/{own}/" + path[len(api_path) + 1:]
    return path


# What an administrator may do from the remote control web page.
REMOTE_ADMIN = {"bildschema/remote_show", "bildschema/remote_close_all", "bildschema/remote_sound", "bildschema/remote_record"}


class DisplayServer:
    """One web app, served on plain HTTP and/or HTTPS (each on its own port)."""

    # The largest request body read at once (aiohttp's default, 1 MB). The standalone version takes the panel's
    # commands here too – a picture is sent as text – so it allows more.
    CLIENT_MAX_SIZE = 1024 * 1024

    def __init__(self, platform: Platform, manager: BildschemaManager) -> None:
        self.p = platform
        self.manager = manager
        self._runner: web.AppRunner | None = None
        self._http: web.TCPSite | None = None
        self._http_cfg: tuple | None = None
        self._https: web.TCPSite | None = None
        self._https_cfg: tuple | None = None
        self._ssl: ssl.SSLContext | None = None
        self._cert_stamp: tuple | None = None
        self._unsub_watch: Callable[[], None] | None = None
        self._lock = asyncio.Lock()
        self._html: str | None = None
        # Changes on every start of HA/the integration; open displays reload when they see a new value.
        self.boot = secrets.token_hex(6)

    async def _async_runner(self) -> web.AppRunner:
        if self._runner is None:
            app = web.Application(client_max_size=self.CLIENT_MAX_SIZE)
            app.router.add_get("/", self._display)
            app.router.add_get("/state", self._state)
            app.router.add_get("/ping", self._ping)
            app.router.add_get("/image/{image_id}", self._image)
            app.router.add_get("/sound/{sound_id}", self._sound)
            app.router.add_get("/still/{image_id}/{frame}", self._still)
            app.router.add_get("/glass/{image_id}", self._glass)
            app.router.add_post("/check", self._check)
            app.router.add_post("/agenda_check", self._agenda_check)
            app.router.add_get("/aquarium.js", self._aquarium_js)
            app.router.add_get("/manifest.webmanifest", self._manifest)
            app.router.add_get("/icon-{size:(180|192|512)}.png", self._icon)
            app.router.add_get("/photo/{board_id}/{key}", self._photo)
            # The remote control page ("Fjärrkontroll"): Bildschema's own accounts.
            app.router.add_get("/fjarrkontroll", self._remote_page)
            app.router.add_get("/fjarrkontroll/", self._remote_page)
            app.router.add_get("/fjarrkontroll/bildschema-remote.js", self._remote_js)
            app.router.add_get("/fjarrkontroll/me", self._remote_me)
            app.router.add_post("/fjarrkontroll/login", self._remote_login)
            app.router.add_post("/fjarrkontroll/logout", self._remote_logout)
            app.router.add_post("/fjarrkontroll/api", self._remote_api)
            app.router.add_get("/fjarrkontroll/image/{image_id}", self._remote_image)
            app.router.add_get("/fjarrkontroll/still/{image_id}/{frame}", self._remote_still)
            self._add_routes(app)
            try:
                # Don't hold up a restart of HA waiting for displays' long polls.
                runner = web.AppRunner(app, access_log=None, shutdown_timeout=2)
            except TypeError:  # older aiohttp
                runner = web.AppRunner(app, access_log=None)
            await runner.setup()
            self._runner = runner
        return self._runner

    def _add_routes(self, app: web.Application) -> None:
        """More addresses on the same server (the standalone program adds its panel and login here)."""

    async def async_apply(self) -> None:
        """Start, or restart whichever part (HTTP/HTTPS) whose settings changed."""
        async with self._lock:
            s = self.manager.settings
            status = self.manager.server_status
            http_cfg = (int(s["port"]),) if s.get("http", True) else None
            https_cfg = (int(s["https_port"]), s["cert_file"], s["key_file"]) if s.get("https") else None
            if http_cfg and https_cfg and http_cfg[0] == https_cfg[0]:
                http_cfg = None  # same port for both: HTTPS wins (that is how versions before 0.0.29 worked)
            runner = await self._async_runner()

            if http_cfg != self._http_cfg or (http_cfg and not self._http):
                if self._http:
                    await self._http.stop()
                    self._http = None
                self._http_cfg = http_cfg
                status.update(running=False, error=None, port=http_cfg[0] if http_cfg else None, http=bool(http_cfg))
                if http_cfg:
                    site = web.TCPSite(runner, host=None, port=http_cfg[0])
                    try:
                        await site.start()
                        self._http = site
                        status["running"] = True
                        _LOGGER.info("Bildschema display server listening on port %s (http)", http_cfg[0])
                    except OSError as err:
                        status["error"] = tr(self.p.language, "Webbservern kunde inte starta på port {port}: {err}", port=http_cfg[0], err=err)
                        _LOGGER.error(status["error"])

            if https_cfg != self._https_cfg or (https_cfg and not self._https):
                await self._async_start_https(https_cfg)

            if s.get("https") and not self._unsub_watch:
                # Certificates are renewed by e.g. the DuckDNS app: pick up new files without a restart,
                # and start HTTPS as soon as the files show up.
                self._unsub_watch = self.p.every(timedelta(seconds=CERT_CHECK_SECONDS), self._async_watch)
            elif not s.get("https") and self._unsub_watch:
                self._unsub_watch()
                self._unsub_watch = None

    async def _async_start_https(self, cfg: tuple | None) -> None:
        tls = self.manager.server_status.setdefault("https", {})
        if self._https:
            await self._https.stop()
            self._https = None
        self._https_cfg = cfg
        self._ssl = None
        self._cert_stamp = None
        tls.clear()
        tls.update(running=False, error=None, port=cfg[0] if cfg else None)
        if not cfg:
            return
        port, cert, key = cfg
        try:
            self._ssl, info, self._cert_stamp = await self.p.run(_make_ssl, cert, key)
        except FileNotFoundError:
            tls["error"] = tr(self.p.language, "Certifikatet finns inte ännu ({file}).", file=cert)
            tls["waiting"] = True
            return
        except Exception as err:  # noqa: BLE001
            tls["error"] = tr(self.p.language, "Certifikatet kunde inte läsas: {err}", err=err)
            _LOGGER.error(tls["error"])
            return
        tls.update(info)
        site = web.TCPSite(await self._async_runner(), host=None, port=port, ssl_context=self._ssl)
        try:
            await site.start()
        except OSError as err:
            tls["error"] = tr(self.p.language, "Webbservern kunde inte starta på port {port}: {err}", port=port, err=err)
            _LOGGER.error(tls["error"])
            return
        self._https = site
        tls["running"] = True
        _LOGGER.info("Bildschema display server listening on port %s (https)", port)

    async def _async_watch(self, _now=None) -> None:
        cfg = self._https_cfg
        if not cfg:
            return
        if not self._https:
            async with self._lock:
                if self._https_cfg == cfg and not self._https:
                    await self._async_start_https(cfg)
            return
        stamp = await self.p.run(_stamp, cfg[1], cfg[2])
        if stamp and stamp != self._cert_stamp and self._ssl:
            try:
                # Loading into the running context: new connections get the new certificate.
                info = await self.p.run(_reload_ssl, self._ssl, cfg[1], cfg[2])
            except Exception as err:  # noqa: BLE001 - keep serving the old certificate
                _LOGGER.warning("Bildschema: new certificate could not be loaded: %s", err)
                return
            self._cert_stamp = stamp
            self.manager.server_status.setdefault("https", {}).update(info, error=None)
            _LOGGER.info("Bildschema: loaded renewed certificate (valid until %s)", info.get("not_after"))

    async def async_stop(self) -> None:
        if self._unsub_watch:
            self._unsub_watch()
            self._unsub_watch = None
        if self._runner:
            await self._runner.cleanup()
        self._runner = self._http = self._https = None
        self._http_cfg = self._https_cfg = None
        self.manager.server_status["running"] = False
        self.manager.server_status.setdefault("https", {})["running"] = False

    # ---------------------------------------------------------------- handlers
    def _allowed(self, request: web.Request) -> bool:
        s = self.manager.settings
        if not s.get("require_key"):
            return True
        return hmac.compare_digest(request.query.get("k", ""), s.get("key", ""))

    def _forbidden(self) -> web.Response:
        text = "Fel eller saknad nyckel i adressen." if is_swedish(self.p.language) else "Wrong or missing key in the address."
        return web.Response(status=403, text=text, content_type="text/plain", charset="utf-8")

    async def _display(self, request: web.Request) -> web.Response:
        if not self._allowed(request):
            return self._forbidden()
        if self._html is None:
            self._html = await self.p.run(DISPLAY_HTML.read_text, "utf-8")
        lang = "sv" if is_swedish(self.p.language) else "en"
        boot = json.dumps({"lang": lang, "key": request.query.get("k", ""), "version": VERSION, "boot": self.boot})
        html = self._html.replace("/*BOOT*/null", boot).replace('lang="sv"', f'lang="{lang}"')
        # "Add to home screen" opens the same address (key, part of the page, background).
        keep = "&".join(f"{quote(k)}={quote(v)}" for k, v in request.query.items() if k in ("k", "view", "bg", "screen"))
        if keep:
            html = html.replace('href="manifest.webmanifest"', f'href="manifest.webmanifest?{keep}"')
        return web.Response(text=html, content_type="text/html", charset="utf-8", headers={"Cache-Control": "no-store"})

    # ---------------------------------------------------------------- remote control page
    def _remote_user(self, request: web.Request) -> dict | None:
        users = self.p.objects.get("users")
        return users.session(request.cookies.get(REMOTE_COOKIE)) if users else None

    async def _remote_page(self, request: web.Request) -> web.Response:
        html = await self.p.run(REMOTE_HTML.read_text, "utf-8")
        lang = "sv" if is_swedish(self.p.language) else "en"
        html = html.replace("/*BOOT*/null", json.dumps({"lang": lang, "version": VERSION})).replace('lang="sv"', f'lang="{lang}"')
        return web.Response(text=html, content_type="text/html", charset="utf-8", headers={"Cache-Control": "no-store"})

    async def _aquarium_js(self, request: web.Request) -> web.StreamResponse:
        """The aquarium board's drawing (loaded by the display page the first time one is shown)."""
        return web.FileResponse(DISPLAY_HTML.parent / "aquarium.js", headers={"Cache-Control": "no-cache", "Content-Type": "text/javascript"})

    async def _remote_js(self, request: web.Request) -> web.StreamResponse:
        return web.FileResponse(REMOTE_HTML.parent / "bildschema-remote.js", headers={"Cache-Control": "no-cache", "Content-Type": "text/javascript"})

    def _me(self, user: dict) -> dict:
        return {"name": user.get("name") or user.get("username"), "role": user.get("role"), "admin_url": self.p.admin_url() if user.get("role") == "admin" else None}

    async def _remote_me(self, request: web.Request) -> web.Response:
        user = self._remote_user(request)
        return web.json_response({"user": self._me(user) if user else None}, headers={"Cache-Control": "no-store"})

    async def _remote_login(self, request: web.Request) -> web.Response:
        users = self.p.objects.get("users")
        try:
            data = await request.json()
            token, user = await users.async_login(str(data.get("username", "")), str(data.get("password", "")), request.remote or "?")
        except BildschemaError as err:
            return web.json_response({"error": str(err)}, status=401)
        except Exception:  # noqa: BLE001 – bad request
            return web.json_response({"error": "bad request"}, status=400)
        resp = web.json_response({"user": self._me(user)})
        resp.set_cookie(REMOTE_COOKIE, token, max_age=SESSION_DAYS * 86400, path="/fjarrkontroll", httponly=True,
                        samesite="Strict", secure=request.secure)
        return resp

    async def _remote_logout(self, request: web.Request) -> web.Response:
        users = self.p.objects.get("users")
        if users:
            users.logout(request.cookies.get(REMOTE_COOKIE))
        resp = web.json_response({"ok": True})
        resp.del_cookie(REMOTE_COOKIE, path="/fjarrkontroll")
        return resp

    async def _remote_api(self, request: web.Request) -> web.Response:
        """The panel's commands that every user may use (in this step: the remote control's)."""
        user = self._remote_user(request)
        if user is None:
            return web.json_response({"error": "login"}, status=401)
        try:
            msg = await request.json()
            cmd = api.COMMANDS.get(str(msg.get("type")))
            # Administrator accounts (the standalone version has them) also get the remote control's admin commands.
            admin = user.get("role") == "admin"
            if cmd is None or (cmd.admin and not (admin and cmd.type in REMOTE_ADMIN)):
                return web.json_response({"error": "not allowed"}, status=403)
            msg = api.validate(msg)
        except Exception:  # noqa: BLE001
            return web.json_response({"error": "bad request"}, status=400)
        caller = api.Caller(admin=admin, token=request.cookies.get(REMOTE_COOKIE), sign=_remote_sign, user=user.get("id"))
        try:
            result = await api.run(self.p, caller, msg)
        except BildschemaError as err:
            return web.json_response({"error": str(err)}, status=400)
        return web.json_response(result, headers={"Cache-Control": "no-store"})

    async def _remote_image(self, request: web.Request) -> web.StreamResponse:
        if self._remote_user(request) is None:
            raise web.HTTPUnauthorized()
        path = self.manager.image_path(request.match_info["image_id"])
        if path is None or not await self.p.run(path.is_file):
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})

    async def _remote_still(self, request: web.Request) -> web.StreamResponse:
        if self._remote_user(request) is None:
            raise web.HTTPUnauthorized()
        try:
            path = await self.manager.async_still_path(request.match_info["image_id"], int(request.match_info["frame"]))
        except ValueError:
            path = None
        if path is None:
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})

    async def _manifest(self, request: web.Request) -> web.Response:
        """Lets phones add the page to the home screen; it then opens without the browser's bars."""
        keep = "&".join(f"{quote(k)}={quote(v)}" for k, v in request.query.items() if k in ("k", "view", "bg", "screen"))
        data = {
            "name": "Bildschema",
            "short_name": "Bildschema",
            "start_url": f"./?{keep}" if keep else "./",
            "scope": "./",
            "display": "fullscreen",
            "background_color": "#101418",
            "theme_color": "#101418",
            "icons": [{"src": f"icon-{n}.png", "sizes": f"{n}x{n}", "type": "image/png"} for n in (192, 512)],
        }
        return web.json_response(data, content_type="application/manifest+json", headers={"Cache-Control": "no-store"})

    async def _icon(self, request: web.Request) -> web.StreamResponse:
        return web.FileResponse(DISPLAY_HTML.parent / f"icon-{request.match_info['size']}.png", headers={"Cache-Control": "public, max-age=604800"})

    async def _ping(self, _request: web.Request) -> web.Response:
        # Lets the settings page check that a browser at home reaches the HTTPS address (reveals nothing).
        return web.json_response({"ok": True}, headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"})

    async def _state(self, request: web.Request) -> web.Response:
        if not self._allowed(request):
            return self._forbidden()
        key = request.query.get("k", "")
        suffix = f"?k={quote(key)}" if key else ""
        boards = self.p.objects.get("boards")
        # Long polling: a display that already has revision "wait" gets an answer when something
        # changes (a tick, a new score, a change in the panel) – or after a while anyway.
        if boards and (wait := request.query.get("wait")) and wait == str(boards.rev):
            await boards.async_wait(boards.rev, LONG_POLL_SECONDS)
        state = await self.manager.async_display_state(
            lambda image_id: f"image/{image_id}{suffix}",
            lambda sound_id: f"sound/{sound_id}{suffix}",
            lambda image_id, frame: f"still/{image_id}/{frame}{suffix}",
            screen_id=request.query.get("screen") or None,
            # One half of a split screen: only that routine, or none (a board is shown there).
            routine_only=(part[2:] if part.startswith("r:") else "") if (part := request.query.get("part") or "") else None,
        )
        state["version"] = VERSION
        state["boot"] = self.boot
        if (screen_id := request.query.get("screen")) and (d := request.query.get("d")):
            # What the page on one of Bildschema's screens reports about itself (shown in the panel).
            parts = (d.split("|") + [""] * 8)[:8]
            screens = self.p.objects.get("screens")
            if screens is not None:
                screens.seen[screen_id[:40]] = {
                    "at": time.time(), "window": parts[0][:20], "screen": parts[1][:20], "fullscreen": parts[2] == "1",
                    "sound": parts[3] == "1", "sound_blocked": parts[4] == "1", "fs_tried": parts[5][:2], "key": parts[6][:8],
                    "error": parts[7][:200],
                    "agent": (request.headers.get("User-Agent") or "")[:200],
                }
                screens.page_report(screen_id[:40])
        if boards:
            scheme = "https" if request.secure else "http"
            key = boards.place_key(scheme, request.query.get("view") or "full", request.query.get("screen"))
            await boards.async_apply(state, key, lambda image_id: f"image/{image_id}{suffix}", lambda board_id, k: f"photo/{board_id}/{k}{suffix}",
                                     part=part or None, screen_id=request.query.get("screen") or None)
        # Sounds for events (an untimed routine or a board shown here: started, all ticked off …).
        sounds = self.p.objects.get("sounds")
        if sounds:
            refs = {f"r:{state['routine']['id']}"} if state.get("routine") and state["routine"].get("agenda") else set()
            refs |= {f"b:{b['id']}" for b in ((state.get("board") or {}).get("list") or [])}
            if not part:
                refs.add("*")  # a sound from the remote control: the whole page plays it (not each half again)
            if state.get("split"):
                refs = {"*"}
            sid = request.query.get("screen")
            tv = next((sc.get("entity") for sc in self.manager.settings.get("screens") or [] if sid and sc.get("id") == sid), None)
            state["live_cues"] = sounds.live_cues(refs, tv, lambda sound_id: f"sound/{sound_id}{suffix}") if refs else []
        return web.json_response(state, headers={"Cache-Control": "no-store"})

    async def _check(self, request: web.Request) -> web.Response:
        """A tap on a checklist item on the display."""
        if not self._allowed(request):
            return self._forbidden()
        boards = self.p.objects.get("boards")
        try:
            data = await request.json()
            if boards.board(str(data["board"])).get("touch", True) is False or self.manager.is_tv_screen(request.query.get("screen")):
                raise ValueError("touch is off")
            await boards.async_check(str(data["board"]), str(data["item"]), data.get("done"))
        except Exception as err:  # noqa: BLE001
            return web.json_response({"ok": False, "error": str(err)}, status=400)
        return web.json_response({"ok": True, "rev": boards.rev}, headers={"Cache-Control": "no-store"})

    async def _agenda_check(self, request: web.Request) -> web.Response:
        """A tap on a step of an agenda on the display (if the agenda allows ticking off by touch)."""
        if not self._allowed(request):
            return self._forbidden()
        try:
            data = await request.json()
            key, step = str(data["key"]), str(data["step"])
            inst = next((i for i in await self.manager.async_agendas_now() if i["key"] == key), None)
            if inst is None or not inst["routine"].get("touch") or self.manager.is_tv_screen(request.query.get("screen")):
                raise ValueError("not allowed")
            await self.manager.async_agenda_check(key, step, bool(data.get("done", True)))
        except Exception as err:  # noqa: BLE001
            return web.json_response({"ok": False, "error": str(err)}, status=400)
        return web.json_response({"ok": True}, headers={"Cache-Control": "no-store"})

    async def _photo(self, request: web.Request) -> web.StreamResponse:
        if not self._allowed(request):
            return self._forbidden()
        boards = self.p.objects.get("boards")
        path = await boards.async_photo(request.match_info["board_id"], request.match_info["key"]) if boards else None
        if path is None:
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "public, max-age=86400"})

    async def _image(self, request: web.Request) -> web.StreamResponse:
        if not self._allowed(request):
            return self._forbidden()
        path = self.manager.image_path(request.match_info["image_id"])
        if path is None or not await self.p.run(path.is_file):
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

    async def _glass(self, request: web.Request) -> web.Response:
        """The blurred "glass" behind a picture, made here (see manager._make_glass)."""
        if not self._allowed(request):
            return self._forbidden()
        q = request.query
        try:
            frame = max(0, int(q.get("f", "0")))
            params = {
                "ar": min(4.0, max(0.25, float(q["ar"]))), "ex": float(q["ex"]), "ey": float(q["ey"]), "ew": float(q["ew"]),
                "eh": float(q["eh"]), "x": float(q.get("x", 50)), "y": float(q.get("y", 50)), "z": min(4.0, max(0.5, float(q.get("z", 1)))),
                "b": min(0.5, max(0.0, float(q.get("b", 0.03)))), "w": min(240, max(16, int(q.get("w", 96)))),
            }
            if not all(0 <= params[k] <= 1.5 for k in ("ex", "ey", "ew", "eh")) or params["ew"] <= 0 or params["eh"] <= 0:
                raise ValueError
        except (KeyError, ValueError) as err:
            raise web.HTTPBadRequest() from err
        data = await self.manager.async_glass(request.match_info["image_id"], frame, params)
        if data is None:
            raise web.HTTPNotFound()
        return web.Response(body=data, content_type="image/png", headers={"Cache-Control": "public, max-age=604800, immutable"})

    async def _sound(self, request: web.Request) -> web.StreamResponse:
        if not self._allowed(request):
            return self._forbidden()
        path = self.manager.sound_path(request.match_info["sound_id"])
        if path is None or not await self.p.run(path.is_file):
            raise web.HTTPNotFound()
        mime = SOUND_MIME.get(path.suffix.lstrip("."), "application/octet-stream")
        return web.FileResponse(path, headers={"Content-Type": mime, "Cache-Control": "public, max-age=86400"})


def _stamp(cert: str, key: str) -> tuple | None:
    try:
        a, b = os.stat(cert), os.stat(key)
    except OSError:
        return None
    return (a.st_mtime_ns, a.st_size, b.st_mtime_ns, b.st_size)


def _make_ssl(cert: str, key: str) -> tuple[ssl.SSLContext, dict, tuple | None]:
    ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    info = _reload_ssl(ctx, cert, key)
    return ctx, info, _stamp(cert, key)


def _reload_ssl(ctx: ssl.SSLContext, cert: str, key: str) -> dict:
    stamp = _stamp(cert, key)
    if stamp is None:
        raise FileNotFoundError(cert)
    ctx.load_cert_chain(cert, key)
    return cert_info(cert)


def cert_info(cert: str) -> dict:
    """Names, issuer and expiry of a PEM certificate (the first one in the file)."""
    from cryptography import x509  # noqa: PLC0415 - ships with Home Assistant

    with open(cert, "rb") as fh:
        crt = x509.load_pem_x509_certificate(fh.read())
    try:
        names = crt.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
    except x509.ExtensionNotFound:
        names = [a.value for a in crt.subject.get_attributes_for_oid(x509.NameOID.COMMON_NAME)]
    issuer = crt.issuer.get_attributes_for_oid(x509.NameOID.ORGANIZATION_NAME) or crt.issuer.get_attributes_for_oid(x509.NameOID.COMMON_NAME)
    not_after = getattr(crt, "not_valid_after_utc", None) or crt.not_valid_after.replace(tzinfo=timezone.utc)
    return {"names": list(names), "issuer": issuer[0].value if issuer else "", "not_after": not_after.isoformat()}
