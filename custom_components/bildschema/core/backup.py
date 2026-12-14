"""Backup of everything Bildschema keeps, to and from one .zip file.

In the file: routines, agendas, boards (with scores, checklists and what is ticked off), the settings, uploaded
pictures and sound clips. Everything secret only when the file is protected with a password ("include accounts and
logins"; and in the undo copies, which stay on this computer): the remote control's accounts, the calendar logins and
paired devices (the standalone version), the secret key of the display addresses and the SSH key for Raspberry Pi screens.
Not in it: what is shown right now / TV snapshots / wake-up lights in progress (they are rebuilt), the https
certificate (made again by the DuckDNS app), pictures in Home Assistant's media folders.

A restore replaces routines, boards, settings, pictures and sounds; accounts, logins and keys that are here already
stay (the same name: the one here is kept) and the file's new ones are added. Before a restore the current state is
saved as a backup of its own, so a restore can be undone (an undo puts back exactly what was there).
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

from . import crypt
from .const import IMAGE_DIR, SOUND_DIR, VERSION

# Parts with logins, keys and tokens (the standalone version's calendars and devices).
SECRET_PARTS = ("calendars", "devices")
from .errors import error
from .i18n import tr
from .platform import Platform

_LOGGER = logging.getLogger(__name__)

FORMAT = "bildschema-backup"
FORMAT_VERSION = 1
SSH_KEY_FILE = ".storage/bildschema_ssh_key"
UNDO_DIR = "bildschema_backups"
KEEP_UNDO = 3
MAX_RESTORE_BYTES = 2 * 1024**3


async def _async_state(p: Platform, secrets: bool = False) -> dict[str, Any]:
    """Everything that is kept in storage, as it is right now."""
    d = p.objects
    mgr, boards = d["manager"], d["boards"]
    settings = dict(mgr.settings)
    out: dict[str, Any] = {
        "main": {"routines": mgr.routines, "images": mgr.images, "sounds": mgr.sounds, "settings": settings},
        "boards": {"boards": boards.boards, "night": boards.night, "overrides": {}},
        "agenda": {"done": mgr.agenda_done, "closed": mgr.agenda_closed},
    }
    if secrets:
        out.update({name: d[name].backup() for name in SECRET_PARTS if d.get(name)})
        # The remote control's accounts (password hashes, no logins).
        out["users"] = d["users"].backup() if d.get("users") else {"users": []}
    else:
        settings.pop("key", None)  # the display addresses' key
    return out


def _write_zip(target: Path, state: dict[str, Any], config: Path, secrets: bool) -> None:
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
        for path in sorted((config / ".storage").glob("bildschema_ssh_key*")) if secrets else []:
            if path.is_file():
                zf.write(path, f"ssh/{path.name}")


async def async_make_zip(p: Platform, target: Path, password: str | None = None, secrets: bool = False) -> None:
    """The backup in `target`. With a password the file is encrypted, and the accounts, logins and keys are in it."""
    secrets = secrets or bool(password)
    state = await _async_state(p, secrets=secrets)
    state = json.loads(json.dumps(state))  # a copy, so nothing changes while it is written
    if not password:
        await p.run(_write_zip, target, state, Path(p.path()), secrets)
        await p.run(target.chmod, 0o600)
        return
    plain = Path(await p.run(lambda: tempfile.mkstemp(suffix=".zip", dir=str(target.parent))[1]))
    try:
        await p.run(_write_zip, plain, state, Path(p.path()), secrets)
        await p.run(crypt.encrypt_file, plain, target, password)
    finally:
        await p.run(lambda: plain.unlink(missing_ok=True))


async def async_is_encrypted(p: Platform, path: Path) -> bool:
    return await p.run(crypt.is_encrypted, path)


def password_header(value: str | None) -> str | None:
    """The password sent with a restore, in the header X-Bildschema-Password (base64 of UTF-8)."""
    if not value:
        return None
    import base64  # noqa: PLC0415

    try:
        return base64.b64decode(value).decode("utf-8") or None
    except ValueError:
        return None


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


def _apply_files(path: Path, config: Path, merge: bool) -> None:
    """Pictures and clips from the backup replace the ones here; its SSH key is used if there is none here
    (`merge`) or replaces it (an undo)."""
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
        if keys and merge and any((config / ".storage").glob("bildschema_ssh_key*")):
            keys = []  # the key here stays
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


async def async_undo_info(p: Platform) -> dict[str, Any] | None:
    files = await p.run(_undo_files, Path(p.path()))
    if not files:
        return None
    return {"name": files[-1].name, "created": datetime.fromtimestamp(files[-1].stat().st_mtime).astimezone().isoformat(timespec="seconds")}


async def async_restore(p: Platform, path: Path, save_current: bool = True, password: str | None = None, merge: bool = True) -> None:
    """Replaces what is in Bildschema with the backup in `path` (accounts, logins and keys: kept and added to, unless
    not `merge` – an undo), then starts it all again."""
    if await async_is_encrypted(p, path):
        if not password:
            raise error(tr(p.language, "Säkerhetskopian är skyddad med lösenord. Ange lösenordet."))
        plain = Path(await p.run(lambda: tempfile.mkstemp(suffix=".zip", dir=str(path.parent))[1]))
        try:
            try:
                await p.run(crypt.decrypt_file, path, plain, password)
            except crypt.BadPassword as err:
                raise error(tr(p.language, "Fel lösenord, eller så är filen skadad.")) from err
            await async_restore(p, plain, save_current=save_current, merge=merge)
        finally:
            await p.run(lambda: plain.unlink(missing_ok=True))
        return
    config = Path(p.path())
    try:
        data, _names = await p.run(_read_zip, path)
    except (ValueError, OSError, json.JSONDecodeError) as err:
        raise error(tr(p.language, "Filen är ingen säkerhetskopia från Bildschema ({err}).", err=err)) from err

    if save_current:
        folder = config / UNDO_DIR
        await p.run(lambda: folder.mkdir(exist_ok=True))
        await async_make_zip(p, folder / f"innan-aterstallning-{time.strftime('%Y%m%d-%H%M%S')}.zip", secrets=True)
        for extra in (await p.run(_undo_files, config))[:-KEEP_UNDO]:
            await p.run(extra.unlink)

    d = p.objects
    mgr, boards = d["manager"], d["boards"]
    main = data.get("main") or {}
    # Also in memory, so nothing that is saved before the reload below brings the old state back.
    key = mgr.settings.get("key")
    mgr.routines, mgr.images, mgr.sounds = main.get("routines", []), main.get("images", []), main.get("sounds", [])
    mgr.settings = main.get("settings") or mgr.settings
    if merge and key:
        mgr.settings["key"] = key  # the display addresses' key here stays (the addresses on the screens go on working)
    mgr.manual = []
    bd = data.get("boards") or {}
    boards.boards, boards.night, boards.overrides = bd.get("boards", []), bd.get("night", {}), {}
    ag = data.get("agenda") or {}
    mgr.agenda_done, mgr.agenda_closed = ag.get("done", {}), ag.get("closed", [])
    await mgr._store.async_save({  # noqa: SLF001
        "routines": main.get("routines", []), "images": main.get("images", []), "sounds": main.get("sounds", []),
        "settings": mgr.settings, "manual": []})
    await boards._store.async_save({**{"boards": [], "night": {}}, **(data.get("boards") or {}), "overrides": {}})  # noqa: SLF001
    await mgr._agenda_store.async_save({"done": {}, "closed": [], **(data.get("agenda") or {})})  # noqa: SLF001
    if (users := d.get("users")) is not None and "users" in data:  # only in password protected backups (and the undo copies)
        users.restore(data["users"], merge=merge)
        await users._store.async_save({"users": users.users, "sessions": users.sessions})  # noqa: SLF001
    for name in SECRET_PARTS:
        if (part := d.get(name)) is not None and name in data:
            await part.async_restore(data[name], merge=merge)
    await p.run(_apply_files, path, config, merge)

    # Start again with what was restored (servers, screens, entities).
    p.create_task(p.reload())


async def async_undo(p: Platform) -> None:
    files = await p.run(_undo_files, Path(p.path()))
    if not files:
        raise error(tr(p.language, "Det finns ingen återställning att ångra."))
    # The undo file itself is used up; what is here now is saved first, so even the undo can be undone.
    latest = files[-1]
    keep = latest.with_suffix(".anvand")
    await p.run(latest.rename, keep)
    try:
        await async_restore(p, keep, save_current=True, merge=False)
    finally:
        await p.run(lambda: keep.unlink(missing_ok=True))
