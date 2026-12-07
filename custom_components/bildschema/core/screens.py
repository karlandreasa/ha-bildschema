"""Screens: when they are turned on with the display page and put back – the planning. Talking to the
screens themselves (TVs, Raspberry Pi) is done by the platform's subclass (`async_run`)."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Callable
from urllib.parse import quote

from .clock import callback, dt_util
from .errors import error
from .i18n import tr
from .platform import Platform

_LOGGER = logging.getLogger(__name__)

PLAN_EVERY = timedelta(seconds=20)
PLAN_AHEAD = timedelta(seconds=90)
TV_TYPES = ("webos", "android", "samsung")
# Screens that are a computer showing the page itself: a Raspberry Pi over SSH, or this computer (standalone).
PI_LIKE = ("pi", "local")


class ScreenControl:
    """Turns screens on (with the display page) and off, on schedule or when testing."""

    def __init__(self, platform: Platform, manager) -> None:
        self.p = platform
        self.manager = manager
        self._timers: dict[str, Callable[[], None]] = {}
        self._fired: dict[str, datetime] = {}
        self._unsub: list[Callable[[], None]] = []
        self.last: dict[str, dict[str, Any]] = {}  # screen id -> {"at", "ok", "text"}
        self.seen: dict[str, dict[str, Any]] = {}
        self.public_key: str | None = None  # for Raspberry Pi screens over SSH (set by the platform)  # screen id -> what the page there last reported
        # How each TV was before Bildschema switched it (input, volume, on/off), until it is put back.
        # Kept on disk so a restart of HA in the middle of a routine still restores it.
        self._store = platform.store("bildschema.screen_state", 1)
        self.snap: dict[str, dict[str, Any]] = {}
        self.pi_on: dict[str, bool] = {}
        self._idle_on: set[str] = set()  # screens kept on for their boards "when no routine is running"  # Raspberry Pi screens: did Bildschema last open the page (True) or close it (False)?
        self._listeners: list[Callable[[], None]] = []

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Called when a screen starts or stops showing the page (for the switch entities)."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def _changed(self) -> None:
        for listener in list(self._listeners):
            listener()

    def is_showing(self, screen: dict[str, Any], strict: bool = False) -> bool:
        """Does Bildschema have the page open on this screen? (A Pi after a restart: not known –
        counted as showing, so "stop" still puts it back, unless strict.)"""
        if screen.get("type") in PI_LIKE:
            known = self.pi_on.get(screen["id"])
            return known is True if strict else known is not False
        return screen["id"] in self.snap

    async def async_load(self) -> None:
        self.snap = (await self._store.async_load() or {}).get("snap", {})

    def _save_snap(self) -> None:
        self._store.async_delay_save(lambda: {"snap": self.snap}, 1)
        self._changed()

    def showing_on(self, entity: str) -> dict[str, Any] | None:
        """The screen (a TV) that shows the display page right now, if this media player is that TV."""
        for screen in self._screens():
            if screen.get("type") in TV_TYPES and screen.get("entity") == entity and screen["id"] in self.snap:
                return screen
        return None

    # ---------------------------------------------------------------- schedule
    @callback
    def start(self) -> None:
        self._unsub.append(self.p.every(PLAN_EVERY, self._plan))
        self._unsub.append(self.manager.async_add_listener(self._reset))
        if boards := self.p.objects.get("boards"):
            self._unsub.append(boards.async_add_listener(self._reset))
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
        self._cancel()
        self.p.create_task(self._plan())

    def _screens(self) -> list[dict[str, Any]]:
        return [s for s in self.manager.settings.get("screens") or [] if s.get("enabled", True)]

    def _wants(self, screen: dict[str, Any], routine: dict[str, Any]) -> bool:
        """The routine's own choice of screens, otherwise the default from the settings (None = all)."""
        chosen = routine.get("screens")
        if chosen is None:
            chosen = self.manager.settings.get("default_screens")
        return chosen is None or screen["id"] in chosen

    async def _plan(self, _now: datetime | None = None) -> None:
        screens = self._screens()
        if not screens:
            return
        events = await self.manager._async_display_events()  # noqa: SLF001
        instances = self.manager._instances(events)  # noqa: SLF001
        now = dt_util.utcnow()
        linger = timedelta(minutes=float(self.manager.settings.get("linger_minutes") or 0))
        for key, when in list(self._fired.items()):
            if now - when > timedelta(days=1):
                del self._fired[key]
        for screen in screens:
            before = timedelta(minutes=float(screen.get("minutes_before") or 0))
            for inst in instances:
                if not self._wants(screen, inst["routine"]):
                    continue
                run = f"{screen['id']}|{inst['routine']['id']}|{inst['start'].timestamp():.0f}"
                # On: from "minutes before" until the routine ends (so a manual start wakes it at once).
                on_at = inst["start"] - before
                if on_at <= now + PLAN_AHEAD and now < inst["end"]:
                    self._schedule(f"{run}|on", max(on_at, now), screen["id"], "on")
                # At the end: TVs are always put back (input, volume, browser closed); turning off is a setting.
                if screen.get("turn_off") or screen.get("type") in TV_TYPES:
                    off_at = inst["end"] + linger
                    if now - timedelta(seconds=30) <= off_at <= now + PLAN_AHEAD:
                        self._schedule(f"{run}|off", max(off_at, now), screen["id"], "end")
            # Boards shown on a schedule can turn the screen on too ("idle": kept on when no routine runs).
            windows = self._board_windows(screen["id"])
            idle = self._idle(screen["id"])
            if idle and windows:
                self._idle_on.add(screen["id"])
            elif screen["id"] in self._idle_on:
                # It was kept on for its boards, and no longer is: put it back unless something else needs it.
                self._idle_on.discard(screen["id"])
                if self.is_showing(screen, strict=True) and not self._needed_soon(screen):
                    self.p.create_task(self._safe(screen, "end"))
            for start, end in windows:
                run = f"{screen['id']}|{'idle' if idle else 'board'}|{start.timestamp():.0f}"
                on_at = start - before
                if on_at <= now + PLAN_AHEAD and now < end:
                    self._schedule(f"{run}|on", max(on_at, now), screen["id"], "on")
                if now - timedelta(seconds=30) <= end <= now + PLAN_AHEAD:
                    self._schedule(f"{run}|off", max(end, now), screen["id"], "end")

    @callback
    def _schedule(self, key: str, when: datetime, screen_id: str, action: str) -> None:
        if key in self._timers or key in self._fired:
            return

        @callback
        def _fire(_now: datetime) -> None:
            self._timers.pop(key, None)
            self._fired[key] = dt_util.utcnow()
            screen = next((s for s in self._screens() if s["id"] == screen_id), None)
            if not screen:
                return
            if action == "end" and self._needed_soon(screen):
                return
            if action == "on" and "|idle|" in key and self.is_showing(screen, strict=True):
                return  # already showing the page (a new day, or after a routine): leave it be
            self.p.create_task(self._safe(screen, action))

        self._timers[key] = self.p.at(when, _fire)

    async def async_after_stop(self) -> None:
        """A routine started by hand was stopped: put back the screens Bildschema switched on for it
        (and turn them off if they were off), unless something else needs them now."""
        await asyncio.sleep(1)
        for screen in self._screens():
            if (screen["id"] in self.snap or screen.get("type") in PI_LIKE) and not self._needed_soon(screen):
                if screen.get("type") in PI_LIKE and not screen.get("turn_off"):
                    continue
                await self._safe(screen, "end")

    def _board_windows(self, screen_id: str) -> list[tuple[datetime, datetime]]:
        boards = self.p.objects.get("boards")
        return boards.screen_windows(screen_id, timedelta(days=1)) if boards else []

    def _idle(self, screen_id: str) -> bool:
        boards = self.p.objects.get("boards")
        return bool(boards) and (boards.places.get(f"screen:{screen_id}") or {}).get("mode") == "idle"

    def _needed_soon(self, screen: dict[str, Any]) -> bool:
        """Another routine (or board time) for this screen is running or starts within its wake-up time + 5 min."""
        boards = self.p.objects.get("boards")
        if boards and f"screen:{screen['id']}" in boards.overrides:
            return True  # a board is shown here with "show now"
        now = dt_util.utcnow()
        before = timedelta(minutes=float(screen.get("minutes_before") or 0)) + timedelta(minutes=5)
        for start, end in self._board_windows(screen["id"]):
            if start - before <= now < end - timedelta(seconds=30):
                return True
        for inst in self.manager._instances(self.manager._events):  # noqa: SLF001
            if self._wants(screen, inst["routine"]) and inst["start"] - before <= now < inst["end"]:
                return True
        return False

    async def _safe(self, screen: dict[str, Any], action: str) -> None:
        try:
            text = await self.async_run(screen, action)
            self.last[screen["id"]] = {"at": dt_util.utcnow().isoformat(), "ok": True, "text": text}
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Bildschema: screen %s (%s) failed: %s", screen.get("name"), action, err)
            self.last[screen["id"]] = {"at": dt_util.utcnow().isoformat(), "ok": False, "text": str(err)}

    # ---------------------------------------------------------------- actions
    def display_url(self, screen_id: str | None = None) -> str:
        s = self.manager.settings
        host = self.p.local_host()
        if host and ":" in host:
            host = f"[{host}]"
        params = []
        if s.get("require_key"):
            params.append(f"k={quote(s['key'])}")
        if screen_id:
            # Tells the page which screen it is on (so a TV that is also a speaker plays the sounds itself).
            params.append(f"screen={quote(screen_id)}")
        key = f"?{'&'.join(params)}" if params else ""
        if s.get("http", True):
            return f"http://{host}:{s['port']}/{key}"
        # HTTPS only: the certificate is made for the DuckDNS name, so use that name when there is one.
        return f"https://{s.get('tls_domain') or host}:{s['https_port']}/{key}"

    async def async_public_key(self) -> str:
        """The public SSH key to put on Raspberry Pi screens. Provided by the platform."""
        raise NotImplementedError

    async def async_run(self, screen: dict[str, Any], action: str) -> str:
        """action: "on", "end" (routine over: put back, turn off if set), "off" (turn off now), "test".
        Returns a short text for the panel. Provided by the platform."""
        raise NotImplementedError
