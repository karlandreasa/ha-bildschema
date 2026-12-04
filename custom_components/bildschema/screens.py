"""Screens that are woken and given the display page when a routine is about to start.

* Smart TVs through their Home Assistant integration (+ Wake-on-LAN):
  - LG webOS ("LG webOS TV"),
  - Android TV / Google TV / Fire TV ("Android Debug Bridge" or "Android TV Remote"),
  - Samsung Tizen ("Samsung Smart TV"; the browser opens on its start page).
  Before switching, the TV's input and volume are noted; when the routine is over the browser
  is closed and both are put back. A TV that was already on is left on.
* Raspberry Pi (or any Linux computer with Chromium): over SSH, optionally turning
  the TV on/off with HDMI-CEC.
"""

from __future__ import annotations

import asyncio
import importlib
import logging
import re
import shlex
import socket
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote, urlparse

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_point_in_utc_time, async_track_time_interval
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.storage import Store
from homeassistant.requirements import async_process_requirements
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .i18n import tr

_LOGGER = logging.getLogger(__name__)

ASYNCSSH = "asyncssh>=2.14.0"
SSH_KEY_FILE = ".storage/bildschema_ssh_key"
PLAN_EVERY = timedelta(seconds=20)
PLAN_AHEAD = timedelta(seconds=90)
TV_WAIT_SECONDS = 60
WEBOS_BROWSER = "com.webos.app.browser"
TV_TYPES = ("webos", "android", "samsung")
SAMSUNG_BROWSER = "org.tizen.browser"
VOLUME_SET = 4  # MediaPlayerEntityFeature.VOLUME_SET
VOLUME_MUTE = 8
BROWSER_WORDS = ("browser", "webbläsare", "internet", "chrome", "silk", "firefox", "tv bro", "webview")
SSH_TIMEOUT = 25

# A separate Chromium profile; also how the kiosk browser is found again to close it.
# Written so the literal text "bildschema-chromium" never appears in the command itself,
# otherwise pkill would also match (and kill) the shell running the command.
PROFILE = '$HOME/.bildschema""-chromium'
SHELL_ENV = (
    'export DISPLAY="${DISPLAY:-:0}"; '
    'export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"; '
    'if [ -z "$WAYLAND_DISPLAY" ]; then for s in "$XDG_RUNTIME_DIR"/wayland-*; do case "$s" in *.lock) ;; *) [ -S "$s" ] && export WAYLAND_DISPLAY="$(basename "$s")";; esac; done; fi; '
)
CEC_ON = "(echo 'on 0' | cec-client -s -d 1 || cec-ctl --to 0 --image-view-on) >/dev/null 2>&1; "
CEC_OFF = "(echo 'standby 0' | cec-client -s -d 1 || cec-ctl --to 0 --standby) >/dev/null 2>&1; "
SCREEN_ON = (
    "(command -v wlr-randr >/dev/null && wlr-randr | grep -o '^[^ ]\\+' | while read o; do wlr-randr --output \"$o\" --on; done; "
    "xset dpms force on; xset s off; xset -dpms; vcgencmd display_power 1) >/dev/null 2>&1; "
)
SCREEN_OFF = (
    "(command -v wlr-randr >/dev/null && wlr-randr | grep -o '^[^ ]\\+' | while read o; do wlr-randr --output \"$o\" --off; done; "
    "xset dpms force off; vcgencmd display_power 0) >/dev/null 2>&1; "
)
CLOSE_BROWSER = "pkill -f -- '[b]ildschema[-]chromium' >/dev/null 2>&1; "


def _browser_cmd(url: str) -> str:
    flags = " ".join(
        [
            "--kiosk", "--noerrdialogs", "--disable-infobars", "--no-first-run", "--disable-session-crashed-bubble",
            "--disable-features=Translate", "--overscroll-history-navigation=0", "--password-store=basic",
            "--check-for-update-interval=31536000", "--autoplay-policy=no-user-gesture-required",
            f"--user-data-dir={PROFILE}",
        ]
    )
    return (
        'B="$(command -v chromium-browser || command -v chromium)"; '
        'if [ -z "$B" ]; then echo "chromium not found" >&2; exit 3; fi; '
        f"{CLOSE_BROWSER}sleep 1; "
        f'setsid nohup "$B" {flags} {shlex.quote(url)} >/dev/null 2>&1 < /dev/null & '
        "sleep 2; exit 0"
    )


