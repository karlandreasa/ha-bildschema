"""Settings that belong to the computer in the standalone version: language (Bildschema's own), time zone and
keyboard layout (the computer's – changed through a small helper the service may run with sudo, nothing else)."""

from __future__ import annotations

import asyncio
import os
import re
import shutil
from pathlib import Path
from typing import Any
from zoneinfo import available_timezones

import voluptuous as vol

from bildschema_core import api
from bildschema_core.const import VERSION
from bildschema_core.errors import error
from bildschema_core.i18n import tr

from . import dt, kiosk

STORE_KEY = "bildschema.system"
HELPER = os.environ.get("BILDSCHEMA_SYSTEM_HELPER", "/usr/local/sbin/bildschema-system")
KEYBOARD_FILE = Path(os.environ.get("BILDSCHEMA_KEYBOARD_FILE", "/etc/default/keyboard"))
XKB_LIST = Path("/usr/share/X11/xkb/rules/base.lst")
LANGUAGES = {"sv": "Svenska", "en": "English"}
# If the list of layouts isn't installed.
KEYBOARDS = {"se": "Swedish", "no": "Norwegian", "dk": "Danish", "fi": "Finnish", "de": "German", "gb": "English (UK)",
             "us": "English (US)", "fr": "French", "es": "Spanish", "it": "Italian", "nl": "Dutch", "pl": "Polish"}
LAYOUT = re.compile(r"^[a-z]{2,3}$")
ZONE = re.compile(r"^[A-Za-z0-9_+\-]+(/[A-Za-z0-9_+\-]+){0,2}$")


def default_language() -> str:
    lang = os.environ.get("LC_ALL") or os.environ.get("LANG") or ""
    return "sv" if lang.lower().startswith("sv") else "en"


async def async_load(p) -> None:
    data = await p.store(STORE_KEY).async_load() or {}
    p.language = data.get("language") or default_language()
    p.audio_output = data.get("audio_output") if data.get("audio_output") in kiosk.OUTPUTS else "hdmi"


async def _save(p, **changes: Any) -> None:
    store = p.store(STORE_KEY)
    await store.async_save({**(await store.async_load() or {}), **changes})


def time_zones() -> list[str]:
    return sorted(z for z in available_timezones() if "/" in z and not z.startswith(("Etc/", "SystemV/", "posix/", "right/"))) + ["UTC"]


def keyboards() -> dict[str, str]:
    try:
        lines = XKB_LIST.read_text("utf-8").splitlines()
    except OSError:
        return dict(KEYBOARDS)
    out, inside = {}, False
    for line in lines:
        if line.startswith("!"):
            inside = line.strip() == "! layout"
            continue
        parts = line.split(None, 1)
        if inside and len(parts) == 2 and LAYOUT.match(parts[0]):
            out[parts[0]] = parts[1].strip()
    return out or dict(KEYBOARDS)


def keyboard() -> str | None:
    try:
        text = KEYBOARD_FILE.read_text("utf-8")
    except OSError:
        return None
    m = re.search(r'^XKBLAYOUT="?([^"\n,]*)', text, re.M)
    return m.group(1) if m else None


