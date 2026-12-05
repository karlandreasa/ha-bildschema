"""What the core needs from the system it runs in. The Home Assistant integration and the standalone
program each provide one of these; the core never talks to Home Assistant directly."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Coroutine
from datetime import datetime, timedelta
from typing import Any, Protocol


class Store(Protocol):
    """Keeps one piece of data (a dict) between restarts."""

    async def async_load(self) -> Any: ...
    async def async_save(self, data: Any) -> None: ...
    def async_delay_save(self, data_func: Callable[[], Any], delay: float = 0) -> None: ...


class Platform(Protocol):
    @property
    def language(self) -> str | None:
        """The user interface language ("sv", "en" …)."""

    @property
    def time_zone(self) -> str:
        """IANA name of the local time zone."""

    @property
    def media_dirs(self) -> dict[str, str]:
        """Folders the photo frame may read (name -> path)."""

    @property
    def objects(self) -> dict[str, Any]:
        """The running parts, by name: manager, boards, screens, sounds, server …"""

    def path(self, *parts: str) -> str:
        """A path in the data folder."""

    async def run(self, func: Callable[..., Any], *args: Any) -> Any:
        """Runs blocking work (files, pictures) outside the event loop."""

    def create_task(self, coro: Coroutine[Any, Any, Any]) -> Any: ...

    def store(self, key: str, version: int = 1) -> Store:
        """Storage under `key` – the HA integration keeps the same keys and format as always."""

    def every(self, interval: timedelta, action: Callable[[datetime], Any]) -> Callable[[], None]:
        """Calls `action(now)` every `interval`; returns a function that stops it. `action` is a coroutine
        function or marked with clock.callback."""

    def at(self, when: datetime, action: Callable[[datetime], Any]) -> Callable[[], None]:
        """Calls `action(now)` once at `when` (UTC); returns a function that cancels it."""

    def local_host(self) -> str:
        """This computer's address in the home network (for links given to TVs and speakers).
        Raises (with a text for the user) if it isn't known."""

    def admin_url(self) -> str | None:
        """Where administrators manage Bildschema (shown on the remote control page)."""

    def notify(self, message: str, title: str, notification_id: str) -> None: ...

    def dismiss(self, notification_id: str) -> None: ...

    async def calendar_events(self, calendar: str, start: datetime, end: datetime) -> list[dict[str, Any]]:
        """Events in the calendar between start and end, as dicts with summary, start, end (date or datetime
        as text or objects). Raises on failure."""

    async def reload(self) -> None:
        """Starts the whole thing again (after a restore)."""


Listener = Callable[[], None]
AsyncAction = Callable[[], Awaitable[None]]
