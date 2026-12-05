"""Storage in JSON files, in the same place and format as Home Assistant's `.storage` (so a backup can move
between Home Assistant and the standalone program, and the core's keys stay the same)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

_LOGGER = logging.getLogger(__name__)
_PENDING: set[JsonStore] = set()


class JsonStore:
    def __init__(self, folder: Path, key: str, version: int = 1) -> None:
        self.path = folder / key
        self.key = key
        self.version = version
        self._func: Callable[[], Any] | None = None
        self._timer: asyncio.TimerHandle | None = None

    async def async_load(self) -> Any:
        try:
            raw = await asyncio.to_thread(self.path.read_text, "utf-8")
        except FileNotFoundError:
            return None
        try:
            return json.loads(raw).get("data")
        except (ValueError, AttributeError):
            _LOGGER.error("Bildschema: %s could not be read", self.path)
            return None

    async def async_save(self, data: Any) -> None:
        self._cancel()
        await asyncio.to_thread(self._write, data)

    def async_delay_save(self, data_func: Callable[[], Any], delay: float = 0) -> None:
        self._cancel()
        self._func = data_func
        _PENDING.add(self)
        self._timer = asyncio.get_running_loop().call_later(delay, lambda: asyncio.ensure_future(self._flush()))

    async def _flush(self) -> None:
        func, self._func = self._func, None
        _PENDING.discard(self)
        if func is not None:
            await asyncio.to_thread(self._write, func())

    def _cancel(self) -> None:
        if self._timer:
            self._timer.cancel()
            self._timer = None
        self._func = None
        _PENDING.discard(self)

    def _write(self, data: Any) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps({"version": self.version, "minor_version": 1, "key": self.key, "data": data}, indent=4, ensure_ascii=False)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=f".{self.key}.")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(text)
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise


async def async_flush_all() -> None:
    """Writes everything that is waiting (before stopping)."""
    for store in list(_PENDING):
        if store._timer:  # noqa: SLF001
            store._timer.cancel()  # noqa: SLF001
        await store._flush()  # noqa: SLF001
