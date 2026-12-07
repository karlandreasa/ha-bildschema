"""Talking to TVs and speakers with the same libraries Home Assistant uses (aiowebostv, samsungtvws,
androidtvremote2, pychromecast, soco) and Music Assistant's cliairplay for AirPlay (1 and 2).

Each driver works on one stored device (a dict). What a pairing gives (keys, tokens, certificates) is kept in
device["creds"]; `save()` stores the device again."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import re
import shutil
import tempfile
import time
import uuid
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from bildschema_core.errors import error
from bildschema_core.remote_cmds import send_wol

_LOGGER = logging.getLogger(__name__)

WEBOS_BROWSER = "com.webos.app.browser"
SAMSUNG_BROWSER = "org.tizen.browser"
APP_NAME = "Bildschema"
CLIAIRPLAY = os.environ.get("BILDSCHEMA_CLIAIRPLAY", "/opt/bildschema/bin/cliairplay")


class Driver:
    """One device. TVs: state/turn_on/turn_off/volume/source/open_url/press_ok/close_browser.
    Speakers: play. Pairing: pair_start/pair_finish (only where the device asks for it)."""

    kind = "tv"
    needs_pairing = False

    def __init__(self, device: dict[str, Any], save: Callable[[], Awaitable[None]], folder: Path, lang: Callable[[], str]) -> None:
        self.dev = device
        self.save = save
        self.folder = folder
        self.lang = lang
        self.dev.setdefault("creds", {})

    @property
    def host(self) -> str:
        return self.dev["host"]

    def paired(self) -> bool:
        return not self.needs_pairing or bool(self.dev["creds"])

    async def pair_start(self) -> dict[str, Any]:
        """Returns {"step": "done"} or {"step": "code", ...} (a code shown on the device is asked for)."""
        return {"step": "done"}

    async def pair_finish(self, code: str) -> None:
        raise error("no pairing")

    async def close(self) -> None:
        """Lets go of connections."""

    # TVs
    async def state(self) -> dict[str, Any]:
        raise NotImplementedError

    async def turn_on(self) -> None:
        if self.dev.get("mac"):
            await asyncio.to_thread(send_wol, self.dev["mac"])

    async def turn_off(self) -> None:
        raise NotImplementedError

    async def set_volume(self, level: float) -> None:
        """0–1. Only where the device can be set exactly."""

    async def set_muted(self, muted: bool) -> None:
        """Only where the device has it."""

    async def select_source(self, source: str) -> None:
        """Only where the device has inputs."""

    async def open_url(self, url: str) -> str | None:
        raise NotImplementedError

    async def press_ok(self) -> None:
        """The remote's OK (browsers only go full screen after a key)."""

    async def close_browser(self, snap: dict[str, Any] | None) -> None:
        """Closes the browser again (and goes back to what was showing, where the device can)."""

    # Speakers
    async def play(self, url: str, path: Path, volume: float | None) -> None:
        raise NotImplementedError


