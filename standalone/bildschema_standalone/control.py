"""Screens and speakers in the standalone version: the core's planning (when), with the devices from
Settings → Devices (TVs, speakers) and Raspberry Pis over SSH. The steps follow Home Assistant's driver
(custom_components/bildschema/screens.py), with the libraries called directly instead of HA's services."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from pathlib import Path
from urllib.parse import quote
from typing import Any

from bildschema_core.api import SOUND_API
from bildschema_core.errors import BildschemaError, error
from bildschema_core.i18n import tr
from bildschema_core.remote_cmds import CEC_OFF, CEC_ON, CLOSE_BROWSER, SCREEN_OFF, SCREEN_ON, SHELL_ENV, _browser_cmd
from bildschema_core.screens import TV_TYPES, ScreenControl
from bildschema_core.sound import SoundScheduler

from . import kiosk

_LOGGER = logging.getLogger(__name__)

TV_WAIT_SECONDS = 60
SSH_KEY_FILE = ".storage/bildschema_ssh_key"
SSH_TIMEOUT = 25
INPUT_WORDS = ("hdmi", "av ", "component", "komponent", "antenn", "antenna", "live tv", "tv-")
BROWSER_WORDS = ("browser", "webbläsare", "internet", "chrome", "silk", "firefox", "tv bro", "webview")


def _is_input(source: str | None) -> bool:
    low = (source or "").lower()
    return any(w in low for w in INPUT_WORDS)


def _is_browser(source: str | None) -> bool:
    low = (source or "").lower()
    return any(w in low for w in BROWSER_WORDS)


def _pick_source(sources: list[str], wanted: str | None) -> str | None:
    if wanted == "":
        return None
    if wanted and wanted in sources:
        return wanted
    for source in sources:
        if source.replace(" ", "").lower() in ("hdmi1", "hdmi-1"):
            return source
    return next((s for s in sources if "hdmi" in s.lower()), None)


class Screens(ScreenControl):
    def __init__(self, platform, manager) -> None:
        super().__init__(platform, manager)
        self._ssh_key = None
        self.public_key: str | None = None

    def display_url(self, screen_id: str | None = None) -> str:
        """As in Home Assistant, but always with the key: the panel is on "/" too, the key tells them apart."""
        url = super().display_url(screen_id)
        if "k=" in url:
            return url
        key = f"k={quote(self.manager.settings.get('key') or '')}"
        return url.replace("/?", f"/?{key}&", 1) if "/?" in url else f"{url}?{key}"

    def _t(self, text: str, **kw: Any) -> str:
        return tr(self.p.language, text, **kw)

    @property
    def _hub(self):
        return self.p.objects["devices"]

    async def async_run(self, screen: dict[str, Any], action: str) -> str:
        if screen.get("type") in TV_TYPES:
            return await self._tv(screen, action)
        if screen.get("type") == "pi":
            if action == "end":
                action = "off" if screen.get("turn_off") else "skip"
                if action == "skip":
                    return self._t("Lämnad på")
            return await self._pi(screen, action)
        if screen.get("type") == "local":
            if action == "end":
                action = "off" if screen.get("turn_off") else "skip"
                if action == "skip":
                    return self._t("Lämnad på")
            return await self._local(screen, action)
        raise error("Unknown screen type")

    # ---------------------------------------------------------------- this computer's own screen (HDMI)
    async def _local(self, screen: dict[str, Any], action: str) -> str:
        if not kiosk.available():
            raise error(self._t("Den här datorns skärm kan bara styras när Bildschema är installerat med installationsskriptet"))
        if not await kiosk.running():
            raise error(self._t("Visa på datorns egen skärm är avstängt (Inställningar → Datorn)"))
        if action == "test":
            return self._t("Påslagen") if self.pi_on.get(screen["id"]) is not False else self._t("Avstängd")
        if action == "off" and (boards := self.p.objects.get("boards")):
            await boards.async_stop_showing(f"screen:{screen['id']}")
        on = action == "on"
        # Both at once: the TV over HDMI-CEC, and the output itself (older screens sleep without a signal).
        if on:
            await kiosk.cec(True)
            problem = await kiosk.outputs(True)
        else:
            problem = await kiosk.outputs(False)
            await kiosk.cec(False)
        if problem:
            _LOGGER.info("Bildschema: local screen outputs: %s", problem)
        self.pi_on[screen["id"]] = on
        self._changed()
        return self._t("Påslagen") if on else self._t("Avstängd")

    def kiosk_started(self) -> None:
        """The local screen has just opened the page (the computer or the kiosk started): it shows the login QR
        code for a while, then it is turned off unless something is to be shown."""
        for screen in self._screens():
            if screen.get("type") == "local":
                self.pi_on[screen["id"]] = True
        self.p.create_task(self._kiosk_settle())

    async def _kiosk_settle(self) -> None:
        if (task := getattr(self, "_settle_task", None)) and task is not asyncio.current_task() and not task.done():
            task.cancel()  # started again: the time counts from now
        self._settle_task = asyncio.current_task()
        await asyncio.sleep(kiosk.QR_SECONDS + 5)
        for screen in self._screens():
            if screen.get("type") == "local" and screen.get("turn_off") and not self._needed_soon(screen) and self.is_showing(screen, strict=True):
                await self._safe(screen, "end")

    # ---------------------------------------------------------------- TVs
    async def _tv(self, screen: dict[str, Any], action: str) -> str:
        entity = screen.get("entity")
        if not entity:
            raise error(self._t("Välj tv:n först"))
        drv = self._hub.driver(entity)
        if action in ("off", "end"):
            return await self._tv_end(screen, entity, power_off=bool(screen.get("turn_off")), force=action == "off")
        st = await self._hub.async_state(entity)
        if action == "test":
            return self._t("Påslagen") if st.get("on") else self._t("Avstängd")
        was_on = bool(st.get("on"))
        if not was_on:
            await drv.turn_on()
            for _ in range(TV_WAIT_SECONDS // 2):
                await asyncio.sleep(2)
                st = await self._hub.async_state(entity)
                if st.get("on"):
                    break
            else:
                if screen["type"] == "webos":
                    raise error(self._t("Tv:n startade inte. Slå på \"Quick Start+\" och \"Slå på via Wi-Fi\" i tv:ns inställningar, eller fyll i MAC-adressen."))
                raise error(self._t("Tv:n startade inte. Kontrollera att den går att slå på, eller fyll i MAC-adressen under Inställningar → Enheter."))
            await asyncio.sleep(5)  # TVs say "on" before they take commands
        if screen["id"] not in self.snap:
            self.snap[screen["id"]] = {"was_on": was_on, "source": st.get("source"), "app_id": st.get("app_id"),
                                       "volume": st.get("volume"), "muted": st.get("muted")}
            self._save_snap()
        if screen.get("volume") is not None:
            with contextlib.suppress(Exception):
                await drv.set_volume(max(0.0, min(1.0, float(screen["volume"]) / 100)))
            if st.get("muted"):
                with contextlib.suppress(Exception):
                    await drv.set_muted(False)
        url = self.display_url(screen["id"])
        last: Exception | None = None
        note = None
        for attempt in range(3):
            try:
                note = await drv.open_url(url)
                last = None
            except Exception as err:  # noqa: BLE001 – a TV that just woke often ignores the first try
                last = err
            await asyncio.sleep(6)
            st = await self._hub.async_state(entity)
            if last is None and (screen["type"] != "webos" or not _is_input(st.get("source"))):
                break
        if last is not None:
            raise error(self._t("Tv:n öppnade inte webbläsaren: {err}", err=last))
        app = st.get("app_id")
        if app and app != self.snap[screen["id"]].get("app_id"):
            self.snap[screen["id"]]["browser_app"] = app
            self._save_snap()
        if screen.get("press_ok", True):
            self.p.create_task(self._press_ok(drv))
        if note == "samsung":
            return self._t("Webbläsaren öppnad (den visar sin startsida, som ska vara {url})", url=url)
        return self._t("Sidan öppnad: {url}", url=url)

    async def _press_ok(self, drv) -> None:  # noqa: ANN001
        await asyncio.sleep(6)
        with contextlib.suppress(Exception):
            await drv.press_ok()

    async def _tv_end(self, screen: dict[str, Any], entity: str, power_off: bool, force: bool) -> str:
        if boards := self.p.objects.get("boards"):
            await boards.async_stop_showing(f"screen:{screen['id']}")
        snap = self.snap.pop(screen["id"], None)
        self._save_snap()
        drv = self._hub.driver(entity)
        st = await self._hub.async_state(entity)
        if not st.get("on"):
            return self._t("Avstängd")
        with contextlib.suppress(Exception):
            await drv.close_browser(snap)
        wanted = screen.get("off_source")
        sources = list(st.get("sources") or [])
        target = None
        if wanted and wanted != "auto":
            target = wanted
        elif wanted != "" and snap and snap.get("source") and not _is_browser(snap["source"]):
            target = snap["source"]
        elif wanted != "" and screen["type"] == "webos":
            target = _pick_source(sources, None)
        if target and screen["type"] != "android" and (not sources or target in sources):
            with contextlib.suppress(Exception):
                await drv.select_source(target)
            await asyncio.sleep(3)
        if snap and screen.get("volume") is not None:
            with contextlib.suppress(Exception):
                if snap.get("volume") is not None:
                    await drv.set_volume(snap["volume"])
                if snap.get("muted"):
                    await drv.set_muted(True)
        if force or (power_off and not (snap and snap.get("was_on"))):
            await drv.turn_off()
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
        else:
            cmd = 'echo "$(hostname) · $(command -v chromium-browser || command -v chromium || echo no-chromium)"'
        result = await self._ssh(screen, cmd)
        if action == "test":
            return result
        self.pi_on[screen["id"]] = action == "on"
        self._changed()
        return self._t("Sidan öppnad: {url}", url=self.display_url()) if action == "on" else self._t("Avstängd")

    async def async_public_key(self) -> str:
        if self.public_key:
            return self.public_key
        import asyncssh  # noqa: PLC0415

        path = Path(self.p.path(SSH_KEY_FILE))

        def load_or_make():
            if path.exists():
                key = asyncssh.import_private_key(path.read_bytes())
            else:
                key = asyncssh.generate_private_key("ssh-ed25519", comment="bildschema")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(key.export_private_key())
                path.chmod(0o600)
            return key, key.export_public_key().decode().strip()

        self._ssh_key, self.public_key = await self.p.run(load_or_make)
        return self.public_key

    async def _ssh(self, screen: dict[str, Any], command: str) -> str:
        import asyncssh  # noqa: PLC0415

        if not screen.get("host") or not screen.get("username"):
            raise error(self._t("Fyll i adress och användarnamn"))
        kwargs: dict[str, Any] = {"host": screen["host"], "port": int(screen.get("port") or 22), "username": screen["username"], "known_hosts": None}
        if screen.get("auth") == "password":
            kwargs.update(password=screen.get("password") or "", client_keys=None)
        else:
            await self.async_public_key()
            kwargs.update(client_keys=[self._ssh_key], agent_path=None)

        async def run() -> str:
            async with asyncssh.connect(**kwargs) as conn:
                res = await conn.run(command, check=False)
                if res.exit_status not in (0, None):
                    raise error(f"{(res.stderr or res.stdout or '').strip() or 'exit ' + str(res.exit_status)}")
                return (res.stdout or "").strip()

        try:
            return await asyncio.wait_for(run(), SSH_TIMEOUT)
        except TimeoutError as err:
            raise error(self._t("Ingen kontakt med {host} via SSH", host=screen["host"])) from err
        except BildschemaError:
            raise
        except Exception as err:  # noqa: BLE001
            raise error(f"SSH: {err}") from err


class Sounds(SoundScheduler):
    """Sound clips on the speakers from Settings → Devices (spoken text needs Home Assistant)."""

    def sound_url(self, sound_id: str) -> str:
        port = self.manager.settings.get("port") or 8124
        return f"http://{self.p.local_host()}:{port}{SOUND_API}/{sound_id}"

    def _extra_players(self, item: dict[str, Any]) -> list[str]:
        """The cues the display page plays: on this computer's own output instead of in the kiosk browser."""
        if item.get("browser") and any(s.get("type") == "local" and s.get("enabled", True) for s in self.manager.settings.get("screens") or []):
            return [kiosk.LOCAL_AUDIO]
        return []

    async def _deliver(self, players: list[str], cue: dict[str, Any], volume: float | None, values: dict[str, Any], raise_errors: bool) -> None:
        if kiosk.LOCAL_AUDIO in players:
            players = [x for x in players if x != kiosk.LOCAL_AUDIO]
            screens = self.p.objects.get("screens")
            local = next((s for s in self.manager.settings.get("screens") or [] if s.get("type") == "local"), None)
            # Only while the computer's own screen is on (what the page there would have played).
            if local and screens and screens.pi_on.get(local["id"]) and cue.get("mode") == "sound" and (path := self.manager.sound_path(cue.get("sound"))):
                level = max(0.0, min(1.0, float(volume) / 100)) if volume else None
                output = getattr(self.p, "audio_output", None) or "hdmi"
                self.p.create_task(self._local(Path(path), level, output))
            if not players:
                return
        if cue.get("mode") == "tts":
            if raise_errors:
                raise error(tr(self.p.language, "Uppläsning (TTS) finns bara med Home Assistant"))
            return
        path = self.manager.sound_path(cue.get("sound"))
        if cue.get("mode") != "sound" or not path:
            return
        url = self.sound_url(cue["sound"])
        level = max(0.0, min(1.0, float(volume) / 100)) if volume else None
        hub = self.p.objects["devices"]

        async def one(player: str) -> None:
            try:
                await hub.driver(player).play(url, Path(path), level)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Bildschema: sound on %s failed: %s", player, err)
                if raise_errors:
                    raise error(f"{player}: {err}") from err

        await asyncio.gather(*(one(pl) for pl in players))

    async def _local(self, path: Path, level: float | None, output: str) -> None:
        try:
            await kiosk.play_local(path, level, output)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Bildschema: sound on this computer (%s) failed: %s", output, err)
