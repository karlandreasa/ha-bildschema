"""Screens and speakers in the standalone version: the core plans and does the steps (core/screens.py, the
same as in Home Assistant); here the TVs and speakers from Settings → Devices are reached through their
libraries, and this computer's own screen through the kiosk."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from urllib.parse import quote
from typing import Any

from bildschema_core.api import SOUND_API
from bildschema_core.errors import error
from bildschema_core.i18n import tr
from bildschema_core.screens import ScreenControl, TvLink
from bildschema_core.sound import SoundScheduler

from . import kiosk

_LOGGER = logging.getLogger(__name__)


class DeviceTv(TvLink):
    """One TV from Settings → Devices, through its library (devices/drivers.py)."""

    wake_hint = "Tv:n startade inte. Kontrollera att den går att slå på, eller fyll i MAC-adressen under Inställningar → Enheter."

    def __init__(self, hub, entity: str) -> None:  # noqa: ANN001
        self.hub = hub
        self.entity = entity
        self.drv = hub.driver(entity)

    async def state(self) -> dict[str, Any]:
        return await self.hub.async_state(self.entity)

    async def wake(self) -> None:
        await self.drv.turn_on()

    async def set_volume(self, level: float) -> None:
        await self.drv.set_volume(level)

    async def set_muted(self, muted: bool) -> None:
        await self.drv.set_muted(muted)

    async def open_url(self, url: str, attempt: int) -> None:
        await self.drv.open_url(url)  # the driver tries the older webOS way by itself

    async def press_ok(self, attempt: int) -> None:
        await self.drv.press_ok()

    async def close_browser(self, snap: dict[str, Any] | None) -> None:
        await self.drv.close_browser(snap)  # Android: also back to the app that was showing

    async def select_source(self, source: str) -> None:
        await self.drv.select_source(source)

    async def turn_off(self) -> None:
        await self.drv.turn_off()


class Screens(ScreenControl):
    """The core's screens (TVs, Raspberry Pis), plus this computer's own screen."""

    def display_url(self, screen_id: str | None = None) -> str:
        """As in Home Assistant, but always with the key: the panel is on "/" too, the key tells them apart."""
        url = super().display_url(screen_id)
        if "k=" in url:
            return url
        key = f"k={quote(self.manager.settings.get('key') or '')}"
        return url.replace("/?", f"/?{key}&", 1) if "/?" in url else f"{url}?{key}"

    @property
    def _hub(self):
        return self.p.objects["devices"]

    def _tv_link(self, screen: dict[str, Any], entity: str) -> TvLink:
        return DeviceTv(self._hub, entity)

    async def async_run(self, screen: dict[str, Any], action: str) -> str:
        if screen.get("type") == "local":
            if action == "end":
                action = "off" if screen.get("turn_off") else "skip"
                if action == "skip":
                    return self._t("Lämnad på")
            return await self._local(screen, action)
        return await super().async_run(screen, action)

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