# ====================================================================== LG webOS
class WebOs(Driver):
    needs_pairing = True

    def __init__(self, *a: Any) -> None:
        super().__init__(*a)
        self._client = None

    async def _connect(self, timeout: float = 10):
        from aiowebostv import WebOsClient  # noqa: PLC0415

        if self._client is not None and self._client.is_connected():
            return self._client
        client = WebOsClient(self.host, self.dev["creds"].get("client_key"), connect_timeout=timeout)
        await client.connect()
        if client.client_key and client.client_key != self.dev["creds"].get("client_key"):
            self.dev["creds"]["client_key"] = client.client_key
            await self.save()
        macs = list(getattr(client, "mac_addresses", {}).values()) if hasattr(client, "mac_addresses") else []
        if macs and not self.dev.get("mac"):
            self.dev["mac"] = macs[0]
            await self.save()
        self._client = client
        return client

    async def pair_start(self) -> dict[str, Any]:
        # The TV asks to allow the connection; connect() waits for the answer.
        await self._connect(timeout=60)
        return {"step": "done"}

    async def close(self) -> None:
        if self._client is not None:
            with contextlib.suppress(Exception):
                await self._client.disconnect()
            self._client = None

    async def state(self) -> dict[str, Any]:
        try:
            c = await self._connect()
        except Exception:  # noqa: BLE001 – off, or not on the network
            return {"on": False}
        st = c.tv_state
        inputs = {i.get("appId"): i.get("label") for i in (st.inputs or {}).values() if isinstance(i, dict)}
        apps = {k: (v.get("title") if isinstance(v, dict) else str(v)) for k, v in (st.apps or {}).items()}
        current = st.current_app_id
        return {"on": bool(st.is_on), "app_id": current, "source": inputs.get(current) or apps.get(current),
                "volume": (st.volume / 100) if isinstance(st.volume, int) else None, "muted": st.muted,
                "sources": [x for x in inputs.values() if x] + sorted(x for x in apps.values() if x)}

    async def turn_on(self) -> None:
        await self.close()
        await super().turn_on()
        with contextlib.suppress(Exception):
            from aiowebostv import WebOsClient  # noqa: PLC0415

            client = WebOsClient(self.host, self.dev["creds"].get("client_key"))
            await client.turn_on([self.dev["mac"]] if self.dev.get("mac") else None)

    async def turn_off(self) -> None:
        c = await self._connect()
        await c.power_off()
        await self.close()

    async def set_volume(self, level: float) -> None:
        await (await self._connect()).set_volume(round(max(0.0, min(1.0, level)) * 100))

    async def set_muted(self, muted: bool) -> None:
        await (await self._connect()).set_mute(muted)

    async def select_source(self, source: str) -> None:
        c = await self._connect()
        for i in (c.tv_state.inputs or {}).values():
            if isinstance(i, dict) and i.get("label") == source:
                await c.set_input(i["id"])
                return
        for app_id, app in (c.tv_state.apps or {}).items():
            if isinstance(app, dict) and app.get("title") == source:
                await c.launch_app(app_id)
                return

    async def open_url(self, url: str) -> str | None:
        c = await self._connect()
        try:
            await c.launch_app_with_params(WEBOS_BROWSER, {"target": url})
        except Exception:  # noqa: BLE001 – older webOS: let the system pick the browser
            await c.request("system.launcher/open", {"target": url})
        return None

    async def press_ok(self) -> None:
        c = await self._connect()
        try:
            await c.button("ENTER")
        except Exception:  # noqa: BLE001
            await c.request("com.webos.service.ime/sendEnterKey")

    async def close_browser(self, snap: dict[str, Any] | None) -> None:
        with contextlib.suppress(Exception):
            await (await self._connect()).close_app(WEBOS_BROWSER)


