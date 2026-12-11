"""The standalone program: the core's parts with their own platform, and one web server (port 8124 as default)
with the panel and login on "/", the display page ("/?k=…") and the remote control ("/fjarrkontroll")."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import shutil
import socket
import tempfile
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from aiohttp import web

from bildschema_core import api
from bildschema_core.backup import MAX_RESTORE_BYTES, async_make_zip, async_restore, password_header
from bildschema_core.boards import BoardManager
from bildschema_core.const import SOUND_MIME, VERSION
from bildschema_core.errors import BildschemaError, error
from bildschema_core.i18n import tr
from bildschema_core.manager import BildschemaManager
from bildschema_core.server import DisplayServer
from bildschema_core.users import SESSION_DAYS, Users

from . import kiosk, remote_access, system  # noqa: F401 – their panel commands
from .calendars import Calendars
from .control import Screens, Sounds
from .devices import Devices
from .platform import StandalonePlatform
from .rescue import Rescue
from .store import async_flush_all

_LOGGER = logging.getLogger("bildschema")

CORE_WEB = Path(api.__file__).parent / "web"
OWN_WEB = Path(__file__).parent / "web"
COOKIE = "bildschema_session"
MAX_UPLOAD = 50 * 1024 * 1024
MAX_IMAGE_UPLOAD = 30 * 1024 * 1024
STATIC_NAME = re.compile(r"^[\w.-]+\.(js|png|svg|css|json)$")


class Server(DisplayServer):
    """The core's display server, plus the panel, its login and the panel's files."""

    def _add_routes(self, app: web.Application) -> None:
        r = app.router
        r.add_get("/bildschema_static/{name}", self._static)
        r.add_get("/api/bildschema/me", self._me_view)
        r.add_post("/api/bildschema/login", self._login)
        r.add_post("/api/bildschema/logout", self._logout)
        r.add_post("/api/bildschema/setup", self._setup)
        r.add_post("/api/bildschema/ws", self._command)
        r.add_get(api.IMAGE_API + "/{image_id}", self._api_image)
        r.add_get(api.STILL_API + "/{image_id}/{frame}", self._api_still)
        r.add_get(api.PHOTO_API + "/{board_id}/{key}", self._api_photo)
        r.add_get(api.SOUND_API + "/{sound_id}", self._api_sound)
        r.add_post("/api/bildschema/upload_image", self._upload_image)
        r.add_post("/api/bildschema/upload_sound", self._upload_sound)
        r.add_get("/api/bildschema/backup", self._backup)
        r.add_post("/api/bildschema/backup", self._backup)
        r.add_post("/api/bildschema/restore", self._restore)
        r.add_get("/api/bildschema/qr.svg", self._qr)
        r.add_get("/kiosk", self._kiosk)
        r.add_get("/api/bildschema/login_url", self._login_url)

    async def async_apply(self) -> None:
        # The panel lives on this server: plain HTTP can't be turned off unless HTTPS is on.
        if not self.manager.settings.get("https"):
            self.manager.settings["http"] = True
        await super().async_apply()
        if port := self.manager.server_status.get("port"):
            kiosk.write_port(port)  # the computer's own screen opens the page on this port
        await self._extra_port()

    CLIENT_MAX_SIZE = 24 * 1024 * 1024  # panel commands with a picture in them (up to 12 MB, about 16 MB as text)

    async def _extra_port(self) -> None:
        """Bildschema OS: also on port 80 (http://bildschema.local). The service has only the right to that port."""
        extra = int(os.environ.get("BILDSCHEMA_EXTRA_PORT") or 0)
        if not extra or getattr(self, "_extra_site", None) or extra == self.manager.server_status.get("port"):
            return
        site = web.TCPSite(await self._async_runner(), host=None, port=extra)
        try:
            await site.start()
            self._extra_site = site
        except OSError as err:
            _LOGGER.warning("Bildschema: port %s: %s", extra, err)

    async def async_stop(self) -> None:
        self._extra_site = None
        await super().async_stop()

    # ------------------------------------------------------------ who is logged in
    def _user(self, request: web.Request) -> dict | None:
        users = self.p.objects.get("users")
        token = request.cookies.get(COOKIE)
        user = users.session(token) if users else None
        if user is None and (rescue := self.p.objects.get("rescue")):
            user = rescue.session(token)  # the reserve login in code.txt (Bildschema OS)
        return user

    def _admin(self, request: web.Request) -> bool:
        user = self._user(request)
        return bool(user and user.get("role") == "admin")

    def _who(self, user: dict) -> dict:
        return {"name": user.get("name") or user.get("username"), "username": user.get("username"), "role": user.get("role"),
                "is_admin": user.get("role") == "admin", "temporary": bool(user.get("temporary"))}

    # ------------------------------------------------------------ pages
    async def _display(self, request: web.Request) -> web.Response:
        if "k" in request.query:
            return await super()._display(request)
        html = await self.p.run((OWN_WEB / "index.html").read_text, "utf-8")
        boot = json.dumps({"version": VERSION, "lang": self.p.language})
        return web.Response(text=html.replace("/*BOOT*/null", boot), content_type="text/html", charset="utf-8",
                            headers={"Cache-Control": "no-store"})

    async def _static(self, request: web.Request) -> web.StreamResponse:
        name = request.match_info["name"]
        if not STATIC_NAME.match(name):
            raise web.HTTPNotFound()
        path = CORE_WEB / name
        if not await self.p.run(path.is_file):
            raise web.HTTPNotFound()
        ctype = "text/javascript" if name.endswith(".js") else None
        return web.FileResponse(path, headers={"Cache-Control": "no-cache", **({"Content-Type": ctype} if ctype else {})})

    async def _me_view(self, request: web.Request) -> web.Response:
        user = self._user(request)
        rescue = self.p.objects.get("rescue")
        return web.json_response({"user": self._who(user) if user else None, "language": self.p.language,
                                  **(rescue.info() if rescue and rescue.enabled else {})},
                                 headers={"Cache-Control": "no-store"})

    async def _login(self, request: web.Request) -> web.Response:
        users = self.p.objects["users"]
        try:
            data = await request.json()
            username, password = str(data.get("username", "")), str(data.get("password", ""))
            rescue = self.p.objects.get("rescue")
            fail = users._fails.get(request.remote or "?")  # noqa: SLF001 – the same pause after failed tries
            if rescue and not (fail and fail[1] > time.time()) and rescue.check(username, password):
                token, user = rescue.new_session()
            else:
                token, user = await users.async_login(username, password, request.remote or "?")
                if user.get("role") == "admin" and rescue:
                    await rescue.async_admin_logged_in()  # an ordinary administrator: code.txt is emptied
        except BildschemaError as err:
            return web.json_response({"error": str(err)}, status=401)
        except (ValueError, AttributeError):
            return web.json_response({"error": "bad request"}, status=400)
        resp = web.json_response({"user": self._who(self._session_user(token) or user)})
        resp.set_cookie(COOKIE, token, max_age=SESSION_DAYS * 86400, path="/", httponly=True, samesite="Strict", secure=request.secure)
        return resp

    def _session_user(self, token: str) -> dict | None:
        users, rescue = self.p.objects["users"], self.p.objects.get("rescue")
        return users.session(token) or (rescue.session(token) if rescue else None)

    async def _setup(self, request: web.Request) -> web.Response:
        """Bildschema OS: the form where the administrator is made (only while it is open), then logged in."""
        users, rescue = self.p.objects["users"], self.p.objects.get("rescue")
        if not rescue or not rescue.form_open():
            return web.json_response({"error": tr(self.p.language, "Administratören finns redan – logga in")}, status=403)
        try:
            data = await request.json()
            username, password = str(data.get("username", "")).strip(), str(data.get("password", ""))
            await rescue.async_setup(username, password)
            token, user = await users.async_login(username, password, request.remote or "?")
        except BildschemaError as err:
            return web.json_response({"error": str(err)}, status=400)
        except (ValueError, AttributeError):
            return web.json_response({"error": "bad request"}, status=400)
        resp = web.json_response({"user": self._who(user)})
        resp.set_cookie(COOKIE, token, max_age=SESSION_DAYS * 86400, path="/", httponly=True, samesite="Strict", secure=request.secure)
        return resp

    async def _logout(self, request: web.Request) -> web.Response:
        users = self.p.objects.get("users")
        if users:
            users.logout(request.cookies.get(COOKIE))
        if rescue := self.p.objects.get("rescue"):
            rescue.logout(request.cookies.get(COOKIE))
        resp = web.json_response({"ok": True})
        resp.del_cookie(COOKIE, path="/")
        return resp

    # ------------------------------------------------------------ the panel's commands
    async def _command(self, request: web.Request) -> web.Response:
        user = self._user(request)
        if not user:
            return web.json_response({"error": "login"}, status=401)
        try:
            msg = await request.json()
            if msg.get("type") not in api.COMMANDS:
                return web.json_response({"error": "unknown command"}, status=400)
            cmd = api.COMMANDS[msg["type"]]
            admin = user.get("role") == "admin"
            if cmd.admin and not admin:
                return web.json_response({"error": "Admin only"}, status=403)
            msg = api.validate(msg)
        except Exception as err:  # noqa: BLE001 – bad JSON or fields that don't fit the schema
            return web.json_response({"error": str(err) or "bad request"}, status=400)
        caller = api.Caller(admin=admin, token=request.cookies.get(COOKIE), sign=lambda path, _ttl: path, user=user.get("id"))
        try:
            result = await api.run(self.p, caller, msg)
        except BildschemaError as err:
            return web.json_response({"error": str(err)}, status=400)
        return web.json_response(result, headers={"Cache-Control": "no-store"}, dumps=lambda d: json.dumps(d, default=str))

    # ------------------------------------------------------------ the panel's pictures and sounds
    async def _api_image(self, request: web.Request) -> web.StreamResponse:
        if not self._user(request):
            raise web.HTTPUnauthorized()
        path = self.manager.image_path(request.match_info["image_id"])
        if path is None or not await self.p.run(path.is_file):
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})

    async def _api_still(self, request: web.Request) -> web.StreamResponse:
        if not self._user(request):
            raise web.HTTPUnauthorized()
        try:
            path = await self.manager.async_still_path(request.match_info["image_id"], int(request.match_info["frame"]))
        except ValueError:
            path = None
        if path is None:
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})

    async def _api_photo(self, request: web.Request) -> web.StreamResponse:
        if not self._user(request):
            raise web.HTTPUnauthorized()
        boards = self.p.objects.get("boards")
        path = await boards.async_photo(request.match_info["board_id"], request.match_info["key"]) if boards else None
        if path is None:
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})

    async def _api_sound(self, request: web.Request) -> web.StreamResponse:
        # No login, as in Home Assistant: speakers can't log in, and the files are not private.
        path = self.manager.sound_path(request.match_info["sound_id"])
        if path is None or not await self.p.run(path.is_file):
            raise web.HTTPNotFound()
        mime = SOUND_MIME.get(path.suffix.lstrip("."), "application/octet-stream")
        return web.FileResponse(path, headers={"Content-Type": mime, "Cache-Control": "public, max-age=86400"})

    async def _file_field(self, request: web.Request):
        reader = await request.multipart()
        field = await reader.next()
        while field is not None and field.name != "file":
            field = await reader.next()
        return field

    async def _upload_image(self, request: web.Request) -> web.Response:
        if not self._admin(request):
            return web.json_response({"message": "Admin only"}, status=403)
        field = await self._file_field(request)
        if field is None:
            return web.json_response({"message": "No file"}, status=400)
        chunks, size = [], 0
        while chunk := await field.read_chunk(256 * 1024):
            size += len(chunk)
            if size > MAX_IMAGE_UPLOAD:
                return web.json_response({"message": tr(self.p.language, "Filen är för stor (max {mb} MB)", mb=MAX_IMAGE_UPLOAD // 1048576)}, status=413)
            chunks.append(chunk)
        try:
            image = await self.manager.async_add_image_bytes(b"".join(chunks), Path(field.filename or "").stem, photo=request.query.get("photo") == "1")
        except BildschemaError as err:
            return web.json_response({"message": str(err)}, status=400)
        return web.json_response({"image": image})

    async def _upload_sound(self, request: web.Request) -> web.Response:
        if not self._admin(request):
            return web.json_response({"message": "Admin only"}, status=403)
        field = await self._file_field(request)
        if field is None:
            return web.json_response({"message": "No file"}, status=400)
        mgr = self.manager
        await self.p.run(lambda: mgr.sound_dir.mkdir(parents=True, exist_ok=True))
        suffix = Path(field.filename or "").suffix.lower()[:8]
        tmp = Path(await self.p.run(lambda: tempfile.mkstemp(suffix=suffix, dir=mgr.sound_dir)[1]))
        size = 0
        try:
            with tmp.open("wb") as out:  # noqa: ASYNC230 – small writes
                while chunk := await field.read_chunk(256 * 1024):
                    size += len(chunk)
                    if size > MAX_UPLOAD:
                        return web.json_response({"message": tr(self.p.language, "Filen är för stor (max {mb} MB)", mb=MAX_UPLOAD // 1048576)}, status=413)
                    out.write(chunk)
            try:
                sound = await mgr.async_import_sound(tmp, Path(field.filename or "clip").stem)
            except BildschemaError as err:
                return web.json_response({"message": str(err)}, status=400)
        finally:
            await self.p.run(lambda: tmp.unlink(missing_ok=True))
        return web.json_response({"sound": sound})

    async def _qr(self, request: web.Request) -> web.Response:
        """A QR code (SVG) of ?d=… – for the Tailscale login link and the address on the local screen."""
        if not self._user(request) and not self._local(request):
            raise web.HTTPUnauthorized()
        text = request.query.get("d", "")[:1000]
        exe = shutil.which("qrencode")
        if not text or not exe:
            raise web.HTTPNotFound()
        proc = await asyncio.create_subprocess_exec(exe, "-t", "SVG", "-m", "1", "-o", "-", text, stdout=asyncio.subprocess.PIPE,
                                                    stderr=asyncio.subprocess.DEVNULL)
        out, _ = await proc.communicate()
        return web.Response(body=out, headers={"Content-Type": "image/svg+xml", "Cache-Control": "no-store"})

    async def _kiosk(self, request: web.Request) -> web.Response:
        """The computer's own screen starts here: on to its display page (on this computer, with the login QR code
        for a while). Only from this computer."""
        if not self._local(request):
            raise web.HTTPForbidden()
        screens = self.p.objects["screens"]
        local = next((s for s in self.manager.settings.get("screens") or [] if s.get("type") == "local"), None)
        parts = urlsplit(screens.display_url(local["id"] if local else None))
        query = "&".join(x for x in (parts.query, "kiosk=1", f"qr={int((time.time() + kiosk.QR_SECONDS) * 1000)}") if x)
        url = urlunsplit(("http", f"127.0.0.1:{parts.port or self.manager.settings.get('port') or 8124}", parts.path or "/", query, ""))
        screens.kiosk_started()
        raise web.HTTPFound(url)

    async def _login_url(self, request: web.Request) -> web.Response:
        """The address of the login page in the home network (for the QR code on the computer's own screen)."""
        if not self._local(request):
            raise web.HTTPForbidden()
        port = self.manager.settings.get("port") or 8124
        try:
            host = self.p.local_host()
        except BildschemaError:
            host = f"{socket.gethostname()}.local"
        return web.Response(text=f"http://{host}:{port}/", headers={"Cache-Control": "no-store"})

    @staticmethod
    def _local(request: web.Request) -> bool:
        return (request.remote or "") in ("127.0.0.1", "::1")

    async def _backup(self, request: web.Request) -> web.StreamResponse:
        if not self._admin(request):
            return web.json_response({"message": "Admin only"}, status=403)
        password = None
        if request.method == "POST":
            try:
                password = str((await request.json()).get("password") or "") or None
            except ValueError:
                password = None
        tmp = Path(tempfile.mkstemp(suffix=".zip")[1])
        try:
            await async_make_zip(self.p, tmp, password=password)
            name = f"bildschema-{time.strftime('%Y-%m-%d-%H%M')}{'-skyddad' if password else ''}.zip"
            data = await self.p.run(tmp.read_bytes)
        finally:
            await self.p.run(lambda: tmp.unlink(missing_ok=True))
        return web.Response(body=data, headers={"Content-Type": "application/zip", "Content-Disposition": f'attachment; filename="{name}"'})

    async def _restore(self, request: web.Request) -> web.Response:
        if not self._admin(request):
            return web.json_response({"message": "Admin only"}, status=403)
        tmp = Path(tempfile.mkstemp(suffix=".zip")[1])
        try:
            size = 0
            with tmp.open("wb") as fh:  # noqa: ASYNC230
                while chunk := await request.content.read(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_RESTORE_BYTES:
                        return web.json_response({"message": tr(self.p.language, "Filen är för stor.")}, status=413)
                    fh.write(chunk)
            await async_restore(self.p, tmp, password=password_header(request.headers.get("X-Bildschema-Password")))
        except BildschemaError as err:
            return web.json_response({"message": str(err)}, status=400)
        finally:
            await self.p.run(lambda: tmp.unlink(missing_ok=True))
        return web.json_response({"ok": True})


class App:
    """All the running parts. A restore starts them again (in the same process)."""

    def __init__(self, data: Path) -> None:
        self.data = Path(data)
        self.p = StandalonePlatform(self.data)
        self.p.on_reload = self.async_restart

    async def async_start(self) -> None:
        p = self.p
        await system.async_load(p)
        manager = BildschemaManager(p)
        await manager.async_load()
        server = Server(p, manager)
        sounds = Sounds(p, manager)
        screens = Screens(p, manager)
        await screens.async_load()
        boards = BoardManager(p, manager)
        await boards.async_load()
        users = Users(p)
        await users.async_load()
        rescue = Rescue(p, users)
        await rescue.async_load()
        calendars = Calendars(p)
        await calendars.async_load()
        devices = Devices(p)
        await devices.async_load()
        p.objects.clear()
        p.objects.update(manager=manager, server=server, sounds=sounds, screens=screens, boards=boards, users=users, rescue=rescue, calendars=calendars,
                         devices=devices)
        await server.async_apply()
        sounds.start()
        boards.start()
        screens.start()
        status = manager.server_status
        await kiosk.async_ensure_screen(p, manager, tr(p.language, "HDMI ut"))
        if await kiosk.running():
            screens.kiosk_started()  # (after an update: off again if nothing is to be shown)
        if status.get("running"):
            _LOGGER.info("Bildschema %s: http://%s:%s/", VERSION, _host(p), status.get("port"))
        else:
            _LOGGER.error("Bildschema %s: %s", VERSION, status.get("error"))

    async def async_stop(self) -> None:
        d = self.p.objects
        for name in ("sounds", "boards", "screens"):
            if d.get(name):
                d[name].stop()
        if d.get("server"):
            await d["server"].async_stop()
        for name in ("calendars", "devices"):
            if d.get(name):
                await d[name].async_stop()
        await async_flush_all()

    async def async_restart(self) -> None:
        await self.async_stop()
        await self.async_start()


def _host(p: StandalonePlatform) -> str:
    try:
        return p.local_host()
    except BildschemaError:
        return "localhost"


async def async_serve(data: Path) -> None:
    import signal  # noqa: PLC0415

    app = App(data)
    await app.async_start()
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop.set)
        except (NotImplementedError, RuntimeError):
            pass
    await stop.wait()
    await app.async_stop()
