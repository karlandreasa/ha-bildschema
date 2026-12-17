"""Sound cues on speakers at the right moments of a routine – the planning. Playing them on the
speakers is done by the platform's subclass (`_deliver`)."""

from __future__ import annotations

import asyncio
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
LIVE_MARGIN_MS = 400                 # a sound played now on display pages: time for the pages to get it


def _now() -> float:
    """Now in epoch seconds by the same clock as the display pages (`now` in their state)."""
    return dt_util.utcnow().timestamp()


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
                    # Started early by the slowest speaker's delay; each one waits for its own (see async_play).
                    early = timedelta(milliseconds=max(self.delay(x) for x in players))
                    self._timers[key] = self.p.at(max(item["at"] - early, now), self._fire_cb(key, {**item, "players": players}))

    def _fire_cb(self, key: str, item: dict[str, Any]):
        @callback
        def _fire(_now: datetime) -> None:
            self._timers.pop(key, None)
            self._fired[key] = dt_util.utcnow()
            self.p.create_task(self.async_play(item["players"], item["cue"], item["volume"], dict(item["values"]), at=item["at"].timestamp()))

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
        pages = bool(cfg.get("browser") or tvs)
        at = self.live_at([*players, *extra], pages)
        if players or extra:
            self.p.create_task(self.async_play([*players, *extra], cue, cfg.get("volume"), dict(values), at=at))
        if pages:
            self.add_live(ref, cue, values, at, browser=bool(cfg.get("browser")), tvs=tvs)

    def add_live(self, ref: str, cue: dict[str, Any], values: dict[str, Any], at: float, browser: bool, tvs: list[str],
                  delays: dict[str, int] | None = None) -> None:
        now = time.time()
        self._live = [x for x in self._live if now - x["at"] < LIVE_SECONDS]
        self._live.append({"key": uuid.uuid4().hex[:10], "at": now, "play": at, "ref": ref, "cue": dict(cue), "values": dict(values),
                           "browser": browser, "tvs": tvs, "delays": delays})
        if boards := self.p.objects.get("boards"):
            boards.notify()  # the display pages ask again at once

    # ---------------------------------------------------------------- sound sync
    def delay(self, player: str) -> int:
        """How late a speaker is (ms, Settings → Sound): its sounds are started that much earlier."""
        return int((self.manager.settings.get("sound_delays") or {}).get(player) or 0)

    def page_delay(self, screen_id: str | None) -> int:
        """How late the display page on this screen plays a sound (ms; the TV's browser)."""
        sc = next((s for s in self.manager.settings.get("screens") or [] if screen_id and s.get("id") == screen_id), None)
        return int((sc or {}).get("sound_delay") or 0)

    def live_at(self, players: list[str], pages: bool, page_delays: list[int] | None = None) -> float:
        """When a sound played now is heard everywhere at once: after the slowest receiver's delay (and, with display
        pages, the time they need to get it)."""
        if pages and page_delays is None:
            page_delays = [self.page_delay(s.get("id")) for s in self.manager.settings.get("screens") or [] if s.get("enabled", True) is not False]
        slowest = max([0, *(self.delay(x) for x in players), *((page_delays or []) if pages else [])])
        return _now() + (slowest + (LIVE_MARGIN_MS if pages else 0)) / 1000

    async def async_play_now(self, players: list[str], cue: dict[str, Any], pages: bool) -> None:
        """A sound now on these speakers and (pages) on every display page – heard everywhere at once."""
        at = self.live_at(players, pages)
        if pages:
            self.add_live("*", cue, {}, at, browser=True, tvs=[])
        if players:
            await self._async_play(players, cue, None, {}, raise_errors=True, at=at)

    async def async_sync_test(self, players: list[str], delays: dict[str, int], screen_delays: dict[str, int]) -> None:
        """Settings → Sound sync: a tick on these speakers and on every display page at once, with the delays being
        tried (not yet saved)."""
        cue = {"mode": "sound", "sound": "builtin:tick"}
        delays = {k: int(v) for k, v in delays.items()}
        at = _now() + (max([0, *delays.values(), *screen_delays.values()]) + LIVE_MARGIN_MS) / 1000
        self.add_live("*", cue, {}, at, browser=True, tvs=[], delays={k: int(v) for k, v in screen_delays.items()})
        if players:
            await self._async_play(players, cue, None, {}, raise_errors=True, at=at, delays=delays)

    def live_cues(self, refs: set[str], tv: str | None, sound_url: Callable[[str], str], screen_id: str | None = None) -> list[dict[str, Any]]:
        """The event sounds a display page showing these things should play now (each once, by key): "play" = when
        it is to be heard (ms), "delay" = how much earlier this page starts it."""
        out = []
        now = time.time()
        for x in self._live:
            if now - x["at"] >= LIVE_SECONDS or (x["ref"] not in refs and not (x["ref"] == "*" and "*" in refs)) \
                    or not (x["browser"] or (tv and tv in x["tvs"])):
                continue
            cue = x["cue"]
            delays = x.get("delays")
            when = {"key": x["key"], "at": int(x["at"] * 1000), "play": int(x.get("play", x["at"]) * 1000),
                    "delay": int(delays.get(screen_id) or 0) if delays is not None else self.page_delay(screen_id)}
            if cue.get("mode") == "sound" and self.manager.sound_path(cue.get("sound")):
                out.append({**when, "mode": "sound", "url": sound_url(cue["sound"])})
            elif cue.get("mode") == "tts" and cue.get("text"):
                out.append({**when, "mode": "tts", "text": fill(cue["text"], dict(x["values"]))})
        return out

    def _extra_players(self, item: dict[str, Any]) -> list[str]:
        """More places for a cue besides its speakers (the standalone version: this computer's own sound output,
        for the cues the display page would play). None in Home Assistant."""
        return []

    # ---------------------------------------------------------------- playing
    async def async_play(self, players: list[str], cue: dict[str, Any], volume: float | None, values: dict[str, Any],
                         at: float | None = None) -> None:
        """Play one cue on the chosen speakers (to be heard at `at`, epoch seconds – each speaker started its delay
        earlier; None = now). Errors are logged, never raised."""
        try:
            await self._async_play(players, cue, volume, values, raise_errors=False, at=at)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Bildschema: could not play a sound")

    async def _async_play(self, players: list[str], cue: dict[str, Any], volume: float | None, values: dict[str, Any], raise_errors: bool,
                          at: float | None = None, delays: dict[str, int] | None = None) -> None:
        screens = self.p.objects.get("screens")
        if screens and not raise_errors:
            # A TV that shows the display page would open its media player on top of the page;
            # the page on that TV plays the sound itself instead (see the display state).
            players = [p for p in players if not screens.showing_on(p)]
        # TVs never get a sound through their media player: off, it would be turned on; on with something else,
        # that would be interrupted. Where the display page is shown on it, the page plays the sound.
        tvs = {s.get("entity") for s in self.manager.settings.get("screens") or [] if s.get("entity")}
        tvs |= {x["id"] for x in (getattr(self.p, "speakers", None) or (lambda: []))() if not x.get("speaker", True)}
        players = [p for p in players if p not in tvs]
        if not players:
            return
        if at is None:
            at = _now() + max(self.delay(x) for x in players) / 1000
        # Speakers with the same delay start together; the slower ones first.
        groups: dict[int, list[str]] = {}
        for x in players:
            groups.setdefault(delays.get(x, 0) if delays is not None else self.delay(x), []).append(x)

        async def group(delay: int, members: list[str]) -> None:
            wait = at - delay / 1000 - _now()
            if wait > 0:
                await asyncio.sleep(wait)
            await self._deliver(members, cue, volume, values, raise_errors)

        results = await asyncio.gather(*(group(d, m) for d, m in groups.items()), return_exceptions=True)
        for res in results:
            if isinstance(res, BaseException):
                if raise_errors:
                    raise res
                _LOGGER.error("Bildschema: could not play a sound: %s", res)

    async def _deliver(self, players: list[str], cue: dict[str, Any], volume: float | None, values: dict[str, Any], raise_errors: bool) -> None:
        """Plays the cue (a sound or spoken text) on the speakers. Provided by the platform."""
        raise NotImplementedError

    async def async_test(self, players: list[str], cue: dict[str, Any], volume: float | None, routine_name: str) -> None:
        values = {"step": "Frukost" if is_swedish(self.p.language) else "Breakfast", "next": "Borsta tänderna" if is_swedish(self.p.language) else "Brush teeth",
                  "routine": routine_name, "seconds": int(cue.get("seconds") or 10)}
        await self._async_play(players, cue, volume, values, raise_errors=True)