# ====================================================================== Samsung Tizen
class Samsung(Driver):
    needs_pairing = True
    PORT = 8002

    def _remote(self):
        from samsungtvws.async_remote import SamsungTVWSAsyncRemote  # noqa: PLC0415

        return SamsungTVWSAsyncRemote(self.host, port=self.PORT, token=self.dev["creds"].get("token"), name=APP_NAME, timeout=10)

    async def _send(self, *keys: str) -> None:
        from samsungtvws.remote import SendRemoteKey  # noqa: PLC0415

        remote = self._remote()
        try:
            await remote.open()
            await self._keep_token(remote)
            for key in keys:
                await remote.send_command(SendRemoteKey.click(key))
                await asyncio.sleep(0.4)
        finally:
            with contextlib.suppress(Exception):
                await remote.close()

    async def _keep_token(self, remote) -> None:  # noqa: ANN001
        if remote.token and remote.token != self.dev["creds"].get("token"):
            self.dev["creds"]["token"] = remote.token
            await self.save()

    async def pair_start(self) -> dict[str, Any]:
        # The TV asks to allow "Bildschema"; the token arrives when it is allowed.
        from samsungtvws.async_remote import SamsungTVWSAsyncRemote  # noqa: PLC0415

        remote = SamsungTVWSAsyncRemote(self.host, port=self.PORT, token=None, name=APP_NAME, timeout=60)
        try:
            await remote.open()
            if not remote.token:
                raise error("The TV gave no token")
            await self._keep_token(remote)
        finally:
            with contextlib.suppress(Exception):
                await remote.close()
        return {"step": "done"}

    async def _info(self) -> dict[str, Any] | None:
        import aiohttp  # noqa: PLC0415
        from samsungtvws.async_rest import SamsungTVAsyncRest  # noqa: PLC0415

        try:
            async with aiohttp.ClientSession() as session:
                return await SamsungTVAsyncRest(self.host, session=session, timeout=4).rest_device_info()
        except Exception:  # noqa: BLE001
            return None

    async def state(self) -> dict[str, Any]:
        info = await self._info()
        device = (info or {}).get("device") or {}
        if not self.dev.get("mac") and device.get("wifiMac"):
            self.dev["mac"] = device["wifiMac"]
            await self.save()
        on = bool(info) and device.get("PowerState", "on") == "on"
        return {"on": on, "sources": ["TV", "HDMI"], "source": None, "app_id": None, "volume": None, "muted": None}

    async def turn_off(self) -> None:
        if (await self.state())["on"]:
            await self._send("KEY_POWER")

    async def select_source(self, source: str) -> None:
        await self._send("KEY_HDMI" if source.upper().startswith("HDMI") else "KEY_TV")

    async def open_url(self, url: str) -> str | None:
        from samsungtvws.remote import ChannelEmitCommand  # noqa: PLC0415

        remote = self._remote()
        try:
            await remote.open()
            await self._keep_token(remote)
            # Many Tizen TVs open the address given to the browser; others show the browser's start page.
            await remote.send_command(ChannelEmitCommand.launch_app(SAMSUNG_BROWSER, "NATIVE_LAUNCH", url))
        finally:
            with contextlib.suppress(Exception):
                await remote.close()
        return "samsung"

    async def press_ok(self) -> None:
        await self._send("KEY_ENTER")

    async def close_browser(self, snap: dict[str, Any] | None) -> None:
        with contextlib.suppress(Exception):
            await self._send("KEY_EXIT")


# ====================================================================== Android TV / Google TV
class AndroidTv(Driver):
    needs_pairing = True

    def __init__(self, *a: Any) -> None:
        super().__init__(*a)
        self._remote = None

    def _files(self) -> tuple[str, str]:
        self.folder.mkdir(parents=True, exist_ok=True)
        base = self.folder / re.sub(r"[^a-z0-9_]", "_", self.dev["entity"].split(".", 1)[-1])
        return str(base) + ".crt", str(base) + ".key"

    def _make(self):
        from androidtvremote2 import AndroidTVRemote  # noqa: PLC0415

        cert, key = self._files()
        return AndroidTVRemote(APP_NAME, cert, key, self.host)

    async def pair_start(self) -> dict[str, Any]:
        self._pairing = self._make()
        await self._pairing.async_generate_cert_if_missing()
        await self._pairing.async_start_pairing()
        return {"step": "code"}

    async def pair_finish(self, code: str) -> None:
        r = getattr(self, "_pairing", None)
        if r is None:
            raise error("start the pairing first")
        await r.async_finish_pairing(code.strip())
        self.dev["creds"]["paired"] = True
        await self.save()
        with contextlib.suppress(Exception):
            r.disconnect()

    async def _connect(self):
        if self._remote is not None:
            return self._remote
        remote = self._make()
        await remote.async_connect()
        self._remote = remote
        return remote

    async def close(self) -> None:
        if self._remote is not None:
            with contextlib.suppress(Exception):
                self._remote.disconnect()
            self._remote = None

    async def state(self) -> dict[str, Any]:
        try:
            r = await self._connect()
        except Exception:  # noqa: BLE001
            await self.close()
            return {"on": False}
        vol = r.volume_info or {}
        level = (vol.get("level", 0) / vol["max"]) if vol.get("max") else None
        return {"on": bool(r.is_on), "app_id": r.current_app, "source": r.current_app, "volume": level, "muted": vol.get("muted"), "sources": []}

    async def _key(self, key: str) -> None:
        r = await self._connect()
        try:
            r.send_key_command(key)
        except Exception:  # noqa: BLE001 – the connection went away: once more
            await self.close()
            (await self._connect()).send_key_command(key)

    async def turn_on(self) -> None:
        await super().turn_on()
        with contextlib.suppress(Exception):
            await self._key("WAKEUP")

    async def turn_off(self) -> None:
        await self._key("SLEEP")

    async def set_muted(self, muted: bool) -> None:
        st = await self.state()
        if st.get("muted") is not None and bool(st["muted"]) != muted:
            await self._key("VOLUME_MUTE")

    async def open_url(self, url: str) -> str | None:
        r = await self._connect()
        r.send_launch_app_command(url)
        return None

    async def press_ok(self) -> None:
        await self._key("DPAD_CENTER")

    async def close_browser(self, snap: dict[str, Any] | None) -> None:
        app = (snap or {}).get("app_id")
        if app and app != (snap or {}).get("browser_app") and re.fullmatch(r"[A-Za-z0-9_.]+", app):
            (await self._connect()).send_launch_app_command(app)  # back to the app that was showing
        else:
            await self._key("HOME")


