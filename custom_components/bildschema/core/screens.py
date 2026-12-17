"""Screens: when they are turned on with the display page and put back (the planning), and the steps for
doing it – the same in Home Assistant and the standalone version:

* Smart TVs (LG webOS, Android TV / Google TV / Fire TV, Samsung Tizen). Before switching, the TV's input
  and volume are noted; when the routine is over the browser is closed and both are put back. A TV that was
  already on is left on. How a single command reaches the TV is the platform's `TvLink` (`_tv_link`):
  Home Assistant's services, or the libraries directly (standalone).
* Raspberry Pi (or any Linux computer with Chromium): over SSH, optionally turning the TV on/off with HDMI-CEC.
"""

from __future__ import annotations

import asyncio
import importlib
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

from .clock import callback, dt_util
from .const import PAGE_TYPES, PI_LIKE, TV_TYPES
from .errors import BildschemaError, error
from .i18n import tr
from .platform import Platform
from .remote_cmds import CEC_OFF, CEC_ON, CLOSE_BROWSER, SCREEN_OFF, SCREEN_ON, SHELL_ENV, _browser_cmd

_LOGGER = logging.getLogger(__name__)


def showing_of(p):
    """What every screen shows (`showing.of`; imported here when needed – showing imports this module's neighbours)."""
    from .showing import of  # noqa: PLC0415
    return of(p)


PLAN_EVERY = timedelta(seconds=20)
PLAN_AHEAD = timedelta(seconds=90)
TV_WAIT_SECONDS = 60
PAGE_ALIVE_SECONDS = 60
FS_WATCH_TRIES = 3  # OK presses in a row (half an hour) to get the page back into full screen  # the page reports at least every ~20 s
SSH_KEY_FILE = ".storage/bildschema_ssh_key"
SSH_TIMEOUT = 25
INPUT_WORDS = ("hdmi", "av ", "component", "komponent", "antenn", "antenna", "live tv", "tv-")
BROWSER_WORDS = ("browser", "webbläsare", "internet", "chrome", "silk", "firefox", "tv bro", "webview")
WEBOS_WAKE_HINT = "Tv:n startade inte. Slå på \"Quick Start+\" och \"Slå på via Wi-Fi\" i tv:ns inställningar, eller fyll i MAC-adressen."


def show_before(routine: dict[str, Any], screen_id: str | None) -> timedelta:
    """How long before its start a routine is shown on a screen (the routine's setting per screen; none = not)."""
    minutes = (routine.get("show_before") or {}).get(screen_id or "") or 0
    return timedelta(minutes=float(minutes))


def _is_input(source: str | None) -> bool:
    """The TV shows an external input (HDMI, AV …), i.e. not an app such as the web browser."""
    low = (source or "").lower()
    return any(word in low for word in INPUT_WORDS)


def _is_browser(source: str | None) -> bool:
    low = (source or "").lower()
    return any(word in low for word in BROWSER_WORDS)


def _pick_source(sources: list[str], wanted: str | None) -> str | None:
    """The chosen input, or HDMI 1 by default; "" means "don't change input"."""
    if wanted == "":
        return None
    if wanted and wanted in sources:
        return wanted
    for source in sources:
        if source.replace(" ", "").lower() in ("hdmi1", "hdmi-1"):
            return source
    return next((s for s in sources if "hdmi" in s.lower()), None)


class TvLink:
    """How the TV steps reach one TV. Made by the platform (`ScreenControl._tv_link`) for each step.
    Methods that the TV can't do simply do nothing; errors are raised as they come."""

    # Shown when the TV doesn't start (webOS has its own text).
    wake_hint = "Tv:n startade inte. Kontrollera att den går att slå på från Home Assistant, eller fyll i MAC-adressen."

    async def state(self) -> dict[str, Any]:
        """{"on", "source", "sources", "app_id", "volume" (0–1), "muted"} – unknown ones None."""
        raise NotImplementedError

    async def wake(self) -> None:
        """Wake-on-LAN and/or the TV's own "on"."""

    async def set_volume(self, level: float) -> None:
        """0–1, where the TV can be set exactly."""

    async def set_muted(self, muted: bool) -> None:
        """Where the TV can."""

    async def open_url(self, url: str, attempt: int) -> None:
        """Opens the page in the TV's browser (attempt: 0, 1 … – webOS tries again a few times)."""
        raise NotImplementedError

    def can_press_ok(self) -> bool:
        return True

    async def press_ok(self, attempt: int) -> None:
        """The remote's OK (browsers only go full screen after a key)."""

    async def close_browser(self, snap: dict[str, Any] | None) -> None:
        """Closes the browser again."""

    async def return_to_app(self, snap: dict[str, Any]) -> None:
        """Android: back to the app that was showing before."""

    async def select_source(self, source: str) -> None:
        """Where the TV has inputs."""

    async def turn_off(self) -> None:
        raise NotImplementedError


