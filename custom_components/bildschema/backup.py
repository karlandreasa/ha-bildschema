"""Backup of everything Bildschema keeps, to and from one .zip file.

In the file: routines, agendas, boards (with scores, checklists and what is ticked off), all settings (with the
secret key of the display addresses), the SSH key for Raspberry Pi screens, uploaded pictures and sound clips.
Not in it: what is shown right now / TV snapshots / wake-up lights in progress (they are rebuilt), the https
certificate (made again by the DuckDNS app), pictures in Home Assistant's media folders.

Before a restore the current state is saved as a backup of its own, so a restore can be undone.
"""

from __future__ import annotations

import json
import logging
import shutil
import tempfile
import time
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any

from aiohttp import web
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN, IMAGE_DIR, SOUND_DIR, VERSION
from .i18n import tr

_LOGGER = logging.getLogger(__name__)

FORMAT = "bildschema-backup"
FORMAT_VERSION = 1
SSH_KEY_FILE = ".storage/bildschema_ssh_key"
UNDO_DIR = "bildschema_backups"
KEEP_UNDO = 3
MAX_RESTORE_BYTES = 2 * 1024**3


def _d(hass: HomeAssistant) -> dict[str, Any]:
    return hass.data[DOMAIN]


async def _async_state(hass: HomeAssistant) -> dict[str, Any]:
    """Everything that is kept in Home Assistant's storage, as it is right now."""
    d = _d(hass)
    mgr, boards = d["manager"], d["boards"]
    return {
        "main": {"routines": mgr.routines, "images": mgr.images, "sounds": mgr.sounds, "settings": mgr.settings, "override": None},
        "boards": {"boards": boards.boards, "places": boards.places, "night": boards.night, "overrides": {}},
        "agenda": {"done": mgr.agenda_done, "closed": mgr.agenda_closed},
    }


def _write_zip(target: Path, state: dict[str, Any], config: Path) -> None:
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("bildschema.json", json.dumps(
            {"format": FORMAT, "format_version": FORMAT_VERSION, "version": VERSION,
             "created": datetime.now().astimezone().isoformat(timespec="seconds"), **state},
            ensure_ascii=False, indent=1))
        for folder, name in ((config / IMAGE_DIR, "images"), (config / SOUND_DIR, "sounds")):
            if folder.is_dir():
                for path in sorted(folder.iterdir()):
                    if path.is_file():
                        zf.write(path, f"{name}/{path.name}", compress_type=zipfile.ZIP_STORED)  # pictures and clips are compressed already
        for path in sorted((config / ".storage").glob("bildschema_ssh_key*")):
            if path.is_file():
                zf.write(path, f"ssh/{path.name}")


async def async_make_zip(hass: HomeAssistant, target: Path) -> None:
    state = await _async_state(hass)
    state = json.loads(json.dumps(state))  # a copy, so nothing changes while it is written
    await hass.async_add_executor_job(_write_zip, target, state, Path(hass.config.path()))


def _read_zip(path: Path) -> tuple[dict[str, Any], list[str]]:
    """Checks the file and returns its settings and the names of its files."""
    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile as err:
        raise ValueError("not a zip file") from err
    with zf:
        names = zf.namelist()
        if "bildschema.json" not in names:
            raise ValueError("no bildschema.json")
        data = json.loads(zf.read("bildschema.json"))
        if data.get("format") != FORMAT or int(data.get("format_version", 0)) > FORMAT_VERSION:
            raise ValueError("unknown format")
        for name in names:
            p = PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts or (len(p.parts) > 1 and p.parts[0] not in ("images", "sounds", "ssh")):
                raise ValueError(f"unexpected file {name}")
        return data, names


def _apply_files(path: Path, config: Path) -> None:
    """Pictures, clips and the SSH key from the backup replace the ones here."""
    with zipfile.ZipFile(path) as zf:
        for name, folder in (("images", config / IMAGE_DIR), ("sounds", config / SOUND_DIR)):
            fresh = folder.with_name(folder.name + ".restore")
            shutil.rmtree(fresh, ignore_errors=True)
            fresh.mkdir(parents=True)
            for entry in zf.namelist():
                p = PurePosixPath(entry)
                if len(p.parts) == 2 and p.parts[0] == name and p.name:
                    (fresh / p.name).write_bytes(zf.read(entry))
            old = folder.with_name(folder.name + ".old")
            shutil.rmtree(old, ignore_errors=True)
            if folder.exists():
                folder.rename(old)
            fresh.rename(folder)
            shutil.rmtree(old, ignore_errors=True)
        keys = [e for e in zf.namelist() if PurePosixPath(e).parts[0] == "ssh" and PurePosixPath(e).name.startswith("bildschema_ssh_key")]
        if keys:
            for old_key in (config / ".storage").glob("bildschema_ssh_key*"):
                old_key.unlink()
            for entry in keys:
                dest = config / ".storage" / PurePosixPath(entry).name
                dest.write_bytes(zf.read(entry))
                dest.chmod(0o600)


