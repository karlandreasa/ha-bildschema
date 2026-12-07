"""Bildschema OS: the first administrator and the reserve login through code.txt on the memory card's boot partition
(FAT, so it can be filled in on any computer). Only on the image: the service gets BILDSCHEMA_CODE_FILE there.

- code.txt has the lines "användare=" and "lösenord=". If both are filled in when Bildschema starts, those
  details log in as a temporary administrator (no account is made). The file is emptied again (the empty lines)
  only when someone logs in with an ordinary administrator account – until then it keeps working.
- No administrator and an empty file: the web page shows a form where the administrator is made.
- No administrator and a filled-in file: no open form – the login, with the details from code.txt.
- The file missing (deleted) when Bildschema starts: the form is shown whether there are administrators or not,
  until an administrator has been made there (existing accounts stay). The file is made again, with the empty lines.
Writing the file (it belongs to root) goes through the root helper: "bildschema-system codefile reset"."""

from __future__ import annotations

import hmac
import logging
import os
import secrets
import time
from pathlib import Path
from typing import Any

from bildschema_core.errors import error
from bildschema_core.i18n import tr
from bildschema_core.users import SESSION_DAYS

_LOGGER = logging.getLogger(__name__)

STORE_KEY = "bildschema.rescue"
EMPTY = "användare=\nlösenord=\n"
CODE_USER = "_code"


def code_file() -> Path | None:
    value = os.environ.get("BILDSCHEMA_CODE_FILE")
    return Path(value) if value else None


def parse(raw: bytes) -> tuple[str, str]:
    """The user name and password in code.txt (also saved by Windows' Notepad: BOM, CRLF, Latin-1)."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    user = password = ""
    for line in text.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().lower()
        if key.startswith(("anv", "user")):
            user = value.strip()
        elif key.startswith(("lös", "los", "pass")):
            password = value.strip()
    return user, password


class Rescue:
    def __init__(self, p, users) -> None:
        self.p = p
        self.users = users
        self.path = code_file()
        self._store = p.store(STORE_KEY)
        self.code: tuple[str, str] | None = None  # from code.txt, read when Bildschema started
        self.forced = False  # code.txt was missing: the form until an administrator has been made there
        self.sessions: dict[str, float] = {}  # temporary administrators: token -> expires

    @property
    def enabled(self) -> bool:
        return self.path is not None

    async def async_load(self) -> None:
        if not self.enabled:
            return
        data = await self._store.async_load() or {}
        self.forced = bool(data.get("forced"))
        try:
            raw = await self.p.run(self.path.read_bytes)
        except FileNotFoundError:
            raw = None
        except OSError as err:
            _LOGGER.warning("Bildschema: %s can't be read: %s", self.path, err)
            raw = b""
        if raw is None:
            self.forced = True
            await self._store.async_save({"forced": True})
            await self._reset_file()
            return
        user, password = parse(raw)
        self.code = (user, password) if user and password else None

    def _admins(self) -> bool:
        return any(u.get("role") == "admin" for u in self.users.users)

    def form_open(self) -> bool:
        """The open form where the administrator is made."""
        return self.enabled and (self.forced or (not self._admins() and self.code is None))

    def info(self) -> dict[str, Any]:
        """For the login page."""
        return {"setup": self.form_open(), "code": self.code is not None and not self.form_open(), "admins": self._admins()}

    # ---------------------------------------------------------------- the reserve login
    def check(self, username: str, password: str) -> bool:
        if not self.code:
            return False
        user, pw = self.code
        return hmac.compare_digest(username.strip().lower().encode(), user.lower().encode()) and hmac.compare_digest(password.encode(), pw.encode())

    def new_session(self) -> tuple[str, dict[str, Any]]:
        token = secrets.token_urlsafe(32)
        self.sessions[token] = time.time() + SESSION_DAYS * 86400
        return token, self.user()

    def user(self) -> dict[str, Any]:
        name = self.code[0] if self.code else "code.txt"
        return {"id": CODE_USER, "name": name, "username": name, "role": "admin", "temporary": True}

    def session(self, token: str | None) -> dict[str, Any] | None:
        if not token or self.sessions.get(token, 0) < time.time():
            return None
        return self.user()

    def logout(self, token: str | None) -> None:
        if token:
            self.sessions.pop(token, None)

    async def async_admin_logged_in(self) -> None:
        """Someone logged in with an ordinary administrator account: code.txt is emptied, its logins end."""
        if self.enabled and self.code is not None:
            self.code = None
            self.sessions.clear()
            await self._reset_file()

    # ---------------------------------------------------------------- the form
    async def async_setup(self, username: str, password: str) -> None:
        if not self.form_open():
            raise error(tr(self.p.language, "Administratören finns redan – logga in"))
        await self.users.async_save_user({"name": username, "username": username, "password": password, "role": "admin"})
        self.forced = False
        await self._store.async_save({"forced": False})

    async def _reset_file(self) -> None:
        from .system import _helper  # noqa: PLC0415

        try:
            await _helper(self.p, "codefile", "reset", timeout=30)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Bildschema: code.txt could not be reset: %s", err)