def send_wol(mac: str) -> None:
    """Wake-on-LAN magic packet (broadcast)."""
    clean = re.sub(r"[^0-9A-Fa-f]", "", mac or "")
    if len(clean) != 12:
        raise HomeAssistantError(f"Invalid MAC address: {mac}")
    packet = bytes.fromhex("FF" * 6 + clean * 16)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for port in (9, 7):
            sock.sendto(packet, ("255.255.255.255", port))


def _is_input(source: str) -> bool:
    """The TV shows an external input (HDMI, AV …), i.e. not an app such as the web browser."""
    low = source.lower()
    return any(word in low for word in ("hdmi", "av ", "component", "komponent", "antenn", "antenna", "live tv", "tv-"))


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


class ScreenControl:
    """Turns screens on (with the display page) and off, on schedule or when testing."""

    def __init__(self, hass: HomeAssistant, manager) -> None:
        self.hass = hass
        self.manager = manager
        self._timers: dict[str, CALLBACK_TYPE] = {}
        self._fired: dict[str, datetime] = {}
        self._unsub: list[Callable[[], None]] = []
        self._ssh_key = None
        self.public_key: str | None = None
        self.last: dict[str, dict[str, Any]] = {}  # screen id -> {"at", "ok", "text"}
        self.seen: dict[str, dict[str, Any]] = {}  # screen id -> what the page there last reported
        # How each TV was before Bildschema switched it (input, volume, on/off), until it is put back.
        # Kept on disk so a restart of HA in the middle of a routine still restores it.
        self._store: Store = Store(hass, 1, "bildschema.screen_state")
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
        if screen.get("type") == "pi":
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
        self._unsub.append(async_track_time_interval(self.hass, self._plan, PLAN_EVERY))
        self._unsub.append(self.manager.async_add_listener(self._reset))
        if boards := self.hass.data.get(DOMAIN, {}).get("boards"):
            self._unsub.append(boards.async_add_listener(self._reset))
        self.hass.async_create_task(self._plan())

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
        self.hass.async_create_task(self._plan())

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
                    self.hass.async_create_task(self._safe(screen, "end"))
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
            self.hass.async_create_task(self._safe(screen, action))

        self._timers[key] = async_track_point_in_utc_time(self.hass, _fire, when)

    async def async_after_stop(self) -> None:
        """A routine started by hand was stopped: put back the screens Bildschema switched on for it
        (and turn them off if they were off), unless something else needs them now."""
        await asyncio.sleep(1)
        for screen in self._screens():
            if (screen["id"] in self.snap or screen.get("type") == "pi") and not self._needed_soon(screen):
                if screen.get("type") == "pi" and not screen.get("turn_off"):
                    continue
                await self._safe(screen, "end")

    def _board_windows(self, screen_id: str) -> list[tuple[datetime, datetime]]:
        boards = self.hass.data.get(DOMAIN, {}).get("boards")
        return boards.screen_windows(screen_id, timedelta(days=1)) if boards else []

    def _idle(self, screen_id: str) -> bool:
        boards = self.hass.data.get(DOMAIN, {}).get("boards")
        return bool(boards) and (boards.places.get(f"screen:{screen_id}") or {}).get("mode") == "idle"

    def _needed_soon(self, screen: dict[str, Any]) -> bool:
        """Another routine (or board time) for this screen is running or starts within its wake-up time + 5 min."""
        boards = self.hass.data.get(DOMAIN, {}).get("boards")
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
        try:
            host = urlparse(get_url(self.hass, allow_external=False, allow_cloud=False, prefer_external=False)).hostname
        except NoURLAvailableError as err:
            raise HomeAssistantError(tr(self.hass, "Home Assistant saknar intern adress (Inställningar → System → Nätverk)")) from err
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

    async def async_run(self, screen: dict[str, Any], action: str) -> str:
        """action: "on", "end" (routine over: put back, turn off if set), "off" (turn off now), "test"."""
        if screen.get("type") in TV_TYPES:
            return await self._tv(screen, action)
        if screen.get("type") == "pi":
            if action == "end":
                action = "off" if screen.get("turn_off") else "skip"
                if action == "skip":
                    return tr(self.hass, "Lämnad på")
            return await self._pi(screen, action)
        raise HomeAssistantError("Unknown screen type")

    # ---------------------------------------------------------------- smart TVs
    def _attr(self, entity: str, key: str) -> Any:
        state = self.hass.states.get(entity)
        return state.attributes.get(key) if state else None

    def _platform(self, entity: str) -> str | None:
        entry = er.async_get(self.hass).async_get(entity)
        return entry.platform if entry else None

    def _sibling(self, entity: str, domain: str) -> str | None:
        """Another entity of the same device, e.g. the TV's remote."""
        reg = er.async_get(self.hass)
        entry = reg.async_get(entity)
        if not entry or not entry.device_id:
            return None
        return next((e.entity_id for e in er.async_entries_for_device(reg, entry.device_id) if e.domain == domain and not e.disabled_by), None)

    async def _call(self, domain: str, service: str, data: dict[str, Any], quiet: bool = False) -> None:
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True)
        except Exception as err:  # noqa: BLE001
            if not quiet:
                raise
            _LOGGER.debug("Bildschema: %s.%s %s failed: %s", domain, service, data, err)

    async def _tv(self, screen: dict[str, Any], action: str) -> str:
        entity = screen.get("entity")
        if not entity:
            raise HomeAssistantError(tr(self.hass, "Välj tv:n först"))
        kind = screen["type"]
        if action in ("off", "end"):
            return await self._tv_end(screen, entity, power_off=bool(screen.get("turn_off")), force=action == "off")
        if action == "test":
            return tr(self.hass, "Påslagen") if self._is_on(entity) else tr(self.hass, "Avstängd")

        was_on = self._is_on(entity)
        if not was_on:
            await self._tv_wake(screen, entity)
        if screen["id"] not in self.snap:
            # Note how the TV was, once per run (routines right after each other keep the first note).
            self.snap[screen["id"]] = {
                "was_on": was_on,
                "source": self._attr(entity, "source"),
                "app_id": self._attr(entity, "app_id"),
                "volume": self._attr(entity, "volume_level"),
                "muted": self._attr(entity, "is_volume_muted"),
                "at": dt_util.utcnow().isoformat(),
            }
            self._save_snap()
        await self._tv_volume(screen, entity)

        url = self.display_url(screen["id"])
        if kind == "webos":
            return await self._webos_open(screen, entity, url)
        if kind == "android":
            return await self._android_open(screen, entity, url)
        return await self._samsung_open(screen, entity, url)

    async def _tv_wake(self, screen: dict[str, Any], entity: str) -> None:
        if screen.get("mac"):
            await self.hass.async_add_executor_job(send_wol, screen["mac"])
        await self._call("media_player", "turn_on", {"entity_id": entity}, quiet=True)  # WoL may still work
        for _ in range(TV_WAIT_SECONDS // 2):
            if self._is_on(entity):
                break
            await asyncio.sleep(2)
        else:
            if screen["type"] == "webos":
                raise HomeAssistantError(tr(self.hass, "Tv:n startade inte. Slå på \"Quick Start+\" och \"Slå på via Wi-Fi\" i tv:ns inställningar, eller fyll i MAC-adressen."))
            raise HomeAssistantError(tr(self.hass, "Tv:n startade inte. Kontrollera att den går att slå på från Home Assistant, eller fyll i MAC-adressen."))
        # TVs report "on" before they accept commands; wait until the integration knows the
        # inputs/apps, and a little more.
        for _ in range(15):
            if self._attr(entity, "source_list") or self._attr(entity, "app_id"):
                break
            await asyncio.sleep(1)
        await asyncio.sleep(5)

    async def _tv_volume(self, screen: dict[str, Any], entity: str) -> None:
        volume = screen.get("volume")
        if volume is None:
            return
        features = int(self._attr(entity, "supported_features") or 0)
        if features & VOLUME_SET:
            await self._call("media_player", "volume_set", {"entity_id": entity, "volume_level": max(0.0, min(1.0, float(volume) / 100))}, quiet=True)
        if features & VOLUME_MUTE and self._attr(entity, "is_volume_muted"):
            await self._call("media_player", "volume_mute", {"entity_id": entity, "is_volume_muted": False}, quiet=True)

    async def _tv_end(self, screen: dict[str, Any], entity: str, power_off: bool, force: bool) -> str:
        """Close the browser, put input and volume back, and turn off (unless it was on before)."""
        if boards := self.hass.data.get(DOMAIN, {}).get("boards"):
            await boards.async_stop_showing(f"screen:{screen['id']}")
        snap = self.snap.pop(screen["id"], None)
        self._save_snap()
        if not self._is_on(entity):
            return tr(self.hass, "Avstängd")
        kind = screen["type"]
        if kind == "webos":
            await self._call("webostv", "command", {"entity_id": entity, "command": "system.launcher/close", "payload": {"id": WEBOS_BROWSER}}, quiet=True)
        elif kind == "android":
            await self._android_close(entity, snap)
        else:
            remote = self._sibling(entity, "remote")
            if remote:
                await self._call("remote", "send_command", {"entity_id": remote, "command": ["KEY_EXIT"]}, quiet=True)

        # Input: as before the routine (or the one chosen in the settings).
        wanted = screen.get("off_source")
        sources = list(self._attr(entity, "source_list") or [])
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
            if self._platform(entity) == "androidtv_remote":
                await self._call("media_player", "play_media", {"entity_id": entity, "media_content_type": "app", "media_content_id": snap["app_id"]}, quiet=True)
            elif snap.get("source"):
                await self._call("media_player", "select_source", {"entity_id": entity, "source": snap["source"]}, quiet=True)
            await asyncio.sleep(3)
        elif target and (not sources or target in sources):
            await self._call("media_player", "select_source", {"entity_id": entity, "source": target}, quiet=True)
            await asyncio.sleep(3)  # let the TV switch before it turns off, so it remembers the input

        # Volume and mute as before.
        if snap and screen.get("volume") is not None:
            features = int(self._attr(entity, "supported_features") or 0)
            if features & VOLUME_SET and snap.get("volume") is not None:
                await self._call("media_player", "volume_set", {"entity_id": entity, "volume_level": snap["volume"]}, quiet=True)
            if features & VOLUME_MUTE and snap.get("muted"):
                await self._call("media_player", "volume_mute", {"entity_id": entity, "is_volume_muted": True}, quiet=True)

        # Off at the end only if it was off before the routine; the button "Turn off" always turns it off.
        if force or (power_off and not (snap and snap.get("was_on"))):
            await self._call("media_player", "turn_off", {"entity_id": entity})
            return tr(self.hass, "Avstängd")
        return tr(self.hass, "Återställd (tv:n var på innan)") if snap and snap.get("was_on") else tr(self.hass, "Återställd")

    async def _webos_open(self, screen: dict[str, Any], entity: str, url: str) -> str:
        # Open the TV's own web browser with the page. Tried a few times, because a TV that has
        # just woken often ignores the first launch and stays on the last HDMI input ("No signal").
        last_err: Exception | None = None
        for attempt in range(4):
            try:
                await self._webos_launch(entity, url, legacy=attempt % 2 == 1)
                last_err = None
            except Exception as err:  # noqa: BLE001
                last_err = err
                _LOGGER.debug("webOS launch attempt %s failed: %s", attempt + 1, err)
            await asyncio.sleep(6)
            source = str((self.hass.states.get(entity).attributes.get("source") if self.hass.states.get(entity) else "") or "")
            if last_err is None and not _is_input(source):
                if screen.get("press_ok", True):
                    self.hass.async_create_task(self._webos_press_ok(entity, screen["id"]))
                return tr(self.hass, "Sidan öppnad: {url}", url=url) + (f" ({source})" if source else "")
        if last_err is not None:
            raise HomeAssistantError(tr(self.hass, "Tv:n öppnade inte webbläsaren: {err}", err=last_err))
        raise HomeAssistantError(tr(self.hass, "Tv:n står kvar på {source}. Öppna webbläsaren på tv:n en gång för hand och försök igen.", source=source or "?"))

    async def _webos_press_ok(self, entity: str, screen_id: str | None = None) -> None:
        """Browsers only allow full screen after a button press: press OK on the "remote" once the
        page has loaded. The page turns that key into full screen (hides the browser's bar).
        If the page reports that no key arrived, try again, also with the input method's Enter."""
        tries = [
            ("webostv", "button", {"entity_id": entity, "button": "ENTER"}),
            ("webostv", "command", {"entity_id": entity, "command": "com.webos.service.ime/sendEnterKey"}),
            ("webostv", "button", {"entity_id": entity, "button": "ENTER"}),
        ]
        await asyncio.sleep(5)
        for domain, service, data in tries:
            before = time.time()
            await self._call(domain, service, data, quiet=True)
            if not screen_id:
                return
            # The page reports every ~20 s (and at once after a key); wait for a fresh report.
            for _ in range(25):
                await asyncio.sleep(1)
                seen = self.seen.get(screen_id)
                if seen and seen.get("at", 0) > before and (seen.get("fullscreen") or seen.get("fs_tried") not in ("0", "")):
                    return
            _LOGGER.debug("Bildschema: OK did not reach the page on %s (%s.%s)", entity, domain, service)

    async def _webos_launch(self, entity: str, url: str, legacy: bool) -> None:
        if legacy:
            # Older webOS: "open" a URL lets the system pick the browser.
            command, payload = "system.launcher/open", {"target": url}
        else:
            command, payload = "system.launcher/launch", {"id": WEBOS_BROWSER, "params": {"target": url}}
        await self.hass.services.async_call(
            "webostv", "command", {"entity_id": entity, "command": command, "payload": payload}, blocking=True
        )

    async def _android_open(self, screen: dict[str, Any], entity: str, url: str) -> str:
        """Android TV / Google TV / Fire TV: open the address in the TV's web browser (an app
        that opens web links must be installed, e.g. TV Bro, Chrome or Silk on Fire TV)."""
        platform = self._platform(entity)
        if platform == "androidtv":
            await self._call("androidtv", "adb_command", {"entity_id": entity, "command": f"am start -a android.intent.action.VIEW -d {shlex.quote(url)}"})
        elif platform == "androidtv_remote":
            await self._call("media_player", "play_media", {"entity_id": entity, "media_content_type": "url", "media_content_id": url})
        else:
            raise HomeAssistantError(tr(self.hass, "Välj tv:n från integrationen Android Debug Bridge eller Android TV Remote"))
        await asyncio.sleep(8)
        app = self._attr(entity, "app_id")
        if screen["id"] in self.snap and app and app != self.snap[screen["id"]].get("app_id"):
            self.snap[screen["id"]]["browser_app"] = app  # to close it again afterwards
            self._save_snap()
        if screen.get("press_ok", True):
            await asyncio.sleep(3)
            if platform == "androidtv":
                await self._call("androidtv", "adb_command", {"entity_id": entity, "command": "input keyevent 23"}, quiet=True)
            elif remote := self._sibling(entity, "remote"):
                await self._call("remote", "send_command", {"entity_id": remote, "command": ["DPAD_CENTER"]}, quiet=True)
        return tr(self.hass, "Sidan öppnad: {url}", url=url) + (f" ({app})" if app else "")

    async def _android_close(self, entity: str, snap: dict[str, Any] | None) -> None:
        app = (snap or {}).get("browser_app")
        if self._platform(entity) == "androidtv":
            if app and re.fullmatch(r"[A-Za-z0-9_.]+", app):
                await self._call("androidtv", "adb_command", {"entity_id": entity, "command": f"am force-stop {app}"}, quiet=True)
            else:
                await self._call("androidtv", "adb_command", {"entity_id": entity, "command": "input keyevent 3"}, quiet=True)  # HOME
        elif remote := self._sibling(entity, "remote"):
            await self._call("remote", "send_command", {"entity_id": remote, "command": ["HOME"]}, quiet=True)

    async def _samsung_open(self, screen: dict[str, Any], entity: str, url: str) -> str:
        """Samsung (Tizen): Home Assistant can start the browser but not give it an address, so
        the browser's start page has to be set to the display page once, on the TV."""
        sources = list(self._attr(entity, "source_list") or [])
        browser = next((x for x in sources if _is_browser(x)), None)
        if browser:
            await self._call("media_player", "select_source", {"entity_id": entity, "source": browser})
        else:
            await self._call("media_player", "play_media", {"entity_id": entity, "media_content_type": "app", "media_content_id": SAMSUNG_BROWSER})
        if screen.get("press_ok", True) and (remote := self._sibling(entity, "remote")):
            await asyncio.sleep(10)
            await self._call("remote", "send_command", {"entity_id": remote, "command": ["KEY_ENTER"]}, quiet=True)
        return tr(self.hass, "Webbläsaren öppnad (den visar sin startsida, som ska vara {url})", url=url)

    def _is_on(self, entity: str) -> bool:
        state = self.hass.states.get(entity)
        return bool(state and state.state not in ("off", "unavailable", "unknown", "standby"))

    async def _pi(self, screen: dict[str, Any], action: str) -> str:
        if action == "off" and (boards := self.hass.data.get(DOMAIN, {}).get("boards")):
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
        return tr(self.hass, "Sidan öppnad: {url}", url=self.display_url()) if action == "on" else tr(self.hass, "Avstängd")

    # ---------------------------------------------------------------- SSH
    async def _asyncssh(self):
        await async_process_requirements(self.hass, f"{DOMAIN}.ssh", [ASYNCSSH])
        return await self.hass.async_add_executor_job(importlib.import_module, "asyncssh")

    async def async_public_key(self) -> str:
        """The integration's own SSH key (made on first use). Its public half goes in the Pi's authorized_keys."""
        if self.public_key:
            return self.public_key
        ssh = await self._asyncssh()
        path = Path(self.hass.config.path(SSH_KEY_FILE))

        def load_or_make():
            if path.exists():
                key = ssh.import_private_key(path.read_bytes())
            else:
                key = ssh.generate_private_key("ssh-ed25519", comment="bildschema@homeassistant")
                path.write_bytes(key.export_private_key())
                path.chmod(0o600)
            return key, key.export_public_key().decode().strip()

        self._ssh_key, self.public_key = await self.hass.async_add_executor_job(load_or_make)
        return self.public_key

    async def _ssh(self, screen: dict[str, Any], command: str) -> str:
        ssh = await self._asyncssh()
        if not screen.get("host") or not screen.get("username"):
            raise HomeAssistantError(tr(self.hass, "Fyll i adress och användarnamn"))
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
                    raise HomeAssistantError(f"{(res.stderr or res.stdout or '').strip() or 'exit ' + str(res.exit_status)}")
                return (res.stdout or "").strip()

        try:
            return await asyncio.wait_for(run(), SSH_TIMEOUT)
        except asyncio.TimeoutError as err:
            raise HomeAssistantError(tr(self.hass, "Ingen kontakt med {host} via SSH", host=screen["host"])) from err
        except HomeAssistantError:
            raise
        except Exception as err:  # noqa: BLE001 – asyncssh/OS errors, shown in the panel
            raise HomeAssistantError(f"SSH: {err}") from err
