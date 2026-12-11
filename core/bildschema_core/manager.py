"""Storage, pictures, calendar lookups and the schedule shown on the display."""

from __future__ import annotations

import asyncio
import base64
import binascii
import copy
import logging
import re
import secrets
import shutil
import time
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from .clock import callback, dt_util
from .errors import BildschemaError, error
from .platform import Platform


from .const import (
    BUILTIN_SOUNDS,
    CALENDAR_ALERT_SECONDS,
    DEFAULT_SETTINGS,
    DOMAIN,
    DISPLAY_LOOKAHEAD_HOURS,
    DISPLAY_LOOKBACK_HOURS,
    EVENT_CACHE_SECONDS,
    IMAGE_DIR,
    IMAGE_TYPES,
    MAX_IMAGE_BYTES,
    SOUND_DIR,
    SOUND_MIME,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .i18n import tr
from .screens import TV_TYPES, show_before
from .sound_cues import cue_times, fill

_LOGGER = logging.getLogger(__name__)


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _norm(text: str | None) -> str:
    return " ".join((text or "").split()).casefold()


def _to_dt(value: Any) -> datetime | None:
    """Calendar start/end to an aware datetime; None for all-day events."""
    if isinstance(value, datetime):
        return dt_util.as_local(value) if value.tzinfo else value.replace(tzinfo=dt_util.get_default_time_zone())
    if isinstance(value, date):
        return None
    if isinstance(value, str) and "T" in value:
        parsed = dt_util.parse_datetime(value)
        if parsed is None:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
        return dt_util.as_local(parsed)
    return None


def _shrink_image(raw: bytes, max_side: int = 1024) -> tuple[bytes, str]:
    """Big photos are shrunk (like uploads in the panel); without Pillow the file is kept as it is."""
    import io  # noqa: PLC0415

    try:
        from PIL import Image, ImageOps  # noqa: PLC0415
    except ImportError:
        Image = None  # noqa: N806
    if Image is not None:
        try:
            src = Image.open(io.BytesIO(raw))
            if getattr(src, "is_animated", False):
                return _shrink_animated(src, raw)
            img = ImageOps.exif_transpose(src)
            img.thumbnail((max_side, max_side))
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA")
            out = io.BytesIO()
            img.save(out, "WEBP", quality=85)
            return out.getvalue(), "webp"
        except Exception:  # noqa: BLE001 – fall back to the original file
            pass
    head = raw[:12]
    if head.startswith(b"\xff\xd8"):
        return raw, "jpg"
    if head.startswith(b"\x89PNG"):
        return raw, "png"
    if head.startswith(b"GIF8"):
        return raw, "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return raw, "webp"
    raise error("Unsupported picture format")


def _shrink_animated(src, raw: bytes, max_side: int = 800) -> tuple[bytes, str]:
    """Moving pictures keep every frame. Small ones are kept exactly as they are; big ones are
    scaled down frame by frame and saved as GIF (which every browser, also on old TVs, can show)."""
    import io  # noqa: PLC0415

    from PIL import ImageSequence  # noqa: PLC0415

    scale = min(1.0, max_side / max(src.size))
    if scale >= 1 and raw[:4] == b"GIF8" and len(raw) <= 8 * 1024 * 1024:
        return raw, "gif"
    size = (max(1, round(src.size[0] * scale)), max(1, round(src.size[1] * scale)))
    frames, durations = [], []
    for frame in ImageSequence.Iterator(src):
        rgba = frame.convert("RGBA")
        frames.append(rgba.resize(size) if size != src.size else rgba)
        durations.append(int(frame.info.get("duration", src.info.get("duration", 100)) or 100))
    out = io.BytesIO()
    frames[0].save(out, "GIF", save_all=True, append_images=frames[1:], duration=durations,
                   loop=src.info.get("loop", 0), disposal=2, optimize=False)
    return out.getvalue(), "gif"


def _inspect_image(path: Path) -> tuple[int, bool]:
    """(number of frames, has a see-through background). Pictures with a transparent
    background (emoji, cut-outs) get no blurred "glass" behind them."""
    try:
        from PIL import Image  # noqa: PLC0415

        with Image.open(path) as img:
            frames = int(getattr(img, "n_frames", 1) or 1)
            small = img.convert("RGBA")
            small.thumbnail((96, 96))
            alpha = small.getchannel("A")
            w, h = alpha.size
            # A see-through corner means the picture isn't a full rectangle (a cut-out, an emoji,
            # rounded corners …): no blurred glass behind it.
            corners = [alpha.getpixel((x, y)) for x in (0, w - 1) for y in (0, h - 1)]
            if min(corners) < 128:
                return frames, True
            see_through = sum(1 for a in alpha.getdata() if a < 128)
            return frames, see_through > w * h * 0.02
    except Exception:  # noqa: BLE001
        return 1, False


def _count_frames(path: Path) -> int:
    try:
        from PIL import Image  # noqa: PLC0415

        with Image.open(path) as img:
            return int(getattr(img, "n_frames", 1) or 1)
    except Exception:  # noqa: BLE001
        return 1




def _make_glass(src: Path, frame: int, p: dict[str, float]) -> bytes:
    """The blurred "glass" behind a picture, made here instead of in the browsers (a TV or a Raspberry Pi 3 has
    a hard time blurring a canvas): the picture where it is shown in its box, its outermost edge pixels drawn out
    to the box's edges, blurred and a little more colourful. Covers 106 % of the box, like the display page's CSS.
    p: ar = box height/width, ex/ey/ew/eh = where the picture's area is in the box (fractions), x/y = focus point (%),
    z = zoom, b = blur radius as a fraction of the box's width, w = width in pixels (about a tenth of the box: it is
    blurred anyway, the browser only scales it up)."""
    import io  # noqa: PLC0415

    from PIL import Image, ImageEnhance, ImageFilter  # noqa: PLC0415

    with Image.open(src) as img:
        img.seek(max(0, min(frame, int(getattr(img, "n_frames", 1) or 1) - 1)))
        pic = img.convert("RGB")
    cw = int(p.get("w") or 96)
    pic.thumbnail((cw * 3, cw * 3))
    iw, ih = pic.size
    bw, bh = 1.0, p["ar"]
    ch = max(8, round(cw * bh))
    ex, ey, ew, eh = p["ex"] * bw, p["ey"] * bh, p["ew"] * bw, p["eh"] * bh
    k = min(ew / iw, eh / ih)
    w, h = iw * k, ih * k
    fx, fy, z = p["x"] / 100, p["y"] / 100, p["z"] or 1
    left, top = ex + (ew - w) * fx, ey + (eh - h) * fy
    ox, oy = ex + ew * fx, ey + eh * fy
    left, top, w, h = ox + (left - ox) * z, oy + (top - oy) * z, w * z, h * z
    sx, sy = cw / (bw * 1.06), ch / (bh * 1.06)
    L, T, W, H = (left + bw * 0.03) * sx, (top + bh * 0.03) * sy, w * sx, h * sy
    R, B = L + W, T + H
    out = Image.new("RGB", (cw, ch))
    cov = max(cw / iw, ch / ih)
    out.paste(pic.resize((max(1, round(iw * cov)), max(1, round(ih * cov)))), (round((cw - iw * cov) / 2), round((ch - ih * cov) / 2)))
    e = max(1, round(min(iw, ih) * 0.015))

    def put(box: tuple[int, int, int, int], x0: float, y0: float, x1: float, y1: float) -> None:
        tw, th = round(x1) - round(x0), round(y1) - round(y0)
        if tw > 0 and th > 0:
            out.paste(pic.crop(box).resize((tw, th)), (round(x0), round(y0)))

    put((0, 0, iw, ih), L, T, R, B)
    if L > 0:
        put((0, 0, e, ih), 0, T, L + 1, B)
    if R < cw:
        put((iw - e, 0, iw, ih), R - 1, T, cw, B)
    if T > 0:
        put((0, 0, iw, e), L, 0, R, T + 1)
    if B < ch:
        put((0, ih - e, iw, ih), L, B - 1, R, ch)
    if L > 0 and T > 0:
        put((0, 0, e, e), 0, 0, L + 1, T + 1)
    if R < cw and T > 0:
        put((iw - e, 0, iw, e), R - 1, 0, cw, T + 1)
    if L > 0 and B < ch:
        put((0, ih - e, e, ih), 0, B - 1, L + 1, ch)
    if R < cw and B < ch:
        put((iw - e, ih - e, iw, ih), R - 1, B - 1, cw, ch)
    soft = out.filter(ImageFilter.GaussianBlur(max(0.6, p["b"] * cw)))
    # The drawn-out edge rows mix more the further they are from the picture: a much more blurred copy is blended
    # in, from nothing at the picture's edge to all of it a quarter of the box away (no streaks beside a narrow picture).
    if L > 0 or T > 0 or R < cw or B < ch:
        strong = out.filter(ImageFilter.GaussianBlur(max(2.0, cw * 0.12)))
        ramp = max(1.0, cw * 0.25)
        mask = Image.new("L", (cw, ch))
        mask.putdata([min(255, int(255 * (max(L - x, 0, x - R) ** 2 + max(T - y, 0, y - B) ** 2) ** 0.5 / ramp))
                      for y in range(ch) for x in range(cw)])
        soft = Image.composite(strong, soft, mask)
    out = ImageEnhance.Color(soft).enhance(1.1)
    buf = io.BytesIO()
    out.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def _make_still(src: Path, dest: Path | None, frame: int, max_side: int | None) -> bytes:
    import io  # noqa: PLC0415

    from PIL import Image  # noqa: PLC0415

    with Image.open(src) as img:
        frame = max(0, min(frame, int(getattr(img, "n_frames", 1) or 1) - 1))
        img.seek(frame)
        still = img.convert("RGBA")
    if max_side:
        still.thumbnail((max_side, max_side))
    out = io.BytesIO()
    still.save(out, "WEBP", quality=88)
    data = out.getvalue()
    if dest is not None:
        dest.write_bytes(data)
    return data


AGENDA_MANUAL_HOURS = 24


def agenda_key(routine_id: str, start: datetime) -> str:
    return f"{routine_id}|{int(start.timestamp())}"


def _drop_step_light(routine: dict[str, Any]) -> bool:
    """Before 0.0.100 the wake-up light was set per step (+ "keep the morning light on"); now it is the routine's
    "Light". The old settings are not carried over (the user chose to set it up again)."""
    changed = "keep_light" in routine
    routine.pop("keep_light", None)
    for step in routine.get("steps") or []:
        changed = step.pop("light", None) is not None or changed
    return changed


def run_key(inst: dict[str, Any]) -> str:
    """A scheduled run of a routine (to remember that it was stopped)."""
    return agenda_key(inst["routine"]["id"], inst["start"])


def _key_time(key: str) -> float:
    try:
        return float(key.rsplit("|", 1)[1])
    except (IndexError, ValueError):
        return 0.0


def _ms(value: datetime) -> int:
    return int(value.timestamp() * 1000)


class BildschemaManager:
    """Holds routines, pictures and settings, and works out what the display shows."""

    def __init__(self, platform: Platform) -> None:
        self.p = platform
        self._store = platform.store(STORAGE_KEY, STORAGE_VERSION)
        self.routines: list[dict[str, Any]] = []
        self.images: list[dict[str, Any]] = []
        self.settings: dict[str, Any] = dict(DEFAULT_SETTINGS)
        self.override: dict[str, Any] | None = None  # {"routine": id, "start": epoch seconds}
        self.skipped: list[str] = []
        self.image_dir = Path(platform.path(IMAGE_DIR))
        self.sounds: list[dict[str, Any]] = []
        self._temp_sounds: dict[str, tuple[Path, float]] = {}  # recordings played without saving: id -> (file, monotonic)
        self.sound_dir = Path(platform.path(SOUND_DIR))
        self.builtin_dir = Path(__file__).parent / "sounds"
        self._calendar_failing_since: float | None = None
        self._events: list[dict[str, Any]] = []
        self._events_at = float("-inf")  # (not 0: monotonic time can be under a minute just after boot)
        self._events_error: str | None = None
        self.server_status: dict[str, Any] = {"running": False, "error": None, "url": None, "https": {"running": False, "error": None}}
        self._listeners: list[Callable[[], None]] = []
        # Agendas (routines without time): ticked-off steps and closed runs, per run ("<id>|<start>").
        self._agenda_store = platform.store(f"{DOMAIN}.agenda", 1)
        self.agenda_done: dict[str, list[str]] = {}
        self.agenda_closed: list[str] = []

    # ------------------------------------------------------------------ storage
    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.routines = data.get("routines", [])
        self.images = data.get("images", [])
        self.sounds = data.get("sounds", [])
        stored = data.get("settings", {})
        self.settings = {**DEFAULT_SETTINGS, **stored}
        # Before 0.0.29 the port served either HTTP or HTTPS. Keep an HTTPS-only setup working as before.
        if stored.get("https") and "https_port" not in stored:
            self.settings.update(http=False, https_port=self.settings["port"])
        self.override = data.get("override")
        self.skipped = list(data.get("skipped") or [])  # scheduled runs stopped by hand ("routine id|start")
        agenda = await self._agenda_store.async_load() or {}
        self.agenda_done = agenda.get("done", {})
        self.agenda_closed = agenda.get("closed", [])
        if not self.settings.get("key"):
            self.settings["key"] = secrets.token_urlsafe(12)
        await self.p.run(self.image_dir.mkdir, 0o755, True, True)
        await self.p.run(self.sound_dir.mkdir, 0o755, True, True)
        # Recordings that were only played (left from before a restart).
        await self.p.run(lambda: [f.unlink(missing_ok=True) for f in self.sound_dir.glob("rec-*")])
        # Older versions chose routines per screen; now each routine chooses its screens.
        changed = False
        for routine in self.routines:
            changed = _drop_step_light(routine) or changed
        screens = self.settings.get("screens") or []
        if any(sc.get("routines") for sc in screens):
            for routine in self.routines:
                if routine.get("screens") is None:
                    routine["screens"] = [sc["id"] for sc in screens if not sc.get("routines") or routine["id"] in sc["routines"]]
            for sc in screens:
                sc["routines"] = []
            changed = True
        # Pictures from older versions: find out which ones move.
        for image in self.images:
            if (image.get("checked", 0) < 2 or "frames" not in image) and (path := self.image_path(image["id"])):
                image["frames"], image["transparent"] = await self.p.run(_inspect_image, path)
                image["checked"] = 2  # version of the check above
                changed = True
        if changed:
            await self._store.async_save(
                {"routines": self.routines, "images": self.images, "sounds": self.sounds, "settings": self.settings, "override": self.override,
                 "skipped": self.skipped}
            )

    async def async_save(self) -> None:
        await self._store.async_save(
            {
                "routines": self.routines,
                "images": self.images,
                "sounds": self.sounds,
                "settings": self.settings,
                "override": self.override,
                "skipped": self.skipped,
            }
        )
        self._events_at = float("-inf")  # routines/calendar may have changed: refresh matches
        for listener in list(self._listeners):
            listener()

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def export(self) -> dict[str, Any]:
        return {
            "routines": copy.deepcopy(self.routines),
            "images": copy.deepcopy(self.images),
            "sounds": self.sound_list(),
            "settings": dict(self.settings),
            "override": self.override,
            "server": dict(self.server_status),
            # Runs now and today (from the last calendar read), so the panel can offer "stop".
            "runs": [
                {"routine": i["routine"]["id"], "start": _ms(i["start"]), "end": _ms(i["end"]), "manual": i["manual"]}
                for i in self._instances(self._events)
                if i["end"] > dt_util.utcnow() and i["start"] < dt_util.utcnow() + timedelta(days=1)
            ],
        }

    # ------------------------------------------------------------------ routines
    def routine(self, routine_id: str) -> dict[str, Any] | None:
        return next((r for r in self.routines if r["id"] == routine_id), None)

    def match_routine(self, summary: str | None) -> dict[str, Any] | None:
        """The routine an event belongs to: same name, or the longest routine name found in the title."""
        title = _norm(summary)
        if not title:
            return None
        for routine in self.routines:
            if _norm(routine.get("name")) == title:
                return routine
        best = None
        for routine in self.routines:
            name = _norm(routine.get("name"))
            if name and name in title and (best is None or len(name) > len(_norm(best["name"]))):
                best = routine
        return best

    async def async_set_routines(self, routines: list[dict[str, Any]]) -> None:
        for routine in routines:
            routine["id"] = routine.get("id") or _new_id()
            _drop_step_light(routine)
            for step in routine.get("steps", []):
                step["id"] = step.get("id") or _new_id()
        self.routines = routines
        if self.override and not self.routine(self.override["routine"]):
            self.override = None
        await self.async_save()

    # ------------------------------------------------------------------ pictures
    def image_path(self, image_id: str) -> Path | None:
        image = next((i for i in self.images if i["id"] == image_id), None)
        if not image:
            return None
        return self.image_dir / f"{image['id']}.{image['ext']}"

    def _decode(self, data_url: str, types: dict[str, str], max_bytes: int) -> tuple[str, bytes]:
        try:
            header, payload = data_url.split(",", 1)
            mime = header.split(":", 1)[1].split(";", 1)[0].lower()
        except (ValueError, IndexError) as err:
            raise error(tr(self.p.language, "Filen kunde inte läsas")) from err
        if mime not in types:
            raise error(tr(self.p.language, "Filtypen stöds inte"))
        try:
            raw = base64.b64decode(payload, validate=True)
        except (binascii.Error, ValueError) as err:
            raise error(tr(self.p.language, "Filen kunde inte läsas")) from err
        if len(raw) > max_bytes:
            raise error(tr(self.p.language, "Filen är för stor (max {mb} MB)", mb=max_bytes // 1048576))
        return types[mime], raw

    async def async_add_image(self, name: str, data_url: str) -> dict[str, Any]:
        ext, raw = self._decode(data_url, IMAGE_TYPES, MAX_IMAGE_BYTES)
        image = {"id": _new_id(), "ext": ext, "name": (name or "").strip()[:80]}
        path = self.image_dir / f"{image['id']}.{image['ext']}"
        await self.p.run(path.write_bytes, raw)
        image["frames"], image["transparent"] = await self.p.run(_inspect_image, path)
        image["checked"] = 2
        self.images.append(image)
        await self.async_save()
        return image

    async def async_import_media(self, media_id: str, name: str, refresh_token_id: str | None) -> dict[str, Any]:
        """Copy a picture from Home Assistant's media library into Bildschema's own picture library
        (the display page has no HA login, so it can't read the media library itself)."""
        raw = await self._read_media(media_id, refresh_token_id)
        if len(raw) > 25 * 1024 * 1024:
            raise error(tr(self.p.language, "Filen är för stor (max {mb} MB)", mb=25))
        data, ext = await self.p.run(_shrink_image, raw)
        image = {"id": _new_id(), "ext": ext, "name": (name or "").strip()[:80]}
        path = self.image_dir / f"{image['id']}.{ext}"
        await self.p.run(path.write_bytes, data)
        image["frames"], image["transparent"] = await self.p.run(_inspect_image, path)
        image["checked"] = 2
        self.images.append(image)
        await self.async_save()
        return image

    async def async_add_image_bytes(self, raw: bytes, name: str, photo: bool = False) -> dict[str, Any]:
        """An uploaded picture file (moving GIFs, which the panel can't shrink itself, and photos for
        the photo frame, which are kept bigger: they fill a whole screen)."""
        data, ext = await self.p.run(_shrink_image, raw, 1920 if photo else 1024)
        image = {"id": _new_id(), "ext": ext, "name": (name or "").strip()[:80]}
        if photo:
            image["photo"] = True
        path = self.image_dir / f"{image['id']}.{ext}"
        await self.p.run(path.write_bytes, data)
        image["frames"], image["transparent"] = await self.p.run(_inspect_image, path)
        image["checked"] = 2
        self.images.append(image)
        await self.async_save()
        return image

    async def _read_media(self, media_id: str, refresh_token_id: str | None) -> bytes:
        prefix = "media-source://media_source/"
        if media_id.startswith(prefix):
            # Local media folders: read the file directly.
            dir_id, _, rel = media_id[len(prefix):].partition("/")
            base = self.p.media_dirs.get(dir_id)
            if base:
                base_path = Path(base).resolve()
                path = (base_path / rel).resolve()
                if base_path in path.parents and await self.p.run(path.is_file):
                    return await self.p.run(path.read_bytes)
        # Any other media source (e.g. a photo integration): the platform fetches it.
        try:
            return await self.p.fetch_media(media_id, refresh_token_id)
        except Exception as err:  # noqa: BLE001
            raise error(tr(self.p.language, "Bilden kunde inte hämtas: {err}", err=err)) from err

    # ------------------------------------------------------------------ sounds
    def sound_list(self) -> list[dict[str, Any]]:
        sv = (self.p.language or "").lower().startswith("sv")
        out = [{"id": sid, "name": names[0] if sv else names[1], "builtin": True} for sid, names in BUILTIN_SOUNDS.items()]
        out += [{"id": s["id"], "name": s["name"], "builtin": False} for s in self.sounds]
        return out

    def sound_path(self, sound_id: str | None) -> Path | None:
        if not sound_id:
            return None
        if sound_id in BUILTIN_SOUNDS:
            return self.builtin_dir / BUILTIN_SOUNDS[sound_id][2]
        if sound_id in self._temp_sounds:
            return self._temp_sounds[sound_id][0]
        sound = next((s for s in self.sounds if s["id"] == sound_id), None)
        return self.sound_dir / f"{sound['id']}.{sound['ext']}" if sound else None

    async def async_import_sound(self, src: Path, name: str) -> dict[str, Any]:
        """Add an uploaded clip. With ffmpeg it is converted to mp3 with an even loudness
        (any audio or video format works); without ffmpeg only common audio formats are kept as they are."""
        sound_id = _new_id()
        ext = await self._convert_sound(src, sound_id)
        sound = {"id": sound_id, "ext": ext, "name": (name or "").strip()[:80] or ext}
        self.sounds.append(sound)
        await self.async_save()
        return sound

    def recording_name(self) -> str:
        """The next free "Recording N" (a recording saved without a name)."""
        base = tr(self.p.language, "Inspelning")
        used = {int(m.group(1)) for s in self.sounds if (m := re.fullmatch(re.escape(base) + r" (\d+)", s["name"]))}
        n = 1
        while n in used:
            n += 1
        return f"{base} {n}"

    async def async_temp_sound(self, src: Path) -> str:
        """A recording that is played once without being saved: kept for an hour (not listed, not backed up)."""
        now = time.monotonic()
        for sid, (path, at) in list(self._temp_sounds.items()):
            if now - at > 3600:
                del self._temp_sounds[sid]
                await self.p.run(lambda pth=path: pth.unlink(missing_ok=True))
        sound_id = "rec-" + _new_id()
        ext = await self._convert_sound(src, sound_id)
        self._temp_sounds[sound_id] = (self.sound_dir / f"{sound_id}.{ext}", now)
        return sound_id

    async def _convert_sound(self, src: Path, sound_id: str) -> str:
        """Converts (ffmpeg) or copies a clip to the sound folder as <sound_id>.<ext>; returns the ext."""
        ffmpeg = await self.p.run(self.p.find_ffmpeg)
        try:
            if ffmpeg:
                dest = self.sound_dir / f"{sound_id}.mp3"
                proc = await asyncio.create_subprocess_exec(
                    ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-vn", "-t", "600",
                    "-ac", "2", "-ar", "44100", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-codec:a", "libmp3lame", "-b:a", "160k", str(dest),
                    stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
                )
                _, err = await asyncio.wait_for(proc.communicate(), 120)
                if proc.returncode != 0 or not await self.p.run(dest.exists):
                    await self.p.run(lambda: dest.unlink(missing_ok=True))
                    raise error(tr(self.p.language, "Ljudet kunde inte konverteras: {err}", err=(err or b"").decode(errors="replace").strip()[-300:]))
                ext = "mp3"
            else:
                ext = src.suffix.lower().lstrip(".")
                if ext not in SOUND_MIME:
                    raise error(tr(self.p.language, "Filtypen stöds inte utan ffmpeg (använd mp3, wav, ogg eller m4a)"))
                await self.p.run(shutil.copyfile, src, self.sound_dir / f"{sound_id}.{ext}")
        except asyncio.TimeoutError as err:
            raise error(tr(self.p.language, "Ljudet kunde inte konverteras: {err}", err="timeout")) from err
        return ext

    async def async_delete_sound(self, sound_id: str) -> None:
        path = self.sound_path(sound_id)
        if path is None or sound_id in BUILTIN_SOUNDS:
            raise error(tr(self.p.language, "Ljudet finns inte"))
        self.sounds = [s for s in self.sounds if s["id"] != sound_id]
        for routine in self.routines:
            for cue in (routine.get("sound") or {}).get("cues", {}).values():
                if cue.get("sound") == sound_id:
                    cue["sound"] = "builtin:pling"
        await self.p.run(lambda: path.unlink(missing_ok=True))
        await self.async_save()

    async def async_delete_image(self, image_id: str) -> None:
        path = self.image_path(image_id)
        if path is None:
            raise error(tr(self.p.language, "Bilden finns inte"))
        self.images = [i for i in self.images if i["id"] != image_id]
        for routine in self.routines:
            for step in routine.get("steps", []):
                if step.get("image") == image_id:
                    step["image"] = None
        def remove() -> None:
            path.unlink(missing_ok=True)
            for still in self.image_dir.glob(f"{image_id}.still*"):
                still.unlink(missing_ok=True)

        await self.p.run(remove)
        await self.async_save()

    # ------------------------------------------------------------------ still frames of moving pictures
    def _image_meta(self, image_id: str | None) -> dict[str, Any]:
        return next((i for i in self.images if i["id"] == image_id), None) or {}

    def frames(self, image_id: str | None) -> int:
        image = next((i for i in self.images if i["id"] == image_id), None)
        return int((image or {}).get("frames") or 1)

    async def async_still_path(self, image_id: str, frame: int) -> Path | None:
        """A still picture of one frame of a moving picture (made once, then kept)."""
        src = self.image_path(image_id)
        if src is None:
            return None
        frame = max(0, min(int(frame), self.frames(image_id) - 1))
        dest = self.image_dir / f"{image_id}.still{frame}.webp"
        if not await self.p.run(dest.exists):
            await self.p.run(_make_still, src, dest, frame, None)
        return dest

    async def async_glass(self, image_id: str, frame: int, params: dict[str, float]) -> bytes | None:
        """The pre-made blurred "glass" for a picture in a box (kept in memory, the newest 300)."""
        src = self.image_path(image_id)
        if src is None:
            return None
        key = (image_id, frame, tuple(sorted(params.items())))
        cache = self.__dict__.setdefault("_glass_cache", {})
        if key in cache:
            cache[key] = cache.pop(key)  # most recently used last
            return cache[key]
        data = await self.p.run(_make_glass, src, frame, params)
        cache[key] = data
        while len(cache) > 300:
            cache.pop(next(iter(cache)))
        return data

    async def async_still_data_url(self, image_id: str, frame: int) -> str:
        """A small preview of one frame, for the panel."""
        src = self.image_path(image_id)
        if src is None:
            raise error(tr(self.p.language, "Bilden finns inte"))
        data = await self.p.run(_make_still, src, None, int(frame), 360)
        return "data:image/webp;base64," + base64.b64encode(data).decode()

    # ------------------------------------------------------------------ calendar
    async def async_get_events(self, start: datetime, end: datetime) -> list[dict[str, Any]]:
        calendar = self.settings.get("calendar")
        if not calendar:
            raise error(tr(self.p.language, "Ingen kalender är vald"))
        try:
            events = await self.p.calendar_events(calendar, start, end)
        except Exception as err:  # noqa: BLE001 – shown to the user
            raise error(tr(self.p.language, "Kunde inte läsa kalendern: {err}", err=err)) from err
        result = []
        for event in events:
            ev_start = _to_dt(event.get("start"))
            ev_end = _to_dt(event.get("end"))
            routine = self.match_routine(event.get("summary"))
            result.append(
                {
                    "summary": event.get("summary") or "",
                    "start": ev_start,
                    "end": ev_end,
                    "all_day": ev_start is None,
                    "date": str(event.get("start")) if ev_start is None else None,
                    "routine": routine["id"] if routine else None,
                }
            )
        result.sort(key=lambda e: (e["start"] or dt_util.start_of_local_day(), e["summary"]))
        return result

    async def _async_display_events(self) -> list[dict[str, Any]]:
        if time.monotonic() - self._events_at < EVENT_CACHE_SECONDS:
            return self._events
        self._events_at = time.monotonic()
        now = dt_util.now()
        try:
            self._events = await self.async_get_events(
                now - timedelta(hours=DISPLAY_LOOKBACK_HOURS), now + timedelta(hours=DISPLAY_LOOKAHEAD_HOURS)
            )
            self._events_error = None
            if self._calendar_failing_since is not None:
                self._calendar_failing_since = None
                self.p.dismiss("bildschema_calendar")
        except BildschemaError as err:
            # Keep showing what we had if the calendar is briefly unreachable.
            self._events_error = str(err)
            if not self.settings.get("calendar"):
                self._events = []
                return self._events
            first = self._calendar_failing_since
            if first is None:
                self._calendar_failing_since = time.monotonic()
            elif time.monotonic() - first > CALENDAR_ALERT_SECONDS and first > 0:
                self._calendar_failing_since = -1.0  # notified; don't repeat until it works again
                self.p.notify(
                    tr(self.p.language, "Bildschema kan inte läsa kalendern ({err}). Om det är Google Kalender: logga in igen under Inställningar → Enheter och tjänster, och kontrollera att Google-projektet är publicerat (\"In production\"), annars går inloggningen ut efter 7 dagar.", err=err),
                    title=tr(self.p.language, "Bildschema"),
                    notification_id="bildschema_calendar",
                )
        return self._events

    # ------------------------------------------------------------------ schedule
    @staticmethod
    def total_minutes(routine: dict[str, Any]) -> float:
        return sum(max(0.0, float(s.get("minutes") or 0)) for s in routine.get("steps", []))

    def _instances(self, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out = []
        if self.override and (routine := self.routine(self.override["routine"])):
            start = dt_util.utc_from_timestamp(self.override["start"])
            out.append({"routine": routine, "start": start, "manual": True, "event_end": None})
        for event in events:
            if event["all_day"] or not event["routine"]:
                continue
            routine = self.routine(event["routine"])
            if routine:
                out.append({"routine": routine, "start": event["start"], "manual": False, "event_end": event.get("end")})
        for inst in out:
            if inst["routine"].get("agenda"):
                # An agenda lasts as long as its calendar event (started by hand: until it is closed).
                inst["end"] = inst["event_end"] or (inst["start"] + timedelta(hours=AGENDA_MANUAL_HOURS))
                inst["key"] = agenda_key(inst["routine"]["id"], inst["start"])
            else:
                inst["end"] = inst["start"] + timedelta(minutes=self.total_minutes(inst["routine"]))
        return [i for i in out if i["end"] > i["start"] and i.get("key") not in self.agenda_closed
                and (i["manual"] or run_key(i) not in self.skipped)]

    # ------------------------------------------------------------------ agendas
    def _agenda_save(self) -> None:
        # Forget runs older than two days.
        cutoff = time.time() - 2 * 86400
        self.agenda_done = {k: v for k, v in self.agenda_done.items() if _key_time(k) > cutoff}
        self.agenda_closed = [k for k in self.agenda_closed if _key_time(k) > cutoff]
        self._agenda_store.async_delay_save(lambda: {"done": self.agenda_done, "closed": self.agenda_closed}, 1)
        if boards := self.p.objects.get("boards"):
            boards.notify()  # the displays show it at once

    async def async_running(self) -> list[dict[str, Any]]:
        """Routines and agendas running now (for the split screen)."""
        now = dt_util.utcnow()
        return [i for i in self._instances(await self._async_display_events()) if i["start"] <= now < i["end"]]

    async def async_agendas_now(self) -> list[dict[str, Any]]:
        """Agendas running now (or starting within the lead time), for ticking off."""
        events = await self._async_display_events()
        now = dt_util.utcnow()
        out = []
        for inst in self._instances(events):
            if not inst["routine"].get("agenda") or not (inst["start"] <= now < inst["end"]):
                continue
            out.append({"key": inst["key"], "routine": inst["routine"], "start": inst["start"], "end": inst["end"],
                        "manual": inst["manual"], "done": list(self.agenda_done.get(inst["key"], []))})
        out.sort(key=lambda i: i["start"])
        return out

    async def async_agenda_check(self, key: str, step_id: str, done: bool) -> None:
        routine = self.routine(key.split("|", 1)[0])
        if not routine or not any(s.get("id") == step_id for s in routine.get("steps", [])):
            raise error(tr(self.p.language, "Momentet finns inte"))
        before = set(self.agenda_done.get(key, []))
        ticked = [x for x in self.agenda_done.get(key, []) if x != step_id]
        if done:
            ticked.append(step_id)
        self.agenda_done[key] = ticked
        self._agenda_save()
        ids = {s.get("id") for s in routine.get("steps", [])}
        if ids and not ids <= before and ids <= set(ticked) and (sounds := self.p.objects.get("sounds")):
            sounds.fire_event(routine, "done", f"r:{routine['id']}", {"routine": routine.get("name", "")})  # all ticked off

    async def async_agenda_close(self, key: str) -> None:
        """The cross shown when everything is ticked off: the agenda leaves the screens."""
        if self.override and agenda_key(self.override["routine"], dt_util.utc_from_timestamp(self.override["start"])) == key:
            self.override = None
            await self.async_save()
        if key not in self.agenda_closed:
            self.agenda_closed.append(key)
        self._agenda_save()

    def routine_display(self, routine: dict[str, Any]) -> str:
        """What the display page shows of a routine: "both" (default), "list" (all steps) or "now" (the current step).

        Before 0.0.140 only untimed routines could choose, and only "only the list" (`list_only`, None = the default
        under Appearance, `agenda_list_only`); those are still read.
        """
        d = routine.get("display")
        if d in ("both", "list", "now"):
            return d
        if routine.get("agenda"):
            lo = routine.get("list_only")
            if lo if lo is not None else self.settings.get("agenda_list_only"):
                return "list"
        return "both"

    async def async_display_state(
        self,
        image_url: Callable[[str], str],
        sound_url: Callable[[str], str] | None = None,
        still_url: Callable[[str, int], str] | None = None,
        preview: dict[str, Any] | None = None,
        screen_id: str | None = None,
        routine_only: str | None = None,
    ) -> dict[str, Any]:
        """What the display shows now. With preview={"routine": id, "position": seconds} a routine
        is shown as if it had started that many seconds ago (for the panel's preview only)."""
        events = await self._async_display_events()
        now = dt_util.utcnow()
        linger = timedelta(minutes=float(self.settings.get("linger_minutes") or 0))
        instances = self._instances(events)

        # A manual start that has finished is cleared once its linger time has passed.
        if self.override and not any(i["manual"] and now < i["end"] + linger for i in instances):
            self.override = None
            self.p.create_task(self.async_save())
            instances = [i for i in instances if not i["manual"]]
        if routine_only is not None:
            # One half of a split screen: only this routine ("" = none – a board is shown there).
            instances = [i for i in instances if i["routine"]["id"] == routine_only]

        running = [i for i in instances if i["start"] <= now < i["end"]]
        # Shown before it starts (with a countdown) only on the screens the routine says, as long as it says.
        upcoming = sorted((i for i in instances if now < i["start"] <= now + show_before(i["routine"], screen_id)), key=lambda i: i["start"])
        finished = sorted((i for i in instances if i["end"] <= now < i["end"] + linger), key=lambda i: i["end"])
        current = None
        if running:
            # Manual start wins; otherwise the one that started last.
            current = max(running, key=lambda i: (i["manual"], i["start"]))
        elif upcoming:
            current = upcoming[0]
        elif finished:
            current = finished[-1]
        if preview and (routine := self.routine(preview.get("routine") or "")):
            start = now - timedelta(seconds=float(preview.get("position") or 0))
            current = {"routine": routine, "start": start, "manual": False,
                       "end": start + (timedelta(hours=1) if routine.get("agenda") else timedelta(minutes=self.total_minutes(routine)))}
        nxt = min((i for i in instances if i["start"] > now and i is not current), key=lambda i: i["start"], default=None)

        def routine_json(inst: dict[str, Any]) -> dict[str, Any]:
            routine = inst["routine"]
            if routine.get("agenda"):
                done = set(self.agenda_done.get(inst.get("key") or "", []))
                return {
                    "id": routine["id"],
                    "name": routine.get("name", ""),
                    "agenda": True,
                    "start": _ms(inst["start"]),
                    "end": _ms(inst["end"]),
                    "manual": inst["manual"],
                    "steps": [
                        {
                            "id": s.get("id"),
                            "title": s.get("title", ""),
                            "minutes": 1,
                            "done": s.get("id") in done,
                            "image": image_url(s["image"]) if s.get("image") and self.image_path(s["image"]) else None,
                            "still": still_url(s["image"], int(s.get("still") or 0))
                            if still_url and s.get("image") and self.frames(s["image"]) > 1 else None,
                            "view": s.get("view") or None,
                            "transparent": bool(self._image_meta(s.get("image")).get("transparent")),
                        }
                        for s in routine.get("steps", [])
                    ],
                    "cues": None,
                    # What the display shows: both parts, only the list of steps, or only the big box for the current step.
                    "display": self.routine_display(routine),
                    "list_only": self.routine_display(routine) == "list",
                    # Ticked off by tapping the display (a touch screen) – only if chosen for the agenda.
                    "touch": bool(routine.get("touch")),
                    "scale": routine.get("scale"), "scale_split": routine.get("scale_split"),
                    "key": inst.get("key"),
                }
            return {
                "id": routine["id"],
                "name": routine.get("name", ""),
                "start": _ms(inst["start"]),
                "manual": inst["manual"],
                "steps": [
                    {
                        "title": s.get("title", ""),
                        "minutes": float(s.get("minutes") or 0),
                        "image": image_url(s["image"]) if s.get("image") and self.image_path(s["image"]) else None,
                        # Moving pictures only move while their step is active; otherwise this still is shown.
                        "still": still_url(s["image"], int(s.get("still") or 0))
                        if still_url and s.get("image") and self.frames(s["image"]) > 1 else None,
                        "view": s.get("view") or None,
                        "transparent": bool(self._image_meta(s.get("image")).get("transparent")),
                    }
                    for s in routine.get("steps", [])
                    if float(s.get("minutes") or 0) > 0
                ],
                "cues": browser_sound(inst),
                "display": self.routine_display(routine),
                "scale": routine.get("scale"), "scale_split": routine.get("scale_split"),
            }

        def browser_sound(inst: dict[str, Any]) -> list[dict[str, Any]] | None:
            """Cues for the display page, as offsets from the routine's start (texts already filled in)."""
            if sound_url is None:
                return None
            out = []
            # The page on a TV that is also chosen as a speaker plays that TV's sounds itself
            # (Home Assistant skips the TV while the page is shown on it).
            tv = None
            if screen_id and (screens := self.p.objects.get("screens")):
                sc = next((x for x in self.settings.get("screens") or [] if x.get("id") == screen_id), None)
                if sc and sc.get("entity") and screens.showing_on(sc["entity"]) is sc:
                    tv = sc["entity"]
            for item in cue_times(inst["routine"], inst["start"]):
                cue = item["cue"]
                if not item["browser"] and not (tv and tv in item["players"]):
                    continue
                at = int((item["at"] - inst["start"]).total_seconds() * 1000)
                if cue.get("mode") == "sound" and self.sound_path(cue.get("sound")):
                    out.append({"at": at, "key": f"{item['index']}{item['kind']}", "mode": "sound", "url": sound_url(cue["sound"])})
                elif cue.get("mode") == "tts" and cue.get("text"):
                    out.append({"at": at, "key": f"{item['index']}{item['kind']}", "mode": "tts", "text": fill(cue["text"], dict(item["values"]))})
            return out or None

        return {
            "now": _ms(now),
            "time_zone": self.p.time_zone,
            "routine": routine_json(current) if current else None,
            "next": {"name": nxt["routine"].get("name", ""), "start": _ms(nxt["start"])} if nxt else None,
            # The display computes local time from this, so old browsers without time zone support work too.
            "utc_offset": int((dt_util.now().utcoffset() or timedelta()).total_seconds()),
            # A screen can have a theme of its own; otherwise the one under Appearance.
            "theme": next((sc.get("theme") for sc in self.settings.get("screens") or [] if screen_id and sc.get("id") == screen_id and sc.get("theme")),
                          None) or self.settings.get("theme", "dark"),
            "idle_black": bool(self.settings.get("idle_black", True)),
            "show_seconds": bool(self.settings.get("show_seconds", True)),
            "text_size": int(self.settings.get("text_size") or 1),
            "text_size_embedded": int(self.settings.get("text_size_embedded") or 1),
            "text_sizes": self.settings.get("text_sizes") or {},
            "show_total": bool(self.settings.get("show_total", False)),
            "dim_done": bool(self.settings.get("dim_done", True)),
            "animate_row": bool(self.settings.get("animate_row", True)),
            "blur_bg": bool(self.settings.get("blur_bg", True)),
            "error": self._events_error,
            # A TV's remote can turn OK into a click: ticking off by touch never works on TV screens.
            "tv": self.is_tv_screen(screen_id),
        }

    def is_tv_screen(self, screen_id: str | None) -> bool:
        sc = next((x for x in self.settings.get("screens") or [] if screen_id and x.get("id") == screen_id), None)
        return bool(sc and sc.get("type") in TV_TYPES)

    async def async_start_now(self, routine_id: str) -> None:
        routine = self.routine(routine_id)
        if not routine:
            raise error(tr(self.p.language, "Rutinen finns inte"))
        if (not routine.get("steps")) if routine.get("agenda") else self.total_minutes(routine) <= 0:
            raise error(tr(self.p.language, "Rutinen har inga moment"))
        self.override = {"routine": routine_id, "start": time.time()}
        await self.async_save()

    async def async_stop_now(self, routine_id: str | None = None) -> None:
        """Stop what runs now: a routine started by hand, and the routine's (or every) run from the calendar
        – this time only; the calendar is not changed."""
        if self.override and routine_id in (None, self.override.get("routine")):
            self.override = None
        now = dt_util.utcnow()
        for inst in self._instances(await self._async_display_events()):
            if inst["manual"] or (routine_id and inst["routine"]["id"] != routine_id) or not inst["start"] <= now < inst["end"]:
                continue
            if inst["routine"].get("agenda"):
                self.agenda_closed.append(inst["key"])
                self._agenda_save()
            else:
                self.skipped.append(run_key(inst))
        cutoff = time.time() - 2 * 86400
        self.skipped = [k for k in self.skipped if _key_time(k) > cutoff]
        await self.async_save()