class ScreenControl:
    """Turns screens on (with the display page) and off, on schedule or when testing."""

    def __init__(self, platform: Platform, manager) -> None:
        self.p = platform
        self.manager = manager
        self._timers: dict[str, Callable[[], None]] = {}
        self._fired: dict[str, datetime] = {}
        self._unsub: list[Callable[[], None]] = []
        self.last: dict[str, dict[str, Any]] = {}  # screen id -> {"at", "ok", "text"}
        self.seen: dict[str, dict[str, Any]] = {}  # screen id -> what the page there last reported
        self._ssh_key = None
        self._fs_watch: dict[str, list[float]] = {}  # screen id -> times OK was pressed to get full screen back
        self.public_key: str | None = None  # for Raspberry Pi screens over SSH
        # How each TV was before Bildschema switched it (input, volume, on/off), until it is put back.
        # Kept on disk so a restart of HA in the middle of a routine still restores it.
        self._store = platform.store("bildschema.screen_state", 1)
        self.snap: dict[str, dict[str, Any]] = {}
        self.pi_on: dict[str, bool] = {}
        self._idle_on: set[str] = set()  # screens kept on for their boards "when no routine is running"  # Raspberry Pi screens: did Bildschema last open the page (True) or close it (False)?
        self._listeners: list[Callable[[], None]] = []
        # One step at a time per screen: what it is doing now and what it is to do next (screen id ->
        # (screen, action, futures)); a worker per screen takes them in order.
        self._doing: dict[str, tuple[dict[str, Any], str, list[asyncio.Future]]] = {}
        self._next: dict[str, tuple[dict[str, Any], str, list[asyncio.Future]]] = {}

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

    def page_report(self, screen_id: str) -> None:
        """The page on a TV reported in. If Bildschema opened it there and it has dropped out of full screen
        (e.g. the page reloaded itself, or the browser left full screen), press OK so it goes back –
        at most once a minute and three times in a row, and only while the TV shows the browser."""
        seen = self.seen.get(screen_id) or {}
        if seen.get("fullscreen"):
            self._fs_watch.pop(screen_id, None)
            return
        screen = next((s for s in self._screens() if s["id"] == screen_id), None)
        if (not screen or screen.get("type") not in TV_TYPES or not screen.get("entity") or screen_id not in self.snap
                or not screen.get("press_ok", True)):
            return
        now = time.time()
        tries = [t for t in self._fs_watch.get(screen_id, []) if now - t < 1800]
        if len(tries) >= FS_WATCH_TRIES or (tries and now - tries[-1] < 60):
            return
        self._fs_watch[screen_id] = [*tries, now]
        self.p.create_task(self._quiet(self._fs_press(screen)))

    async def _fs_press(self, screen: dict[str, Any]) -> None:
        link = self._tv_link(screen, screen["entity"])
        st = await link.state()
        if not st.get("on") or _is_input(st.get("source")):
            return  # off, or showing an HDMI input: the page isn't in front
        if screen["type"] == "webos" and not (_is_browser(st.get("source")) or _is_browser(st.get("app_id"))):
            return  # another app is in front (Netflix …)
        if link.can_press_ok():
            _LOGGER.debug("Bildschema: the page on %s left full screen – pressing OK", screen["id"])
            await link.press_ok(0)

    def page_alive(self, screen_id: str) -> bool:
        """Bildschema opened the page on this screen and the page has reported in the last minute."""
        seen = self.seen.get(screen_id)
        return screen_id in self.snap and bool(seen) and time.time() - seen.get("at", 0) < PAGE_ALIVE_SECONDS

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
        """Timers to turn each screen on and put it back, from when `showing` says it is needed."""
        screens = [sc for sc in self._screens() if sc.get("type") not in PAGE_TYPES]
        showing = showing_of(self.p)
        if not screens or not showing:
            return
        await self.manager._async_display_events()  # noqa: SLF001
        now = dt_util.utcnow()
        for key, when in list(self._fired.items()):
            if now - when > timedelta(days=1):
                del self._fired[key]
        for screen in screens:
            windows = [w for w in showing.windows(screen, PLAN_AHEAD) if w[2] != "show"]  # ("show now" turns it on itself)
            if any(why.startswith("idle|") for _, _, why in windows):
                self._idle_on.add(screen["id"])
            elif screen["id"] in self._idle_on:
                # It was kept on for its board, and no longer is: put it back unless something else needs it.
                self._idle_on.discard(screen["id"])
                if self.is_showing(screen, strict=True) and not self._needed_soon(screen):
                    self.p.create_task(self._safe(screen, "end"))
            for on, off, why in windows:
                run = f"{screen['id']}|{why}"
                if on <= now + PLAN_AHEAD and now < off:
                    self._schedule(f"{run}|on", max(on, now), screen["id"], "on")
                # At the end: TVs are always put back (input, volume, browser closed); turning off a Pi is a setting.
                if why.startswith("r|") and not (screen.get("turn_off") or screen.get("type") in TV_TYPES):
                    continue
                if now - timedelta(seconds=30) <= off <= now + PLAN_AHEAD:
                    self._schedule(f"{run}|off", max(off, now), screen["id"], "end")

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

    def _needed_soon(self, screen: dict[str, Any]) -> bool:
        """Something for this screen is on, or starts within its wake-up time + 5 min ("show now" included)."""
        showing = showing_of(self.p)
        return bool(showing) and showing.needed(screen)

    # ---------------------------------------------------------------- the queue: one thing at a time per screen
    def request(self, screen: dict[str, Any], action: str) -> asyncio.Future:
        """Everything that switches a screen asks here: "on" (show the page), "end" (put back), "off" (turn off).
        One worker per screen does them one at a time, so two things never steer the same TV at once. What is
        waiting is replaced by a newer wish (the latest one wins); a wish equal to what is being done or waiting is
        not done twice. The future gives (ok, text) when it is done (or replaced)."""
        sid = screen["id"]
        fut: asyncio.Future = asyncio.get_running_loop().create_future()
        doing, waiting = self._doing.get(sid), self._next.get(sid)
        if waiting and waiting[1] == action:
            waiting[2].append(fut)
            self._next[sid] = (screen, action, waiting[2])
        elif not waiting and doing and doing[1] == action:
            doing[2].append(fut)
        else:
            if waiting:
                for f in waiting[2]:
                    if not f.done():
                        f.set_result((True, self._t("Ersatt av en nyare begäran")))
            self._next[sid] = (screen, action, [fut])
            if not doing:
                self._doing[sid] = (screen, "", [])  # (taken by the worker at once)
                self.p.create_task(self._work(sid))
        self._changed()
        return fut

    async def _work(self, sid: str) -> None:
        try:
            while sid in self._next:
                screen, action, futs = self._doing[sid] = self._next.pop(sid)
                self._changed()
                try:
                    text, ok = await self.async_run(screen, action), True
                except Exception as err:  # noqa: BLE001
                    _LOGGER.warning("Bildschema: screen %s (%s) failed: %s", screen.get("name"), action, err)
                    text, ok = str(err), False
                self.last[sid] = {"at": dt_util.utcnow().isoformat(), "ok": ok, "text": text}
                for f in futs:
                    if not f.done():
                        f.set_result((ok, text))
        finally:
            self._doing.pop(sid, None)
            self._changed()

    def doing(self, screen_id: str) -> str | None:
        """What the screen is doing now ("on"/"end"/"off"), if anything."""
        x = self._doing.get(screen_id)
        return (x[1] or (self._next.get(screen_id) or (None, None))[1]) if x else None

    async def async_do(self, screen: dict[str, Any], action: str) -> str:
        """Do it in turn and wait: the text for the panel (errors are raised). "test" only asks, at once."""
        if action == "test":
            return await self.async_run(screen, action)
        ok, text = await self.request(screen, action)
        if not ok:
            raise error(text)
        return text

    async def _safe(self, screen: dict[str, Any], action: str) -> None:
        """In turn, without waiting for errors (they are in `last`, shown in the panel)."""
        await self.request(screen, action)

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

    def _t(self, text: str, **kw: Any) -> str:
        return tr(self.p.language, text, **kw)

    async def async_run(self, screen: dict[str, Any], action: str) -> str:
        """action: "on", "end" (routine over: put back, turn off if set), "off" (turn off now), "test".
        Returns a short text for the panel."""
        if screen.get("type") in PAGE_TYPES:
            return self._t("Bara en sida – inget att slå på eller av")
        if screen.get("type") in TV_TYPES:
            return await self._tv(screen, action)
        if screen.get("type") == "pi":
            if action == "end":
                action = "off" if screen.get("turn_off") else "skip"
                if action == "skip":
                    return self._t("Lämnad på")
            return await self._pi(screen, action)
        raise error("Unknown screen type")

    # ---------------------------------------------------------------- smart TVs
    def _tv_link(self, screen: dict[str, Any], entity: str) -> TvLink:
        """How to reach this TV. Provided by the platform."""
        raise NotImplementedError

    async def _quiet(self, coro: Any) -> Any:
        """A step that may fail without stopping the rest (e.g. volume on a TV without it)."""
        try:
            return await coro
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Bildschema: TV step failed: %s", err)
            return None

    async def _tv(self, screen: dict[str, Any], action: str) -> str:
        entity = screen.get("entity")
        if not entity:
            raise error(self._t("Välj tv:n först"))
        if action in ("off", "end"):
            return await self._tv_end(screen, entity, power_off=bool(screen.get("turn_off")), force=action == "off")
        link = self._tv_link(screen, entity)
        st = await link.state()
        if action == "test":
            return self._t("Påslagen") if st.get("on") else self._t("Avstängd")

        was_on = bool(st.get("on"))
        if was_on and self.page_alive(screen["id"]):
            # The page is already open there (e.g. one routine or board after another): leave it be. Opening it
            # again would reload it, and the OK press could take it out of full screen.
            return self._t("Visar redan sidan")
        if not was_on:
            await self._tv_wake(screen, link)
        if screen["id"] not in self.snap:
            # Note how the TV was, once per run (routines right after each other keep the first note).
            st = await link.state()
            self.snap[screen["id"]] = {
                "was_on": was_on,
                "source": st.get("source"),
                "app_id": st.get("app_id"),
                "volume": st.get("volume"),
                "muted": st.get("muted"),
                "at": dt_util.utcnow().isoformat(),
            }
            self._save_snap()
        if screen.get("volume") is not None:
            await self._quiet(link.set_volume(max(0.0, min(1.0, float(screen["volume"]) / 100))))
            if (await link.state()).get("muted"):
                await self._quiet(link.set_muted(False))

        url = self.display_url(screen["id"])
        kind = screen["type"]
        if kind == "webos":
            return await self._webos_open(screen, link, url)
        await link.open_url(url, 0)
        if kind == "android":
            await asyncio.sleep(8)
            app = (await link.state()).get("app_id")
            if screen["id"] in self.snap and app and app != self.snap[screen["id"]].get("app_id"):
                self.snap[screen["id"]]["browser_app"] = app  # to close it again afterwards
                self._save_snap()
            if screen.get("press_ok", True):
                await asyncio.sleep(3)
                await self._quiet(link.press_ok(0))
            return self._t("Sidan öppnad: {url}", url=url) + (f" ({app})" if app else "")
        # Samsung: the browser may show its start page, which then has to be the display page.
        if screen.get("press_ok", True) and link.can_press_ok():
            await asyncio.sleep(10)
            await self._quiet(link.press_ok(0))
        return self._t("Webbläsaren öppnad (den visar sin startsida, som ska vara {url})", url=url)

    async def _tv_wake(self, screen: dict[str, Any], link: TvLink) -> None:
        await link.wake()
        for _ in range(TV_WAIT_SECONDS // 2):
            if (await link.state()).get("on"):
                break
            await asyncio.sleep(2)
        else:
            raise error(self._t(WEBOS_WAKE_HINT if screen["type"] == "webos" else link.wake_hint))
        # TVs report "on" before they accept commands; wait until the inputs/apps are known, and a little more.
        for _ in range(15):
            st = await link.state()
            if st.get("sources") or st.get("app_id"):
                break
            await asyncio.sleep(1)
        await asyncio.sleep(5)

    async def _webos_open(self, screen: dict[str, Any], link: TvLink, url: str) -> str:
        # Open the TV's own web browser with the page. Tried a few times, because a TV that has
        # just woken often ignores the first launch and stays on the last HDMI input ("No signal").
        last_err: Exception | None = None
        source = ""
        for attempt in range(4):
            try:
                await link.open_url(url, attempt)
                last_err = None
            except Exception as err:  # noqa: BLE001
                last_err = err
                _LOGGER.debug("webOS launch attempt %s failed: %s", attempt + 1, err)
            await asyncio.sleep(6)
            source = str((await link.state()).get("source") or "")
            if last_err is None and not _is_input(source):
                if screen.get("press_ok", True):
                    self.p.create_task(self._webos_press_ok(link, screen["id"]))
                return self._t("Sidan öppnad: {url}", url=url) + (f" ({source})" if source else "")
        if last_err is not None:
            raise error(self._t("Tv:n öppnade inte webbläsaren: {err}", err=last_err))
        raise error(self._t("Tv:n står kvar på {source}. Öppna webbläsaren på tv:n en gång för hand och försök igen.", source=source or "?"))

    async def _webos_press_ok(self, link: TvLink, screen_id: str) -> None:
        """Browsers only allow full screen after a button press: press OK on the "remote" once the
        page has loaded. The page turns that key into full screen (hides the browser's bar).
        If the page reports that no key arrived, try again (also with the input method's Enter)."""
        await asyncio.sleep(5)
        for attempt in range(3):
            before = time.time()
            await self._quiet(link.press_ok(attempt))
            # The page reports every ~20 s (and at once after a key); wait for a fresh report.
            for _ in range(25):
                await asyncio.sleep(1)
                seen = self.seen.get(screen_id)
                if seen and seen.get("at", 0) > before and (seen.get("fullscreen") or seen.get("fs_tried") not in ("0", "")):
                    return
            _LOGGER.debug("Bildschema: OK did not reach the page on screen %s (attempt %s)", screen_id, attempt + 1)

    async def _tv_end(self, screen: dict[str, Any], entity: str, power_off: bool, force: bool) -> str:
        """Close the browser, put input and volume back, and turn off (unless it was on before)."""
        if boards := self.p.objects.get("boards"):
            await boards.async_stop_showing(f"screen:{screen['id']}")
        snap = self.snap.pop(screen["id"], None)
        self._save_snap()
        link = self._tv_link(screen, entity)
        if not (await link.state()).get("on"):
            return self._t("Avstängd")
        kind = screen["type"]
        await self._quiet(link.close_browser(snap))

        # Input: as before the routine (or the one chosen in the settings).
        wanted = screen.get("off_source")
        sources = list((await link.state()).get("sources") or [])
        target: str | None = None
        if wanted == "":
            target = None  # "don't change"
        elif wanted and wanted != "auto":
            target = wanted
        elif snap and snap.get("source") and not _is_browser(snap["source"]):
            target = snap["source"]
        elif kind == "webos":
            target = _pick_source(sources, None)  # unknown: HDMI 1, so the TV starts there next time
        if kind == "android" and wanted != "" and snap and snap.get("app_id") and not _is_browser(snap["app_id"]) and snap["app_id"] != snap.get("browser_app"):
            # Android: go back to the app that was showing (the TV app returns to its last input).
            await self._quiet(link.return_to_app(snap))
            await asyncio.sleep(3)
        elif target and (not sources or target in sources):
            await self._quiet(link.select_source(target))
            await asyncio.sleep(3)  # let the TV switch before it turns off, so it remembers the input

        # Volume and mute as before.
        if snap and screen.get("volume") is not None:
            if snap.get("volume") is not None:
                await self._quiet(link.set_volume(snap["volume"]))
            if snap.get("muted"):
                await self._quiet(link.set_muted(True))

        # Off at the end only if it was off before the routine; the button "Turn off" always turns it off.
        if force or (power_off and not (snap and snap.get("was_on"))):
            await link.turn_off()
            return self._t("Avstängd")
        return self._t("Återställd (tv:n var på innan)") if snap and snap.get("was_on") else self._t("Återställd")

    # ---------------------------------------------------------------- Raspberry Pi over SSH
    async def _pi(self, screen: dict[str, Any], action: str) -> str:
        if action == "off" and (boards := self.p.objects.get("boards")):
            await boards.async_stop_showing(f"screen:{screen['id']}")
        if action == "on":
            cmd = SHELL_ENV + (CEC_ON if screen.get("cec") else "") + (SCREEN_ON if screen.get("screen_power", True) else "")
            cmd += _browser_cmd(self.display_url())
        elif action == "off":
            cmd = SHELL_ENV + CLOSE_BROWSER + (SCREEN_OFF if screen.get("screen_power", True) else "") + (CEC_OFF if screen.get("cec") else "") + "exit 0"
        else:  # test the connection
            cmd = 'echo "$(hostname) · $(command -v chromium-browser || command -v chromium || echo no-chromium)"'
        result = await self._ssh(screen, cmd)
        if action == "test":
            return result
        self.pi_on[screen["id"]] = action == "on"
        self._changed()
        return self._t("Sidan öppnad: {url}", url=self.display_url()) if action == "on" else self._t("Avstängd")

    SSH_KEY_COMMENT = "bildschema"

    async def _asyncssh(self):
        """The asyncssh module (Home Assistant installs it first)."""
        return await self.p.run(importlib.import_module, "asyncssh")

    async def async_public_key(self) -> str:
        """Bildschema's own SSH key (made on first use). Its public half goes in the Pi's authorized_keys."""
        if self.public_key:
            return self.public_key
        ssh = await self._asyncssh()
        path = Path(self.p.path(SSH_KEY_FILE))
        comment = self.SSH_KEY_COMMENT

        def load_or_make():
            if path.exists():
                key = ssh.import_private_key(path.read_bytes())
            else:
                key = ssh.generate_private_key("ssh-ed25519", comment=comment)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(key.export_private_key())
                path.chmod(0o600)
            return key, key.export_public_key().decode().strip()

        self._ssh_key, self.public_key = await self.p.run(load_or_make)
        return self.public_key

    async def _ssh(self, screen: dict[str, Any], command: str) -> str:
        ssh = await self._asyncssh()
        if not screen.get("host") or not screen.get("username"):
            raise error(self._t("Fyll i adress och användarnamn"))
        kwargs: dict[str, Any] = {
            "host": screen["host"],
            "port": int(screen.get("port") or 22),
            "username": screen["username"],
            "known_hosts": None,
        }
        if screen.get("auth") == "password":
            kwargs["password"] = screen.get("password") or ""
            kwargs["client_keys"] = None
        else:
            await self.async_public_key()
            kwargs["client_keys"] = [self._ssh_key]
            kwargs["agent_path"] = None

        async def run() -> str:
            async with ssh.connect(**kwargs) as conn:
                res = await conn.run(command, check=False)
                if res.exit_status not in (0, None):
                    raise error(f"{(res.stderr or res.stdout or '').strip() or 'exit ' + str(res.exit_status)}")
                return (res.stdout or "").strip()

        try:
            return await asyncio.wait_for(run(), SSH_TIMEOUT)
        except asyncio.TimeoutError as err:
            raise error(self._t("Ingen kontakt med {host} via SSH", host=screen["host"])) from err
        except BildschemaError:
            raise
        except Exception as err:  # noqa: BLE001 – asyncssh/OS errors, shown in the panel
            raise error(f"SSH: {err}") from err