async def _helper(p, *args: str, timeout: float = 120) -> None:
    if not shutil.which("sudo") or not Path(HELPER).exists():
        raise error(tr(p.language, "Det här kan bara ändras när Bildschema är installerat med installationsskriptet"))
    proc = await asyncio.create_subprocess_exec("sudo", "-n", HELPER, *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
    except TimeoutError as err:
        proc.kill()
        raise error(tr(p.language, "Ändringen misslyckades: {err}", err="timeout")) from err
    if proc.returncode:
        raise error(tr(p.language, "Ändringen misslyckades: {err}", err=out.decode(errors="replace").strip()[-300:] or proc.returncode))


@api.command("bildschema/system")
async def system_info(p, caller, msg) -> dict[str, Any]:
    kb = await p.run(keyboards)
    zones = await p.run(time_zones)
    if p.time_zone not in zones:
        zones = sorted([*zones, p.time_zone])
    on = await kiosk.enabled()
    return {"language": p.language, "languages": LANGUAGES, "time_zone": p.time_zone, "time_zones": zones,
            "keyboard": await p.run(keyboard), "keyboards": kb, "kiosk": None if on is None else ("on" if on else "off"),
            "audio_output": getattr(p, "audio_output", "hdmi"), "version": VERSION, "can_update": Path(HELPER).exists(),
            "updating": await _active("bildschema-update.service")}


async def _active(unit: str) -> bool:
    try:
        proc = await asyncio.create_subprocess_exec("systemctl", "is-active", "--quiet", unit)
        return await asyncio.wait_for(proc.wait(), 10) == 0
    except (OSError, TimeoutError):
        return False


@api.command("bildschema/system_set", {
    vol.Optional("language"): vol.In(list(LANGUAGES)),
    vol.Optional("time_zone"): vol.All(str, vol.Match(ZONE)),
    vol.Optional("keyboard"): vol.All(str, vol.Match(LAYOUT)),
    vol.Optional("kiosk"): vol.In(["on", "off"]),
    vol.Optional("audio_output"): vol.In(list(kiosk.OUTPUTS)),
})
async def system_set(p, caller, msg) -> dict[str, Any]:
    if (tz := msg.get("time_zone")) and tz != p.time_zone:
        if tz not in await p.run(time_zones):  # (only names from the list can be chosen)
            raise error(tr(p.language, "Okänd tidszon"))
        await _helper(p, "timezone", tz)
        dt.set_default_time_zone(tz)
        mgr = p.objects.get("manager")
        if mgr:
            mgr._events_at = 0  # noqa: SLF001 – everything planned by the clock is planned again
            for listener in list(mgr._listeners):  # noqa: SLF001
                listener()
    if (kb := msg.get("keyboard")) and kb != await p.run(keyboard):
        await _helper(p, "keyboard", kb)
    if (want := msg.get("kiosk")) and kiosk.available() and (want == "on") != await kiosk.enabled():
        await _helper(p, "kiosk", want, timeout=60)
        if want == "on" and (mgr := p.objects.get("manager")):
            await kiosk.async_ensure_screen(p, mgr, tr(p.language, "Den här datorns skärm"))
    if (out := msg.get("audio_output")) and out != getattr(p, "audio_output", None):
        p.audio_output = out
        await _save(p, audio_output=out)
    if (lang := msg.get("language")) and lang != p.language:
        p.language = lang
        await _save(p, language=lang)
    return await system_info(p, caller, msg)


# ---------------------------------------------------------------- updating Bildschema from the panel
VERSION_URL = "https://raw.githubusercontent.com/karlandreasa/ha-bildschema/main/core/bildschema_core/const.py"


@api.command("bildschema/update_check")
async def update_check(p, caller, msg) -> dict[str, Any]:
    """The newest version (the same source as "sudo bildschema update")."""
    import aiohttp  # noqa: PLC0415

    try:
        async with aiohttp.ClientSession() as session, session.get(VERSION_URL, timeout=aiohttp.ClientTimeout(total=15)) as resp:
            text = await resp.text()
    except Exception as err:  # noqa: BLE001
        raise error(tr(p.language, "Kunde inte se efter uppdateringar: {err}", err=err)) from err
    m = re.search(r'^VERSION = "([^"]+)"', text, re.M)
    if not m:
        raise error(tr(p.language, "Kunde inte se efter uppdateringar: {err}", err="?"))
    return {"current": VERSION, "latest": m.group(1), "newer": _key(m.group(1)) > _key(VERSION)}


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", version))


@api.command("bildschema/update_run")
async def update_run(p, caller, msg) -> dict[str, Any]:
    """Starts "bildschema update" through the root helper (it runs on by itself while Bildschema restarts)."""
    await _helper(p, "update", timeout=30)
    return {"started": True}


@api.command("bildschema/power", {vol.Required("action"): vol.In(["reboot", "poweroff"])})
async def power(p, caller, msg) -> dict[str, Any]:
    """Restarts or turns off the computer (through the root helper, a few seconds later)."""
    await _helper(p, "power", msg["action"], timeout=30)
    return {"ok": True}
