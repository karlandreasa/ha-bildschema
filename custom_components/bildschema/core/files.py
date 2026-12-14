"""Pictures, still frames, photos and sounds as HTTP answers, and uploads – the same for the display server, the
remote control, Home Assistant's views and the standalone version (each only checks who may ask first)."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from aiohttp import web

from .const import MAX_IMAGE_UPLOAD, MAX_UPLOAD, SOUND_MIME
from .errors import BildschemaError
from .i18n import tr

PRIVATE = "private, max-age=86400"  # the panel and the remote control (logged in)
PUBLIC = "public, max-age=86400"
IMMUTABLE = "public, max-age=604800, immutable"  # pictures never change content under the same id


def _manager(p):
    mgr = p.objects.get("manager")
    if mgr is None:  # (not started yet)
        raise web.HTTPNotFound()
    return mgr


async def image(p, image_id: str, cache: str = PRIVATE) -> web.StreamResponse:
    path = _manager(p).image_path(image_id)
    if path is None or not await p.run(path.is_file):
        raise web.HTTPNotFound()
    return web.FileResponse(path, headers={"Cache-Control": cache})


async def still(p, image_id: str, frame: str, cache: str = PRIVATE) -> web.StreamResponse:
    try:
        path = await _manager(p).async_still_path(image_id, int(frame))
    except ValueError:
        path = None
    if path is None:
        raise web.HTTPNotFound()
    return web.FileResponse(path, headers={"Cache-Control": cache})


async def photo(p, board_id: str, key: str, cache: str = PRIVATE) -> web.StreamResponse:
    boards = p.objects.get("boards")
    path = await boards.async_photo(board_id, key) if boards else None
    if path is None:
        raise web.HTTPNotFound()
    return web.FileResponse(path, headers={"Cache-Control": cache})


async def sound(p, sound_id: str) -> web.StreamResponse:
    """No login anywhere: speakers can't log in, and the files are not private."""
    path = _manager(p).sound_path(sound_id)
    if path is None or not await p.run(path.is_file):
        raise web.HTTPNotFound()
    mime = SOUND_MIME.get(path.suffix.lstrip("."), "application/octet-stream")
    return web.FileResponse(path, headers={"Content-Type": mime, "Cache-Control": PUBLIC})


async def _file_field(request: web.Request):
    reader = await request.multipart()
    field = await reader.next()
    while field is not None and field.name != "file":
        field = await reader.next()
    return field


def _message(text: str, status: int) -> web.Response:
    return web.json_response({"message": text}, status=status)


async def upload_image(p, request: web.Request) -> web.Response:
    """A picture (multipart, field "file"; moving GIFs keep their animation). The caller has checked it's an admin."""
    field = await _file_field(request)
    if field is None:
        return _message("No file", 400)
    chunks, size = [], 0
    while chunk := await field.read_chunk(256 * 1024):
        size += len(chunk)
        if size > MAX_IMAGE_UPLOAD:
            return _message(tr(p.language, "Filen är för stor (max {mb} MB)", mb=MAX_IMAGE_UPLOAD // 1048576), 413)
        chunks.append(chunk)
    try:
        img = await _manager(p).async_add_image_bytes(b"".join(chunks), Path(field.filename or "").stem, photo=request.query.get("photo") == "1")
    except BildschemaError as err:
        return _message(str(err), 400)
    return web.json_response({"image": img})


async def upload_sound(p, request: web.Request) -> web.Response:
    """A sound clip (multipart, field "file"), streamed to disk. The caller has checked it's an admin."""
    field = await _file_field(request)
    if field is None:
        return _message("No file", 400)
    mgr = _manager(p)
    await p.run(lambda: mgr.sound_dir.mkdir(parents=True, exist_ok=True))
    suffix = Path(field.filename or "").suffix.lower()[:8]
    tmp = Path(await p.run(lambda: tempfile.mkstemp(suffix=suffix, dir=mgr.sound_dir)[1]))
    size = 0
    try:
        out: Any = await p.run(tmp.open, "wb")
        try:
            while chunk := await field.read_chunk(256 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD:
                    return _message(tr(p.language, "Filen är för stor (max {mb} MB)", mb=MAX_UPLOAD // 1048576), 413)
                await p.run(out.write, chunk)
        finally:
            await p.run(out.close)
        try:
            clip = await mgr.async_import_sound(tmp, Path(field.filename or "clip").stem)
        except BildschemaError as err:
            return _message(str(err), 400)
    finally:
        await p.run(lambda: tmp.unlink(missing_ok=True))
    return web.json_response({"sound": clip})