def _undo_files(config: Path) -> list[Path]:
    folder = config / UNDO_DIR
    return sorted(folder.glob("innan-aterstallning-*.zip")) if folder.is_dir() else []


async def async_undo_info(hass: HomeAssistant) -> dict[str, Any] | None:
    files = await hass.async_add_executor_job(_undo_files, Path(hass.config.path()))
    if not files:
        return None
    return {"name": files[-1].name, "created": datetime.fromtimestamp(files[-1].stat().st_mtime).astimezone().isoformat(timespec="seconds")}


async def async_restore(hass: HomeAssistant, path: Path, save_current: bool = True) -> None:
    """Replaces everything in Bildschema with the backup in `path`, then reloads the integration."""
    config = Path(hass.config.path())
    try:
        data, _names = await hass.async_add_executor_job(_read_zip, path)
    except (ValueError, OSError, json.JSONDecodeError) as err:
        raise HomeAssistantError(tr(hass, "Filen är ingen säkerhetskopia från Bildschema ({err}).", err=err)) from err

    if save_current:
        folder = config / UNDO_DIR
        await hass.async_add_executor_job(lambda: folder.mkdir(exist_ok=True))
        await async_make_zip(hass, folder / f"innan-aterstallning-{time.strftime('%Y%m%d-%H%M%S')}.zip")
        for extra in (await hass.async_add_executor_job(_undo_files, config))[:-KEEP_UNDO]:
            await hass.async_add_executor_job(extra.unlink)

    d = _d(hass)
    mgr, boards = d["manager"], d["boards"]
    main = data.get("main") or {}
    # Also in memory, so nothing that is saved before the reload below brings the old state back.
    mgr.routines, mgr.images, mgr.sounds = main.get("routines", []), main.get("images", []), main.get("sounds", [])
    mgr.settings = main.get("settings") or mgr.settings
    mgr.override = None
    bd = data.get("boards") or {}
    boards.boards, boards.places, boards.night, boards.overrides = bd.get("boards", []), bd.get("places", {}), bd.get("night", {}), {}
    ag = data.get("agenda") or {}
    mgr.agenda_done, mgr.agenda_closed = ag.get("done", {}), ag.get("closed", [])
    await mgr._store.async_save({  # noqa: SLF001
        "routines": main.get("routines", []), "images": main.get("images", []), "sounds": main.get("sounds", []),
        "settings": mgr.settings, "override": None})
    await boards._store.async_save({**{"boards": [], "places": {}, "night": {}}, **(data.get("boards") or {}), "overrides": {}})  # noqa: SLF001
    await mgr._agenda_store.async_save({"done": {}, "closed": [], **(data.get("agenda") or {})})  # noqa: SLF001
    await hass.async_add_executor_job(_apply_files, path, config)

    # Start again with what was restored (servers, screens, entities).
    entries = hass.config_entries.async_entries(DOMAIN)
    if entries:
        hass.async_create_task(hass.config_entries.async_reload(entries[0].entry_id))


async def async_undo(hass: HomeAssistant) -> None:
    files = await hass.async_add_executor_job(_undo_files, Path(hass.config.path()))
    if not files:
        raise HomeAssistantError(tr(hass, "Det finns ingen återställning att ångra."))
    # The undo file itself is used up; what is here now is saved first, so even the undo can be undone.
    latest = files[-1]
    keep = latest.with_suffix(".anvand")
    await hass.async_add_executor_job(latest.rename, keep)
    try:
        await async_restore(hass, keep, save_current=True)
    finally:
        await hass.async_add_executor_job(lambda: keep.unlink(missing_ok=True))


def _admin(request: web.Request) -> bool:
    user = request.get("hass_user")
    return user is not None and user.is_admin


class BackupView(HomeAssistantView):
    """GET: the backup as a .zip file (admins only)."""

    url = "/api/bildschema/backup"
    name = "api:bildschema:backup"
    requires_auth = True

    async def get(self, request: web.Request) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        if not _admin(request):
            return self.json_message("Admin only", status_code=403)
        tmp = Path(tempfile.mkstemp(suffix=".zip")[1])
        try:
            await async_make_zip(hass, tmp)
            name = f"bildschema-{time.strftime('%Y-%m-%d-%H%M')}.zip"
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
            await async_restore(hass, tmp)
        except HomeAssistantError as err:
            return self.json_message(str(err), status_code=400)
        finally:
            await hass.async_add_executor_job(lambda: tmp.unlink(missing_ok=True))
        return self.json({"ok": True})
