"""Sound cues on speakers at the right moments of a routine – the planning. Playing them on the
speakers is done by the platform's subclass (`_deliver`)."""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timedelta
from typing import Any, Callable

from .clock import callback, dt_util
from .i18n import is_swedish
from .platform import Platform
from .sound_cues import cue_times, fill

_LOGGER = logging.getLogger(__name__)

PLAN_EVERY = timedelta(seconds=20)
PLAN_AHEAD = timedelta(seconds=90)
LATE_OK = timedelta(seconds=5)       # a cue this late still plays (e.g. just after a restart)
LIVE_SECONDS = 20                    # how long a display page may still pick up a sound for an event


class SoundScheduler:
    def __init__(self, platform: Platform, manager) -> None:
        self.p = platform
        self.manager = manager
        self._timers: dict[str, Callable[[], None]] = {}
        self._fired: dict[str, datetime] = {}
        self._unsub: list[Callable[[], None]] = []
        # Sounds for events (an untimed routine starting or all ticked off, a board shown, a checklist done …)
        # that the display pages play: {key, at, ref ("r:<id>"/"b:<id>"), cue, values, browser, tvs}.
        self._live: list[dict[str, Any]] = []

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
                # Untimed routines: only "when it starts" (the rest comes from ticking off – see fire_event).
                key = f"{routine['id']}|{inst['start'].timestamp():.0f}|agenda|start"
                cue = ((routine.get("sound") or {}).get("cues") or {}).get("start") or {}
                if cue.get("mode") in ("sound", "tts") and key not in self._timers and key not in self._fired \
                        and now - LATE_OK <= inst["start"] <= now + PLAN_AHEAD:
                    self._timers[key] = self.p.at(max(inst["start"], now), self._event_cb(key, routine, f"r:{routine['id']}"))
                continue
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

    def _event_cb(self, key: str, routine: dict[str, Any], ref: str):
        @callback
        def _fire(_now: datetime) -> None:
            self._timers.pop(key, None)
            self._fired[key] = dt_util.utcnow()
            self.fire_event(routine, "start", ref, {"routine": routine.get("name", "")})

        return _fire

    # ---------------------------------------------------------------- sounds for events
    @callback
    def fire_event(self, owner: dict[str, Any], kind: str, ref: str, values: dict[str, Any]) -> None:
        """An untimed routine or a board has a sound for this ("start", "done", "row"): play it on its speakers,
        and let the display pages showing it play it too (if chosen, or the TV is one of its speakers)."""
        cfg = owner.get("sound") or {}
        cue = (cfg.get("cues") or {}).get(kind) or {}
        if cue.get("mode") not in ("sound", "tts"):
            return
        players = list(cfg.get("players") or [])
        screens = self.p.objects.get("screens")
        tvs = [x for x in players if screens and screens.showing_on(x)]
        extra = self._extra_players({"browser": bool(cfg.get("browser")), "players": players, "cue": cue})
        if players or extra:
            self.p.create_task(self.async_play([*players, *extra], cue, cfg.get("volume"), dict(values)))
        if cfg.get("browser") or tvs:
            now = time.time()
            self._live = [x for x in self._live if now - x["at"] < LIVE_SECONDS]
            self._live.append({"key": uuid.uuid4().hex[:10], "at": now, "ref": ref, "cue": dict(cue), "values": dict(values),
                               "browser": bool(cfg.get("browser")), "tvs": tvs})
            if boards := self.p.objects.get("boards"):
                boards.notify()  # the display pages ask again at once

    def live_cues(self, refs: set[str], tv: str | None, sound_url: Callable[[str], str]) -> list[dict[str, Any]]:
        """The event sounds a display page showing these things should play now (each once, by key)."""
        out = []
        now = time.time()
        for x in self._live:
            if now - x["at"] >= LIVE_SECONDS or (x["ref"] not in refs and not (x["ref"] == "*" and "*" in refs)) \
                    or not (x["browser"] or (tv and tv in x["tvs"])):
                continue
            cue = x["cue"]
            if cue.get("mode") == "sound" and self.manager.sound_path(cue.get("sound")):
                out.append({"key": x["key"], "at": int(x["at"] * 1000), "mode": "sound", "url": sound_url(cue["sound"])})
            elif cue.get("mode") == "tts" and cue.get("text"):
                out.append({"key": x["key"], "at": int(x["at"] * 1000), "mode": "tts", "text": fill(cue["text"], dict(x["values"]))})
        return out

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


