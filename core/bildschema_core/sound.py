"""Sound cues on speakers at the right moments of a routine – the planning. Playing them on the
speakers is done by the platform's subclass (`_deliver`)."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Callable

from .clock import callback, dt_util
from .i18n import is_swedish
from .platform import Platform
from .sound_cues import cue_times

_LOGGER = logging.getLogger(__name__)

PLAN_EVERY = timedelta(seconds=20)
PLAN_AHEAD = timedelta(seconds=90)
LATE_OK = timedelta(seconds=5)       # a cue this late still plays (e.g. just after a restart)


class SoundScheduler:
    def __init__(self, platform: Platform, manager) -> None:
        self.p = platform
        self.manager = manager
        self._timers: dict[str, Callable[[], None]] = {}
        self._fired: dict[str, datetime] = {}
        self._unsub: list[Callable[[], None]] = []

    @callback
    def start(self) -> None:
        self._unsub.append(self.p.every(PLAN_EVERY, self._plan))
        self._unsub.append(self.manager.async_add_listener(self._reset))
        self.p.create_task(self._plan())

    @callback
    def stop(self) -> None:
        for unsub in self._unsub:
            unsub()
        self._unsub.clear()
        self._cancel()

    @callback
    def _cancel(self) -> None:
        for unsub in self._timers.values():
            unsub()
        self._timers.clear()

    @callback
    def _reset(self) -> None:
        """Routines or settings changed: plan again from scratch."""
        self._cancel()
        self.p.create_task(self._plan())

    async def _plan(self, _now: datetime | None = None) -> None:
        events = await self.manager._async_display_events()  # noqa: SLF001 – shared cache
        now = dt_util.utcnow()
        for key, when in list(self._fired.items()):
            if now - when > timedelta(days=1):
                del self._fired[key]
        for inst in self.manager._instances(events):  # noqa: SLF001
            routine = inst["routine"]
            if routine.get("agenda"):
                continue  # agendas have no times: no sounds, no wake-up light
            for item in cue_times(routine, inst["start"]):
                players = [*item["players"], *self._extra_players(item)]
                if not players:
                    continue
                key = f"{routine['id']}|{inst['start'].timestamp():.0f}|{item['index']}|{item['kind']}"
                if key in self._timers or key in self._fired:
                    continue
                if now - LATE_OK <= item["at"] <= now + PLAN_AHEAD:
                    self._timers[key] = self.p.at(max(item["at"], now), self._fire_cb(key, {**item, "players": players}))

    def _fire_cb(self, key: str, item: dict[str, Any]):
        @callback
        def _fire(_now: datetime) -> None:
            self._timers.pop(key, None)
            self._fired[key] = dt_util.utcnow()
            self.p.create_task(self.async_play(item["players"], item["cue"], item["volume"], dict(item["values"])))

        return _fire

    def _extra_players(self, item: dict[str, Any]) -> list[str]:
        """More places for a cue besides its speakers (the standalone version: this computer's own sound output,
        for the cues the display page would play). None in Home Assistant."""
        return []

    # ---------------------------------------------------------------- playing
    async def async_play(self, players: list[str], cue: dict[str, Any], volume: float | None, values: dict[str, Any]) -> None:
        """Play one cue on the chosen speakers. Errors are logged, never raised."""
        try:
            await self._async_play(players, cue, volume, values, raise_errors=False)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Bildschema: could not play a sound")

    async def _async_play(self, players: list[str], cue: dict[str, Any], volume: float | None, values: dict[str, Any], raise_errors: bool) -> None:
        screens = self.p.objects.get("screens")
        if screens and not raise_errors:
            # A TV that shows the display page would open its media player on top of the page;
            # the page on that TV plays the sound itself instead (see the display state).
            players = [p for p in players if not screens.showing_on(p)]
        if not players:
            return
        await self._deliver(players, cue, volume, values, raise_errors)

    async def _deliver(self, players: list[str], cue: dict[str, Any], volume: float | None, values: dict[str, Any], raise_errors: bool) -> None:
        """Plays the cue (a sound or spoken text) on the speakers. Provided by the platform."""
        raise NotImplementedError

    async def async_test(self, players: list[str], cue: dict[str, Any], volume: float | None, routine_name: str) -> None:
        values = {"step": "Frukost" if is_swedish(self.p.language) else "Breakfast", "next": "Borsta tänderna" if is_swedish(self.p.language) else "Brush teeth",
                  "routine": routine_name, "seconds": int(cue.get("seconds") or 10)}
        await self._async_play(players, cue, volume, values, raise_errors=True)


