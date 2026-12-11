"""The core's platform without Home Assistant: JSON storage, asyncio timers, the data folder, its own settings."""

from __future__ import annotations

import asyncio
import inspect
import logging
import shutil
import socket
from collections.abc import Callable, Coroutine
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from bildschema_core import clock
from bildschema_core.errors import error
from bildschema_core.i18n import tr

from . import dt
from .store import JsonStore

_LOGGER = logging.getLogger("bildschema")

clock.use(dt)


class StandalonePlatform:
    def __init__(self, data: Path, language: str = "en") -> None:
        self.data = Path(data)
        self.language = language
        self.objects: dict[str, Any] = {}
        self.notes: dict[str, tuple[str, str]] = {}
        self.on_reload: Callable[[], Coroutine[Any, Any, None]] | None = None
        self._tasks: set[asyncio.Task] = set()
        dt.set_default_time_zone(dt.system_time_zone())

    @property
    def time_zone(self) -> str:
        return str(dt.get_default_time_zone())

    @property
    def media_dirs(self) -> dict[str, str]:
        return {"media": str(self.data / "media")}

    def path(self, *parts: str) -> str:
        return str(self.data.joinpath(*parts))

    async def run(self, func: Callable[..., Any], *args: Any) -> Any:
        return await asyncio.to_thread(func, *args)

    def create_task(self, coro: Coroutine[Any, Any, Any]) -> asyncio.Task:
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._done)
        return task

    def _done(self, task: asyncio.Task) -> None:
        self._tasks.discard(task)
        if not task.cancelled() and task.exception():
            _LOGGER.error("Bildschema: background task failed", exc_info=task.exception())

    def store(self, key: str, version: int = 1) -> JsonStore:
        return JsonStore(self.data / ".storage", key, version)

    def _call(self, action: Callable[[datetime], Any]) -> None:
        try:
            result = action(dt.utcnow())
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Bildschema: timer failed")
            return
        if inspect.isawaitable(result):
            self.create_task(result)

    def every(self, interval: timedelta, action: Callable[[datetime], Any]) -> Callable[[], None]:
        loop = asyncio.get_running_loop()
        seconds = interval.total_seconds()
        handle: list[asyncio.TimerHandle | None] = [None]

        def tick() -> None:
            handle[0] = loop.call_later(seconds, tick)
            self._call(action)

        handle[0] = loop.call_later(seconds, tick)
        return lambda: handle[0] and handle[0].cancel()

    def at(self, when: datetime, action: Callable[[datetime], Any]) -> Callable[[], None]:
        loop = asyncio.get_running_loop()
        state: dict[str, Any] = {}

        def fire() -> None:
            # Timers may wake up a little early: wait for the rest.
            left = (when - dt.utcnow()).total_seconds()
            if left > 0:
                state["h"] = loop.call_later(left, fire)
                return
            self._call(action)

        state["h"] = loop.call_later(max(0.0, (when - dt.utcnow()).total_seconds()), fire)
        return lambda: state["h"].cancel()

    def local_host(self) -> str:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("192.0.2.1", 9))  # nothing is sent: it only picks the network card the route goes through
                return s.getsockname()[0]
        except OSError as err:
            raise error(tr(self.language, "Datorns adress i hemnätverket kunde inte hittas")) from err

    def speakers(self) -> list[dict[str, Any]]:
        """The paired TVs and speakers (for the remote control). Whether they are on is known only once asked
        (Settings → Devices); devices not known to be off count as on."""
        devices = self.objects.get("devices")
        if not devices:
            return []
        return [{"id": e, "name": st["attributes"].get("friendly_name") or e, "on": st["state"] != "off" or e not in devices._states,  # noqa: SLF001
                 "speaker": st["attributes"].get("device_class") != "tv"}
                for e, st in devices.states().items()]

    def admin_url(self) -> str | None:
        return None  # administrators already have everything on the same page

    def notify(self, message: str, title: str, notification_id: str) -> None:
        self.notes[notification_id] = (title, message)
        _LOGGER.warning("%s: %s", title, message)

    def dismiss(self, notification_id: str) -> None:
        self.notes.pop(notification_id, None)

    async def calendar_events(self, calendar: str, start: datetime, end: datetime) -> list[dict[str, Any]]:
        hub = self.objects.get("calendars")
        if hub is None:
            return []
        return await hub.async_platform_events(calendar, start, end)

    async def fetch_media(self, media_id: str, refresh_token_id: str | None) -> bytes:
        raise error(tr(self.language, "Bilden kunde inte hämtas"))

    def find_ffmpeg(self) -> str | None:
        return shutil.which("ffmpeg")

    async def reload(self) -> None:
        if self.on_reload:
            await asyncio.sleep(1)  # let the answer to the restore reach the browser first
            await self.on_reload()