# ====================================================================== speakers
async def duration(path: Path) -> float:
    """The clip's length in seconds (ffprobe), 10 if unknown."""
    probe = shutil.which("ffprobe")
    if probe:
        proc = await asyncio.create_subprocess_exec(probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path),
                                                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        out, _ = await proc.communicate()
        with contextlib.suppress(ValueError):
            return float(out.decode().strip())
    return 10.0


class Cast(Driver):
    kind = "speaker"

    async def play(self, url: str, path: Path, volume: float | None) -> None:
        import pychromecast  # noqa: PLC0415

        def run() -> None:
            cast = pychromecast.get_chromecast_from_host(
                (self.host, int(self.dev.get("port") or 8009), uuid.UUID(self.dev["uid"]) if _is_uuid(self.dev.get("uid")) else uuid.uuid4(),
                 self.dev.get("model") or None, self.dev.get("name")), tries=2, timeout=10)
            try:
                cast.wait(timeout=10)
                if volume is not None:
                    cast.set_volume(max(0.0, min(1.0, volume)))
                mime = "audio/mpeg" if path.suffix.lower() == ".mp3" else "audio/wav" if path.suffix.lower() == ".wav" else "audio/ogg" if path.suffix.lower() == ".ogg" else "audio/mp4"
                cast.media_controller.play_media(url, mime, title=APP_NAME, stream_type="BUFFERED")
                cast.media_controller.block_until_active(timeout=10)
            finally:
                cast.disconnect(timeout=5)

        await asyncio.to_thread(run)

    async def state(self) -> dict[str, Any]:
        return {"on": True}


def _is_uuid(value: Any) -> bool:
    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False


class Sonos(Driver):
    """Plays the clip and puts back what was playing (as Home Assistant's "announce")."""

    kind = "speaker"

    async def play(self, url: str, path: Path, volume: float | None) -> None:
        length = await duration(path)

        def run() -> None:
            import soco  # noqa: PLC0415
            from soco.snapshot import Snapshot  # noqa: PLC0415

            speaker = soco.SoCo(self.host)
            target = speaker.group.coordinator if speaker.group else speaker
            snap = Snapshot(target)
            snap.snapshot()
            try:
                if volume is not None:
                    target.volume = round(max(0.0, min(1.0, volume)) * 100)
                target.play_uri(url, title=APP_NAME)
                time.sleep(length + 1.0)
            finally:
                snap.restore(fade=False)

        await asyncio.to_thread(run)

    async def state(self) -> dict[str, Any]:
        return {"on": True}


