"""Just enough of aiohttp.web to run Bildschema's servers in tests: routing, requests (query, cookies, json,
multipart), responses (text, json, files, streams, cookies) and HTTP errors. One request per connection."""
from __future__ import annotations

import asyncio
import json as _json
import mimetypes
import re
from http import HTTPStatus
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit


class _CIDict(dict):
    def __init__(self, items=()):
        super().__init__()
        for k, v in items:
            self[k] = v

    def __setitem__(self, k, v):
        super().__setitem__(k.lower(), v)

    def __getitem__(self, k):
        return super().__getitem__(k.lower())

    def get(self, k, d=None):
        return super().get(k.lower(), d)

    def __contains__(self, k):
        return super().__contains__(k.lower())


class StreamResponse:
    def __init__(self, *, status=200, reason=None, headers=None):
        self.status = status
        self.headers = _CIDict((headers or {}).items())
        self._cookies: list[str] = []
        self._writer = None
        self._chunks: list[bytes] = []
        self.prepared = False

    def set_cookie(self, name, value, *, max_age=None, path="/", httponly=None, samesite=None, secure=None, expires=None, domain=None):
        c = f"{name}={value}; Path={path}"
        if max_age is not None:
            c += f"; Max-Age={int(max_age)}"
        if httponly:
            c += "; HttpOnly"
        if samesite:
            c += f"; SameSite={samesite}"
        if secure:
            c += "; Secure"
        self._cookies.append(c)

    def del_cookie(self, name, *, path="/", domain=None):
        self._cookies.append(f"{name}=; Path={path}; Max-Age=0")

    def _head(self, length=None):
        lines = [f"HTTP/1.1 {self.status} {HTTPStatus(self.status).phrase}"]
        h = dict(self.headers)
        if length is not None:
            h["content-length"] = str(length)
        h["connection"] = "close"
        lines += [f"{k}: {v}" for k, v in h.items()]
        lines += [f"Set-Cookie: {c}" for c in self._cookies]
        return ("\r\n".join(lines) + "\r\n\r\n").encode("latin-1", "replace")

    async def prepare(self, request):
        self._writer = request._writer
        self.prepared = True
        self._writer.write(self._head())
        await self._writer.drain()

    async def write(self, data):
        self._writer.write(data)
        await self._writer.drain()

    async def write_eof(self, data=b""):
        if data:
            await self.write(data)

    async def _send(self, request):
        if not self.prepared:
            body = self._body_bytes()
            request._writer.write(self._head(len(body)) + (b"" if request.method == "HEAD" else body))
            await request._writer.drain()

    def _body_bytes(self):
        return b""


class Response(StreamResponse):
    def __init__(self, *, body=None, status=200, reason=None, text=None, headers=None, content_type=None, charset=None):
        super().__init__(status=status, headers=headers)
        if text is not None:
            body = text.encode(charset or "utf-8")
            content_type = content_type or "text/plain"
            charset = charset or "utf-8"
        self.body = body or b""
        if content_type and "content-type" not in self.headers:
            self.headers["Content-Type"] = content_type + (f"; charset={charset}" if charset else "")
        self.text = text

    def _body_bytes(self):
        return self.body if isinstance(self.body, bytes) else str(self.body).encode()


def json_response(data=None, *, text=None, body=None, status=200, headers=None, content_type="application/json", dumps=_json.dumps):
    return Response(body=(text or dumps(data)).encode(), status=status, headers=headers, content_type=content_type)


class FileResponse(StreamResponse):
    def __init__(self, path, *, status=200, headers=None, chunk_size=256 * 1024):
        super().__init__(status=status, headers=headers)
        self.path = Path(path)

    async def _send(self, request):
        if not self.path.is_file():
            return await HTTPNotFound()._send(request)
        if "content-type" not in self.headers:
            self.headers["Content-Type"] = mimetypes.guess_type(str(self.path))[0] or "application/octet-stream"
        data = self.path.read_bytes()
        request._writer.write(self._head(len(data)) + data)
        await request._writer.drain()


class HTTPException(Response, Exception):
    status_code = 500

    def __init__(self, *, headers=None, reason=None, text=None, content_type=None):
        Response.__init__(self, status=self.status_code, headers=headers, text=text if text is not None else f"{self.status_code}: {HTTPStatus(self.status_code).phrase}", content_type=content_type)
        Exception.__init__(self, self.status_code)


def _exc(name, code, base=HTTPException):
    return type(name, (base,), {"status_code": code})


HTTPBadRequest = _exc("HTTPBadRequest", 400)
HTTPUnauthorized = _exc("HTTPUnauthorized", 401)
HTTPForbidden = _exc("HTTPForbidden", 403)
HTTPNotFound = _exc("HTTPNotFound", 404)
HTTPMethodNotAllowed = _exc("HTTPMethodNotAllowed", 405)
HTTPRequestEntityTooLarge = _exc("HTTPRequestEntityTooLarge", 413)


class HTTPFound(HTTPException):
    status_code = 302

    def __init__(self, location, **kw):
        super().__init__(**kw)
        self.headers["Location"] = str(location)


class _Content:
    def __init__(self, data: bytes):
        self._data, self._pos = data, 0

    async def read(self, n=-1):
        if n < 0:
            n = len(self._data) - self._pos
        chunk = self._data[self._pos:self._pos + n]
        self._pos += len(chunk)
        return chunk


class _Field:
    def __init__(self, name, filename, data):
        self.name, self.filename, self._c = name, filename, _Content(data)

    async def read_chunk(self, size=8192):
        return await self._c.read(size)

    async def read(self, decode=False):
        return await self._c.read()


