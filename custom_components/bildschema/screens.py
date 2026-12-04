"""Screens that are woken and given the display page when a routine is about to start.

* LG webOS TV: through Home Assistant's "LG webOS TV" integration (+ Wake-on-LAN).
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
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote, urlparse

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_point_in_utc_time, async_track_time_interval
from homeassistant.helpers.network import NoURLAvailableError, get_url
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

    # ---------------------------------------------------------------- schedule
    @callback
    def start(self) -> None:
        self._unsub.append(async_track_time_interval(self.hass, self._plan, PLAN_EVERY))
        self._unsub.append(self.manager.async_add_listener(self._reset))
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
                if screen.get("turn_off"):
                    off_at = inst["end"] + linger
                    if now - timedelta(seconds=30) <= off_at <= now + PLAN_AHEAD:
                        self._schedule(f"{run}|off", max(off_at, now), screen["id"], "off")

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
            if action == "off" and self._needed_soon(screen):
                return
            self.hass.async_create_task(self._safe(screen, action))

        self._timers[key] = async_track_point_in_utc_time(self.hass, _fire, when)

    def _needed_soon(self, screen: dict[str, Any]) -> bool:
        """Another routine for this screen is running or starts within its wake-up time + 5 min."""
        now = dt_util.utcnow()
        before = timedelta(minutes=float(screen.get("minutes_before") or 0)) + timedelta(minutes=5)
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
    def display_url(self) -> str:
        s = self.manager.settings
        try:
            host = urlparse(get_url(self.hass, allow_external=False, allow_cloud=False, prefer_external=False)).hostname
        except NoURLAvailableError as err:
            raise HomeAssistantError(tr(self.hass, "Home Assistant saknar intern adress (Inställningar → System → Nätverk)")) from err
        if host and ":" in host:
            host = f"[{host}]"
        key = f"?k={quote(s['key'])}" if s.get("require_key") else ""
        if s.get("http", True):
            return f"http://{host}:{s['port']}/{key}"
        # HTTPS only: the certificate is made for the DuckDNS name, so use that name when there is one.
        return f"https://{s.get('tls_domain') or host}:{s['https_port']}/{key}"

    async def async_run(self, screen: dict[str, Any], action: str) -> str:
        if screen.get("type") == "webos":
            return await self._webos(screen, action)
        if screen.get("type") == "pi":
            return await self._pi(screen, action)
        raise HomeAssistantError("Unknown screen type")

    async def _webos(self, screen: dict[str, Any], action: str) -> str:
        entity = screen.get("entity")
        if not entity:
            raise HomeAssistantError(tr(self.hass, "Välj tv:n (LG webOS) först"))
        if action == "off":
            if self._is_on(entity):
                await self._webos_leave_browser(entity, screen.get("off_source"))
            await self.hass.services.async_call("media_player", "turn_off", {"entity_id": entity}, blocking=True)
            return tr(self.hass, "Avstängd")
        url = self.display_url()
        if not self._is_on(entity):
            if screen.get("mac"):
                await self.hass.async_add_executor_job(send_wol, screen["mac"])
            try:
                await self.hass.services.async_call("media_player", "turn_on", {"entity_id": entity}, blocking=True)
            except Exception as err:  # noqa: BLE001 – not every TV supports turn_on; WoL may still work
                _LOGGER.debug("turn_on for %s: %s", entity, err)
            for _ in range(TV_WAIT_SECONDS // 2):
                if self._is_on(entity):
                    break
                await asyncio.sleep(2)
            else:
                raise HomeAssistantError(tr(self.hass, "Tv:n startade inte. Slå på \"Quick Start+\" och \"Slå på via Wi-Fi\" i tv:ns inställningar, eller fyll i MAC-adressen."))
            # webOS reports "on" before it accepts app launches; wait until the integration is
            # really connected (it then knows the inputs/apps), and a little more.
            for _ in range(15):
                state = self.hass.states.get(entity)
                if state and state.attributes.get("source_list"):
                    break
                await asyncio.sleep(1)
            await asyncio.sleep(5)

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
                    await self._webos_press_ok(entity)
                return tr(self.hass, "Sidan öppnad: {url}", url=url) + (f" ({source})" if source else "")
        if last_err is not None:
            raise HomeAssistantError(tr(self.hass, "Tv:n öppnade inte webbläsaren: {err}", err=last_err))
        raise HomeAssistantError(tr(self.hass, "Tv:n står kvar på {source}. Öppna webbläsaren på tv:n en gång för hand och försök igen.", source=source or "?"))

    async def _webos_press_ok(self, entity: str) -> None:
        """Browsers only allow full screen after a button press: press OK on the "remote" once the
        page has loaded. The page turns that key into full screen (hides the browser's top bar)."""
        await asyncio.sleep(5)
        try:
            await self.hass.services.async_call("webostv", "button", {"entity_id": entity, "button": "ENTER"}, blocking=True)
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Pressing OK on %s: %s", entity, err)

    async def _webos_leave_browser(self, entity: str, wanted: str | None) -> None:
        """Close the web browser and switch to an input (e.g. HDMI 1), so the TV starts there next time."""
        try:
            await self.hass.services.async_call(
                "webostv", "command",
                {"entity_id": entity, "command": "system.launcher/close", "payload": {"id": WEBOS_BROWSER}},
                blocking=True,
            )
        except Exception as err:  # noqa: BLE001 – the browser may not be open
            _LOGGER.debug("Closing the webOS browser: %s", err)
        state = self.hass.states.get(entity)
        sources = list((state.attributes.get("source_list") if state else None) or [])
        source = _pick_source(sources, wanted)
        if source:
            try:
                await self.hass.services.async_call("media_player", "select_source", {"entity_id": entity, "source": source}, blocking=True)
                await asyncio.sleep(3)  # let the TV switch before it turns off, so it remembers the input
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Selecting %s on %s: %s", source, entity, err)

    async def _webos_launch(self, entity: str, url: str, legacy: bool) -> None:
        if legacy:
            # Older webOS: "open" a URL lets the system pick the browser.
            command, payload = "system.launcher/open", {"target": url}
        else:
            command, payload = "system.launcher/launch", {"id": WEBOS_BROWSER, "params": {"target": url}}
        await self.hass.services.async_call(
            "webostv", "command", {"entity_id": entity, "command": command, "payload": payload}, blocking=True
        )

    def _is_on(self, entity: str) -> bool:
        state = self.hass.states.get(entity)
        return bool(state and state.state not in ("off", "unavailable", "unknown", "standby"))

    async def _pi(self, screen: dict[str, Any], action: str) -> str:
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