class AirPlay(Driver):
    """AirPlay 1 and 2 with Music Assistant's cliairplay (one process per clip). Apple TV may need a PIN
    pairing; HomePods and most AirPlay 2 speakers pair on their own (transient pairing)."""

    kind = "speaker"

    def __init__(self, *a: Any, dacp: str = "") -> None:
        super().__init__(*a)
        self.dacp = dacp

    @staticmethod
    def available() -> bool:
        return os.access(CLIAIRPLAY, os.X_OK)

    def _args(self) -> list[str]:
        d = self.dev
        txt = " ".join(f"{k}={v}" for k, v in (d.get("txt") or {}).items() if v is not None and not re.search(r"\s", f"{k}{v}"))
        raop = d.get("raop") or {}
        rtxt = raop.get("txt") or {}
        if txt and not ((d.get("txt") or {}).get("features") or (d.get("txt") or {}).get("ft")) and rtxt.get("ft"):
            txt = f"{txt} ft={rtxt['ft']}"
        args = ["--protocol", "auto" if raop else "airplay2", "--dacp", self.dacp, "--client-name", APP_NAME]
        if d.get("txt"):
            args += ["--port", str(d.get("port") or 7000), "--name", d.get("name") or APP_NAME]
        elif raop:
            args += ["--port", str(raop.get("port") or 5000)]
        if raop:
            if raop.get("name"):
                args += ["--udn", raop["name"]]
            for prop in ("et", "am", "pk", "pw", "cn"):
                if rtxt.get(prop):
                    args += [f"--{prop}", rtxt[prop]]
            if rtxt.get("md") is not None:
                args += ["--md", rtxt.get("md") or ""]
        if txt:
            args += ["--txt", txt]
        if (creds := d["creds"].get("airplay")) and len(creds) == 192:
            args += ["--auth", creds]
        if d["creds"].get("password"):
            args += ["--password", d["creds"]["password"]]
        return args

    async def pair_start(self) -> dict[str, Any]:
        """PIN pairing (Apple TV): the device shows a PIN, which cliairplay reads on stdin."""
        if not self.available():
            raise error("cliairplay is missing (run: sudo bildschema update)")
        self._pair = await asyncio.create_subprocess_exec(
            CLIAIRPLAY, "--pair-setup", "--port", str(self.dev.get("port") or 7000), "--dacp", self.dacp, "--client-name", APP_NAME, self.host,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        # Wait for the prompt (or an early failure).
        try:
            while True:
                line = await asyncio.wait_for(self._pair.stderr.readline(), 30)
                if not line:
                    raise error("the device did not ask for a PIN")
                if b"PIN" in line:
                    return {"step": "code"}
        except TimeoutError as err:
            self._pair.kill()
            raise error("no answer from the device") from err

    async def pair_finish(self, code: str) -> None:
        p = getattr(self, "_pair", None)
        if p is None:
            raise error("start the pairing first")
        out, err = await asyncio.wait_for(p.communicate((code.strip() + "\n").encode()), 60)
        m = re.search(rb"CREDENTIALS:\s*([0-9a-fA-F]{192})", out)
        if not m:
            raise error((err.decode(errors="replace").strip().splitlines() or ["pairing failed"])[-1])
        self.dev["creds"]["airplay"] = m.group(1).decode()
        await self.save()

    async def play(self, url: str, path: Path, volume: float | None) -> None:
        if not self.available():
            raise error("cliairplay is missing (run: sudo bildschema update)")
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise error("ffmpeg is missing")
        dec = await asyncio.create_subprocess_exec(ffmpeg, "-v", "error", "-i", str(path), "-f", "s16le", "-ar", "44100", "-ac", "2", "-",
                                                   stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        pcm, _ = await dec.communicate()
        if not pcm:
            raise error("the sound could not be decoded")
        seconds = len(pcm) / (44100 * 4)
        with tempfile.TemporaryDirectory(prefix="bildschema-ap-") as tmp:
            pipe = Path(tmp) / "cmd"
            os.mkfifo(pipe)
            args = [CLIAIRPLAY, *self._args(), "--cmdpipe", str(pipe)]
            if volume is not None:
                args += ["--volume", str(round(max(0.0, min(1.0, volume)) * 100))]
            proc = await asyncio.create_subprocess_exec(*args, self.host, stdin=asyncio.subprocess.PIPE,
                                                        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            lines: asyncio.Queue[str] = asyncio.Queue()
            log: list[str] = []

            async def read(stream) -> None:  # noqa: ANN001
                while line := await stream.readline():
                    text = line.decode(errors="replace").strip()
                    log.append(text)
                    await lines.put(text)

            readers = [asyncio.create_task(read(proc.stdout)), asyncio.create_task(read(proc.stderr))]

            async def feed() -> None:
                # The audio goes on stdin; written alongside, whatever the binary opens first.
                with contextlib.suppress(Exception):
                    proc.stdin.write(pcm)
                    await proc.stdin.drain()
                    proc.stdin.close()

            readers.append(asyncio.create_task(feed()))
            # The command pipe can be opened for writing once the binary has opened it for reading.
            fd = None
            for _ in range(200):
                try:
                    fd = os.open(pipe, os.O_WRONLY | os.O_NONBLOCK)
                    break
                except OSError:
                    if proc.returncode is not None:
                        break
                    await asyncio.sleep(0.1)
            if fd is None:
                for r in readers:
                    r.cancel()
                with contextlib.suppress(ProcessLookupError):
                    proc.kill()
                raise error("AirPlay: " + (log[-1] if log else "cliairplay did not start"))
            os.set_blocking(fd, True)
            cmd = os.fdopen(fd, "w")
            try:
                async def wait_for(word: str, timeout: float) -> str:
                    end = time.monotonic() + timeout
                    while (left := end - time.monotonic()) > 0:
                        text = await asyncio.wait_for(lines.get(), left)
                        if "[ERROR]" in text or "error code=" in text:
                            raise error(f"AirPlay: {text}")
                        if word in text:
                            return text
                    raise TimeoutError(word)

                await wait_for("[STATUS] audio", 20)
                cmd.write("START_UNIX_MS=0\nACTION=START\n")
                cmd.flush()
                started = await wait_for("[STATUS] started", 15)
                m = re.search(r"at_unix_ms=(\d+)", started)
                at = int(m.group(1)) / 1000 if m else time.time()
                await asyncio.sleep(max(0.0, at - time.time()) + seconds + 0.5)
                cmd.write("ACTION=STOP\n")
                cmd.flush()
                with contextlib.suppress(TimeoutError, Exception):
                    await wait_for("[STATUS] stopped", 5)
            except TimeoutError as err:
                raise error("AirPlay: no answer from the speaker (" + (log[-1] if log else "–") + ")") from err
            finally:
                with contextlib.suppress(Exception):
                    cmd.close()
                if proc.returncode is None:
                    with contextlib.suppress(ProcessLookupError):
                        proc.terminate()
                    with contextlib.suppress(Exception):
                        await asyncio.wait_for(proc.wait(), 5)
                for r in readers:
                    r.cancel()

    async def state(self) -> dict[str, Any]:
        return {"on": True}


DRIVERS: dict[str, type[Driver]] = {"webos": WebOs, "samsung": Samsung, "android": AndroidTv, "cast": Cast, "sonos": Sonos, "airplay": AirPlay}
# As Home Assistant names the integrations (the panel goes by these).
HA_PLATFORM = {"webos": "webostv", "samsung": "samsungtv", "android": "androidtv_remote", "cast": "cast", "sonos": "sonos", "airplay": "airplay"}
TV_PLATFORMS = ("webos", "samsung", "android")
