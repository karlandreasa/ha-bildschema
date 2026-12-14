"""Bildschema's own user accounts, for the remote control web page ("Fjärrkontroll").

Roles: "admin" (Administratör) and "user" (Användare). Passwords are kept as salted PBKDF2 hashes.
A login gives a session (a random token in a cookie) that lasts SESSION_DAYS on that device.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
import uuid
from typing import Any

from .errors import error
from .i18n import tr
from .platform import Platform

STORE_KEY = "bildschema.users"
ROLES = ("admin", "user")
SESSION_DAYS = 90
ITERATIONS = 120_000
FAIL_LIMIT = 5            # failed logins in a row from one address …
FAIL_PAUSE = 60           # … then a pause of this many seconds (doubling, at most 15 min)


def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()


class Users:
    def __init__(self, platform: Platform) -> None:
        self.p = platform
        self._store = platform.store(STORE_KEY, 1)
        self.users: list[dict[str, Any]] = []
        self.sessions: dict[str, dict[str, Any]] = {}  # token -> {"user": id, "expires": epoch}
        self._fails: dict[str, list[float]] = {}  # address -> [count, blocked until, next pause]

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.users = data.get("users", [])
        now = time.time()
        self.sessions = {t: s for t, s in (data.get("sessions") or {}).items() if s.get("expires", 0) > now}

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"users": self.users, "sessions": self.sessions}, 1)

    def export(self) -> list[dict[str, Any]]:
        """The users without their passwords (for the settings page and the backup)."""
        return [{k: u.get(k) for k in ("id", "name", "username", "role")} for u in self.users]

    def backup(self) -> dict[str, Any]:
        """For the backup file: accounts with their password hashes, no sessions."""
        return {"users": self.users}

    def restore(self, data: dict[str, Any], merge: bool = True) -> None:
        """From a backup: accounts that are here stay (also one with the same name), the file's new ones are added
        – or, not `merge` (an undo), exactly the file's (everyone logged out)."""
        theirs = list(data.get("users") or [])
        if not merge:
            self.users, self.sessions = theirs, {}
            return
        names = {u["username"].lower() for u in self.users}
        ids = {u["id"] for u in self.users}
        self.users = self.users + [u for u in theirs if u.get("username", "").lower() not in names and u.get("id") not in ids]

    # ---------------------------------------------------------------- accounts (administrators in the panel)
    async def async_save_user(self, data: dict[str, Any]) -> dict[str, Any]:
        username = (data.get("username") or "").strip()
        name = (data.get("name") or "").strip() or username
        role = data.get("role") if data.get("role") in ROLES else "user"
        password = data.get("password") or ""
        if not username:
            raise error(tr(self.p.language, "Fyll i ett användarnamn"))
        clash = next((u for u in self.users if u["username"].lower() == username.lower() and u["id"] != data.get("id")), None)
        if clash:
            raise error(tr(self.p.language, "Användarnamnet {name} är upptaget", name=username))
        user = next((u for u in self.users if u["id"] == data.get("id")), None) if data.get("id") else None
        if user is None:
            if len(password) < 4:
                raise error(tr(self.p.language, "Lösenordet måste ha minst 4 tecken"))
            user = {"id": uuid.uuid4().hex[:12]}
            self.users.append(user)
        user.update(name=name[:60], username=username[:60], role=role)
        if password:
            if len(password) < 4:
                raise error(tr(self.p.language, "Lösenordet måste ha minst 4 tecken"))
            salt = secrets.token_hex(16)
            user["salt"], user["hash"] = salt, await self.p.run(_hash, password, salt)
            # A new password logs the account out everywhere.
            self.sessions = {t: s for t, s in self.sessions.items() if s["user"] != user["id"]}
        self._save()
        return {k: user.get(k) for k in ("id", "name", "username", "role")}

    async def async_delete_user(self, user_id: str) -> None:
        self.users = [u for u in self.users if u["id"] != user_id]
        self.sessions = {t: s for t, s in self.sessions.items() if s["user"] != user_id}
        self._save()

    # ---------------------------------------------------------------- logging in on the web page
    async def async_login(self, username: str, password: str, address: str) -> tuple[str, dict[str, Any]]:
        now = time.time()
        fail = self._fails.get(address)
        if fail and fail[1] > now:
            raise error(tr(self.p.language, "För många försök. Vänta {s} sekunder.", s=int(fail[1] - now) + 1))
        user = next((u for u in self.users if u["username"].lower() == (username or "").strip().lower()), None)
        ok = False
        if user and user.get("salt"):
            ok = hmac.compare_digest(await self.p.run(_hash, password or "", user["salt"]), user.get("hash", ""))
        else:
            await self.p.run(_hash, password or "", "00" * 16)  # the same time whether the name exists or not
        if not ok:
            count, _until, pause = fail or [0, 0, FAIL_PAUSE]
            count += 1
            if count >= FAIL_LIMIT:
                self._fails[address] = [0, now + pause, min(pause * 2, 900)]
            else:
                self._fails[address] = [count, 0, pause]
            raise error(tr(self.p.language, "Fel användarnamn eller lösenord"))
        self._fails.pop(address, None)
        token = secrets.token_urlsafe(32)
        self.sessions[token] = {"user": user["id"], "expires": now + SESSION_DAYS * 86400}
        self._save()
        return token, {k: user.get(k) for k in ("id", "name", "username", "role")}

    def session(self, token: str | None) -> dict[str, Any] | None:
        """The logged-in user for a session token, or None."""
        if not token:
            return None
        s = self.sessions.get(token)
        if not s or s.get("expires", 0) < time.time():
            return None
        return next((u for u in self.users if u["id"] == s["user"]), None)

    def logout(self, token: str | None) -> None:
        if token and self.sessions.pop(token, None):
            self._save()