class _Multipart:
    def __init__(self, fields):
        self._fields = list(fields)

    async def next(self):
        return self._fields.pop(0) if self._fields else None


class Request(dict):
    def __init__(self, method, target, headers, body, writer, secure, remote):
        super().__init__()
        url = urlsplit(target)
        self.method = method
        self.path = unquote(url.path)
        self.query_string = url.query
        self.query = dict(parse_qsl(url.query, keep_blank_values=True))
        self.headers = headers
        self._body = body
        self.content = _Content(body)
        self._writer = writer
        self.secure = secure
        self.scheme = "https" if secure else "http"
        self.remote = remote
        self.match_info: dict = {}
        self.host = headers.get("Host", "")
        jar = SimpleCookie()
        try:
            jar.load(headers.get("Cookie", ""))
        except Exception:  # noqa: BLE001
            pass
        self.cookies = {k: m.value for k, m in jar.items()}

    def _limit(self):
        if len(self._body) > getattr(self, "_max", 1024 ** 2):
            raise HTTPRequestEntityTooLarge()

    async def read(self):
        self._limit()
        return self._body

    async def text(self):
        self._limit()
        return self._body.decode()

    async def json(self):
        self._limit()
        return _json.loads(self._body or b"null")

    async def post(self):
        return dict(parse_qsl(self._body.decode()))

    async def multipart(self):
        ctype = self.headers.get("Content-Type", "")
        m = re.search(r'boundary="?([^";]+)"?', ctype)
        fields = []
        if m:
            sep = b"--" + m.group(1).encode()
            for part in self._body.split(sep)[1:]:
                if part.startswith(b"--"):
                    break
                head, _, data = part.lstrip(b"\r\n").partition(b"\r\n\r\n")
                disp = head.decode("utf-8", "replace")
                name = re.search(r'name="([^"]*)"', disp)
                fname = re.search(r'filename="([^"]*)"', disp)
                fields.append(_Field(name.group(1) if name else None, fname.group(1) if fname else None, data[:-2] if data.endswith(b"\r\n") else data))
        return _Multipart(fields)


class _Route:
    def __init__(self, method, path, handler):
        self.method, self.handler = method, handler
        rx, pos = "", 0
        for m in re.finditer(r"\{(\w+)(?::([^{}]*(?:\{[^{}]*\}[^{}]*)*))?\}", path):
            rx += re.escape(path[pos:m.start()]) + f"(?P<{m.group(1)}>{m.group(2) or '[^/]+'})"
            pos = m.end()
        rx += re.escape(path[pos:])
        self.rx = re.compile("^" + rx + "$")


class _Router:
    def __init__(self):
        self.routes: list[_Route] = []

    def add_route(self, method, path, handler, **_kw):
        self.routes.append(_Route(method.upper(), path, handler))

    def add_get(self, path, handler, **kw):
        self.add_route("GET", path, handler)
        self.add_route("HEAD", path, handler)

    def add_post(self, path, handler, **kw):
        self.add_route("POST", path, handler)

    def add_put(self, path, handler, **kw):
        self.add_route("PUT", path, handler)

    def add_delete(self, path, handler, **kw):
        self.add_route("DELETE", path, handler)

    def resolve(self, method, path):
        found = False
        for r in self.routes:
            m = r.rx.match(path)
            if m:
                found = True
                if r.method in (method, "*"):
                    return r.handler, m.groupdict()
        raise (HTTPMethodNotAllowed if found else HTTPNotFound)()


class Application(dict):
    def __init__(self, *, client_max_size=1024 ** 2, middlewares=(), **_kw):
        super().__init__()
        self.router = _Router()
        self.client_max_size = client_max_size
        self.middlewares = list(middlewares)


class AppRunner:
    def __init__(self, app, **_kw):
        self.app = app
        self.sites: list = []

    async def setup(self):
        pass

    async def cleanup(self):
        for s in list(self.sites):
            await s.stop()


class TCPSite:
    def __init__(self, runner, host=None, port=8080, ssl_context=None, **_kw):
        self.runner, self.host, self.port, self.ssl = runner, host, port, ssl_context
        self._server = None

    async def start(self):
        self._server = await asyncio.start_server(self._handle, self.host or "0.0.0.0", self.port, ssl=self.ssl)
        self.runner.sites.append(self)

    async def stop(self):
        if self._server:
            self._server.close()
            self._server = None
        if self in self.runner.sites:
            self.runner.sites.remove(self)

    async def _handle(self, reader, writer):
        try:
            line = (await reader.readline()).decode("latin-1").strip()
            if not line:
                return
            method, target, _ = line.split(" ", 2)
            headers = _CIDict()
            while True:
                h = (await reader.readline()).decode("latin-1")
                if h in ("\r\n", "\n", ""):
                    break
                k, _, v = h.partition(":")
                headers[k.strip()] = v.strip()
            n = int(headers.get("Content-Length") or 0)
            body = await reader.readexactly(n) if n else b""
            peer = writer.get_extra_info("peername")
            req = Request(method.upper(), target, headers, body, writer, self.ssl is not None, peer[0] if peer else None)
            app = self.runner.app
            req._max = app.client_max_size  # like aiohttp: read()/json()/post() refuse a larger body
            try:
                handler, info = app.router.resolve(req.method, req.path)
                req.match_info = info
                resp = await handler(req)
            except HTTPException as exc:
                resp = exc
            except Exception as exc:  # noqa: BLE001
                import traceback
                traceback.print_exc()
                resp = Response(status=500, text=f"500: {exc}")
            await resp._send(req)
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        finally:
            try:
                writer.close()
            except Exception:  # noqa: BLE001
                pass
