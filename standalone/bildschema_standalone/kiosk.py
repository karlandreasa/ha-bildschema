"""The computer's own screen (HDMI): Bildschema's page full-screen in cog (a small browser) inside cage, run by
the service bildschema-kiosk as its own user. Bildschema turns the picture on and off itself, without root:

- the outputs, through cage's Wayland socket (wlr-randr). The socket is in /run/bildschema-kiosk, which the
  service's user may use (it is in the group bildschema-kiosk). An output that is turned off sends no signal,
  so older screens go to sleep;
- the TV, with HDMI-CEC (cec-client or cec-ctl, the service's user is in the group video).

Only turning the kiosk itself on or off (in Settings → The computer) goes through the root helper."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import shutil
import uuid
from pathlib import Path
from typing import Any

from bildschema_core.remote_cmds import CEC_OFF, CEC_ON

_LOGGER = logging.getLogger(__name__)

UNIT = "bildschema-kiosk"
UNIT_FILE = Path(os.environ.get("BILDSCHEMA_KIOSK_UNIT", f"/etc/systemd/system/{UNIT}.service"))
RUN_DIR = Path(os.environ.get("BILDSCHEMA_RUN_DIR", "/run/bildschema"))
KIOSK_RUNTIME = Path(os.environ.get("BILDSCHEMA_KIOSK_RUNTIME", "/run/bildschema-kiosk"))
STORE_KEY = "bildschema.kiosk"
QR_SECONDS = 120  # the login QR code in the corner after the screen starts
OLD_NAMES = ("Den här datorns skärm", "This computer's screen")
LOCAL_AUDIO = "bildschema.local_audio"  # the cues the page would play, played by Bildschema itself
OUTPUTS = ("hdmi", "analog")  # HDMI, or the 3.5 mm headphone socket
CARDS = Path(os.environ.get("BILDSCHEMA_ASOUND_CARDS", "/proc/asound/cards"))


def available() -> bool:
    """Is the local screen installed (by install.sh)?"""
    return UNIT_FILE.exists()


async def _out(*args: str, timeout: float = 15, env: dict[str, str] | None = None) -> tuple[int, str]:
    try:
        proc = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
                                                    env={**os.environ, **(env or {})})
    except OSError as err:
        return 127, str(err)
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
    except TimeoutError:
        proc.kill()
        return 124, "timeout"
    return proc.returncode or 0, out.decode(errors="replace").strip()


async def enabled() -> bool | None:
    """Turned on under Settings (starts with the computer)? None: not installed."""
    if not available():
        return None
    _, out = await _out("systemctl", "is-enabled", UNIT)
    return out.splitlines()[0].strip() == "enabled" if out else False


async def running() -> bool:
    if not available():
        return False
    code, _ = await _out("systemctl", "is-active", "--quiet", UNIT)
    return code == 0


def _wayland() -> dict[str, str] | None:
    sock = next((s for s in sorted(KIOSK_RUNTIME.glob("wayland-*")) if not s.name.endswith(".lock")), None) if KIOSK_RUNTIME.is_dir() else None
    return {"XDG_RUNTIME_DIR": str(KIOSK_RUNTIME), "WAYLAND_DISPLAY": sock.name} if sock else None


async def outputs(on: bool) -> str | None:
    """All of cage's outputs on or off. None if it worked, otherwise why not."""
    env = _wayland()
    if env is None:
        return "no Wayland socket"
    if not shutil.which("wlr-randr"):
        return "wlr-randr is missing"
    code, listing = await _out("wlr-randr", env=env)
    if code:
        return listing or f"wlr-randr: {code}"
    names = [line.split()[0] for line in listing.splitlines() if line and not line[0].isspace()]
    errors = []
    for name in names:
        code, text = await _out("wlr-randr", "--output", name, "--on" if on else "--off", env=env)
        if code:
            errors.append(f"{name}: {text}")
    return "; ".join(errors) or (None if names else "no outputs")


async def cec(on: bool) -> None:
    """The TV on (and switched to this input) or to standby, if it listens to HDMI-CEC."""
    await _out("/bin/sh", "-c", CEC_ON if on else CEC_OFF, timeout=20)


def write_port(port: int) -> None:
    """The kiosk reads the port from here (it can't read Bildschema's data)."""
    with contextlib.suppress(OSError):
        if RUN_DIR.is_dir():
            (RUN_DIR / "port").write_text(f"{int(port)}\n")


def new_screen(name: str) -> dict[str, Any]:
    return {"id": uuid.uuid4().hex[:8], "type": "local", "name": name, "enabled": True, "routines": [], "minutes_before": 2, "turn_off": True}


async def async_ensure_screen(p, manager, name: str) -> None:
    """The first time the local screen is on: it gets a screen of its own under Screens (once – if it is
    removed there, it stays removed)."""
    store = p.store(STORE_KEY)
    data = await store.async_load() or {}
    screens = manager.settings.setdefault("screens", [])
    # The old automatic name (before 0.0.92) becomes "HDMI ut" too.
    renamed = False
    for sc in screens:
        if sc.get("type") == "local" and sc.get("name") in OLD_NAMES:
            sc["name"], renamed = name, True
            default = manager.settings.get("default_screens")
            if isinstance(default, list) and sc["id"] not in default:
                default.append(sc["id"])  # (on by default, also where it was added before 0.0.92)
    if data.get("screen_added") or not await enabled():
        if renamed:
            await manager.async_save()
        return
    if not any(s.get("type") == "local" for s in screens):
        sc = new_screen(name)
        screens.append(sc)
        # On by default: also among the screens routines use when they haven't chosen their own (None = all).
        if isinstance(manager.settings.get("default_screens"), list):
            manager.settings["default_screens"].append(sc["id"])
        await manager.async_save()
    elif renamed:
        await manager.async_save()
    await store.async_save({**data, "screen_added": True})


# ---------------------------------------------------------------- sound straight to HDMI or 3.5 mm
def alsa_device(output: str) -> str:
    """The ALSA device for "hdmi" or "analog", from the sound cards this computer has.
    Raspberry Pi: vc4hdmi… (HDMI, through ALSA's hdmi: device, which converts to HDMI's format) and Headphones (3.5 mm)."""
    try:
        text = CARDS.read_text()
    except OSError:
        return "default"
    cards = []  # (id, description)
    for line in text.splitlines():
        line = line.strip()
        if line[:1].isdigit() and "[" in line and "]" in line:
            cards.append((line.split("[", 1)[1].split("]", 1)[0].strip(), line.split("]:", 1)[-1].lower()))
    hdmi = [c for c, d in cards if c.lower().startswith("vc4hdmi") or "hdmi" in c.lower() or "hdmi" in d]
    if output == "hdmi":
        return f"hdmi:CARD={hdmi[0]},DEV=0" if hdmi else "default"
    analog = [c for c, _d in cards if c == "Headphones"] or [c for c, _d in cards if c not in hdmi]
    return f"plughw:CARD={analog[0]},DEV=0" if analog else "default"


async def play_local(path: Path, volume: float | None, output: str) -> None:
    """A sound file on this computer's own output (ffmpeg decodes it and plays it with ALSA)."""
    args = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", str(path)]
    if volume is not None:
        args += ["-af", f"volume={max(0.0, min(1.0, float(volume))):.2f}"]
    args += ["-f", "alsa", alsa_device(output)]
    code, out = await _out(*args, timeout=600)
    if code:
        raise RuntimeError(out[-300:] or f"ffmpeg: {code}")
