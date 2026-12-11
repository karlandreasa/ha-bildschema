"""Boards: things the display shows besides routines – high scores, checklists and a photo frame.

Where they are shown is chosen per "place": each of the display page's addresses (full page,
timeline, current step; over HTTP and over HTTPS for DAKboard) and each screen (TV/Pi).
A place shows its boards either whenever no routine is running, or on a schedule. Routines
always win, and at night the boards are hidden (unless a place overrides that).
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime, time as dtime, timedelta
import hashlib
import logging
import os
from pathlib import Path
import random
import re
import time
from typing import Any, Callable

from .clock import callback, dt_util
from .errors import error
from .platform import Platform

from .i18n import tr
from . import aquarium

_LOGGER = logging.getLogger(__name__)

TYPES = ("highscore", "checklist", "photos", "web", "progress", "split", "aquarium")
SPLIT_RATIOS = (30, 40, 50, 60, 70)
VIEWS = ("full", "timeline", "now")
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
PHOTO_MAX = 1920
FOLDER_CACHE_SECONDS = 300
MAX_FOLDER_PHOTOS = 2000
DONE_SHOWN_MS = 60000


def _new_id() -> str:
    return hashlib.sha1(f"{time.time()}{random.random()}".encode()).hexdigest()[:12]


def _web_url(url: str | None) -> str:
    """A web page's address: "klockren.nu" means https://klockren.nu (without a scheme the page would look for it
    on Bildschema's own server and show nothing)."""
    url = (url or "").strip()
    if url and not re.match(r"^[a-z][a-z0-9+.-]*:", url, re.I) and not url.startswith("/"):
        url = "https://" + url
    return url


def _old_size(size: int | None) -> dict[str, int] | None:
    """0.0.111's three steps as width/height."""
    return {2: {"w": 80, "h": 80}, 3: {"w": 60, "h": 60}}.get(int(size or 1))


def _scale(item: dict[str, Any], key: str, old: str) -> dict[str, int] | None:
    return item.get(key) or _old_size(item.get(old))


def _hm(value: str | None, default: str) -> dtime:
    try:
        h, m = (value or default).split(":")
        return dtime(int(h) % 24, int(m) % 60)
    except (ValueError, AttributeError):
        h, m = default.split(":")
        return dtime(int(h), int(m))


def in_window(now: datetime, start: dtime, end: dtime, days: list[int] | None = None) -> bool:
    """now (local) inside start–end on one of the days (0 = Monday); end before start = over midnight."""
    t = now.time()
    if start == end:
        inside, day = True, now.weekday()
    elif start < end:
        inside, day = start <= t < end, now.weekday()
    elif t >= start:
        inside, day = True, now.weekday()
    else:
        inside, day = t < end, (now.weekday() - 1) % 7  # after midnight: belongs to the day it started
    return inside and (days is None or not days or day in days)


def window_times(now: datetime, start: dtime, end: dtime, days: list[int] | None, ahead: timedelta) -> list[tuple[datetime, datetime]]:
    """Start/end (local) of the windows that touch [now - 1 day, now + ahead]."""
    out = []
    for back in range(-1, ahead.days + 2):
        d = (now + timedelta(days=back)).date()
        if days and d.weekday() not in days:
            continue
        s = datetime.combine(d, start, now.tzinfo)
        e = datetime.combine(d, end, now.tzinfo)
        if e <= s:
            e += timedelta(days=1)
        if e > now - timedelta(days=1) and s < now + ahead:
            out.append((s, e))
    return out


def _resize_photo(src: Path, dest: Path) -> None:
    import io  # noqa: PLC0415

    from PIL import Image, ImageOps  # noqa: PLC0415

    with Image.open(src) as im:
        img = ImageOps.exif_transpose(im)
        img.thumbnail((PHOTO_MAX, PHOTO_MAX))
        if img.mode != "RGB":
            img = img.convert("RGB")
        out = io.BytesIO()
        img.save(out, "JPEG", quality=85, progressive=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    tmp.write_bytes(out.getvalue())
    tmp.replace(dest)


class BoardManager:
    def __init__(self, platform: Platform, manager) -> None:
        self.p = platform
        self.manager = manager
        self._store = platform.store("bildschema.boards", 1)
        self.boards: list[dict[str, Any]] = []
        self.places: dict[str, dict[str, Any]] = {}
        self.night: dict[str, Any] = {"enabled": False, "from": "22:00", "to": "06:00"}
        # "Show now": place -> board id, until stopped, the screen is turned off or a routine is shown there.
        self.overrides: dict[str, str] = {}
        self.override_at: dict[str, int] = {}  # place -> when "show now" was pressed (ms): a routine that began later ends it
        self._shown_prev: set[str] | None = None  # for the boards' "when it starts showing" sound
        self.rev = 1
        self._changed = asyncio.Event()
        self._unsub: list[Callable[[], None]] = []
        self._folders: dict[str, tuple[float, list[tuple[str, str]]]] = {}  # board id -> (time, [(key, path)])
        self._listeners: list[Callable[[], None]] = []
        self.cache_dir = Path(platform.path("bildschema_cache", "photos"))

    # ------------------------------------------------------------------ storage
    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.boards = data.get("boards", [])
        self.places = data.get("places", {})
        self.night = {**self.night, **(data.get("night") or {})}
        self.overrides = data.get("overrides") or {}
        self.override_at = {k: v for k, v in (data.get("override_at") or {}).items() if k in self.overrides}
        if any(aquarium.migrate(b) for b in self.boards if b.get("type") == "aquarium"):
            await self.async_save()

    def start(self) -> None:
        self._unsub.append(self.p.every(timedelta(minutes=1), self._tick))
        self._unsub.append(self.manager.async_add_listener(self.notify))
        self.p.create_task(self._tick())

    def stop(self) -> None:
        for unsub in self._unsub:
            unsub()
        self._unsub.clear()
        self.notify()

    async def async_save(self) -> None:
        self.override_at = {k: v for k, v in self.override_at.items() if k in self.overrides}
        await self._store.async_save({"boards": self.boards, "places": self.places, "night": self.night, "overrides": self.overrides,
                                      "override_at": self.override_at})
        self._check_shown()
        self.notify()
        for listener in list(self._listeners):
            listener()

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def notify(self) -> None:
        """Something the displays show has changed: wake the displays waiting for news."""
        self.rev += 1
        self._changed.set()
        self._changed = asyncio.Event()

    async def async_wait(self, rev: int, timeout: float) -> None:
        """Wait until something changes (or timeout); returns at once if it already has."""
        if rev != self.rev:
            return
        event = self._changed
        try:
            await asyncio.wait_for(event.wait(), timeout)
        except TimeoutError:
            pass

    def export(self) -> dict[str, Any]:
        return {"boards": self.boards, "places": self.places, "night": self.night, "overrides": self.overrides}

    def board(self, board_id: str) -> dict[str, Any]:
        b = next((x for x in self.boards if x["id"] == board_id), None)
        if b is None:
            raise error(tr(self.p.language, "Tavlan finns inte"))
        return b

    def find(self, name_or_id: str, kind: str | None = None) -> dict[str, Any]:
        """A board by id or by its title (for services written by hand)."""
        low = (name_or_id or "").strip().lower()
        for b in self.boards:
            if (kind is None or b["type"] == kind) and (b["id"] == name_or_id or (b.get("title") or "").strip().lower() == low):
                return b
        raise error(tr(self.p.language, "Tavlan finns inte"))

    async def async_set(self, boards: list[dict[str, Any]], places: dict[str, Any], night: dict[str, Any]) -> None:
        old = {b["id"]: b for b in self.boards}
        for b in boards:
            b["id"] = b.get("id") or _new_id()
            if b["type"] == "checklist":
                prev = {i["id"]: i for i in (old.get(b["id"], {}).get("items") or [])}
                for item in b.get("items", []):
                    item["id"] = item.get("id") or _new_id()
                    # Ticks come from the display and from automations too: the server's state wins.
                    if item["id"] in prev:
                        item["done"] = prev[item["id"]].get("done", False)
                b["last_reset"] = old.get(b["id"], {}).get("last_reset")
            elif b["type"] == "highscore":
                for row in b.get("rows", []):
                    row["id"] = row.get("id") or _new_id()
            elif b["type"] == "progress":
                # How far each row has come, its trophies and last reset are the server's (they change from the
                # remote control and at the weekly reset); the panel sends names, parts and reset day/time.
                prev = {r["id"]: r for r in (old.get(b["id"], {}).get("rows") or []) if r.get("id")}
                for row in b.get("rows", []):
                    row["id"] = row.get("id") or _new_id()
                    was = prev.get(row["id"], {})
                    row["parts"] = max(1, int(row.get("parts") or 1))
                    row["filled"] = min(row["parts"], int(was.get("filled") or 0))
                    row["trophies"] = int(was.get("trophies") or 0)
                    # A new reset day or time starts afresh (nothing is reset or awarded right away).
                    same = (was.get("reset_day"), was.get("reset_time")) == (row.get("reset_day"), row.get("reset_time"))
                    row["last_reset"] = was.get("last_reset") if same else None
                # "Full pott!": every row full at the same time (counted once until a row is emptied again).
                b["pot"] = int(old.get(b["id"], {}).get("pot") or 0)
                b["pot_ready"] = old.get(b["id"], {}).get("pot_ready", True) is not False
            elif b["type"] == "aquarium":
                # The fish, the layout and when the plants were planted are the server's (changed with
                # board_aquarium and by "Full pott!"); the panel sends the settings.
                was = old.get(b["id"]) or aquarium.new_tank()
                for k in ("seed", "fish", "planted", "last_week", "moves"):
                    b[k] = was.get(k)
                aquarium.clean_settings(b)
            self._folders.pop(b["id"], None)
        self.boards = boards
        ids = {b["id"] for b in boards}
        self.overrides = {k: v for k, v in self.overrides.items() if v in ids}
        self.places = places
        self.night = night
        await self.async_save()

    # ------------------------------------------------------------------ checklists
    def _event(self, b: dict[str, Any], kind: str, values: dict[str, Any] | None = None) -> None:
        if sounds := self.p.objects.get("sounds"):
            sounds.fire_event(b, kind, f"b:{b['id']}", {"routine": b.get("title", ""), **(values or {})})

    def _check_shown(self) -> None:
        """A board that starts being shown somewhere plays its "start" sound (once, however many screens).
        An aquarium that is shown gets the fish that are waiting for it (20 s later)."""
        now = self.shown_ids()
        if self._shown_prev is not None:
            for b in self.boards:
                if b["id"] in now and b["id"] not in self._shown_prev:
                    self._event(b, "start")
        self._shown_prev = now
        if any(b["type"] == "aquarium" and b["id"] in now and aquarium.arrive_pending(b) for b in self.boards):
            self.p.create_task(self.async_save())

    # ------------------------------------------------------------------ the aquarium
    def _aquarium_reward(self) -> None:
        """A "Full pott!" on a homework board: a new fish in the aquarium (at most one a week)."""
        shown = self.shown_ids()
        for b in self.boards:
            if b["type"] == "aquarium":
                aquarium.reward(b, dt_util.now(), b["id"] in shown)

    async def async_aquarium(self, board_id: str, action: str, fish: dict[str, Any] | None = None, item: str | None = None) -> None:
        b = self.board(board_id)
        if b["type"] != "aquarium":
            raise error(tr(self.p.language, "Tavlan finns inte"))
        school = b.setdefault("fish", [])
        if action == "add":
            # Random looks for whatever is not given (a fish made in the panel gives everything).
            given = {k: v for k, v in (fish or {}).items() if k in ("kind", "pattern", "c1", "c2", "c3", "name", "size", "count") and v not in (None, "")}
            school.append(aquarium.new_fish(given.pop("kind", None), taken=school, **given))
        elif action == "update":
            old = next((f for f in school if f["id"] == (fish or {}).get("id")), None)
            if old is None:
                raise error(tr(self.p.language, "Fisken finns inte"))
            keep = {k: old[k] for k in ("id", "born", "arrive")}
            old.update(aquarium.clean_fish({**old, **(fish or {}), **keep}))
        elif action == "remove":
            b["fish"] = [f for f in school if f["id"] != (fish or {}).get("id")]
        elif action == "new_tank":
            b["seed"] = aquarium.new_tank()["seed"]  # a new layout; the fish and the plants' age stay
            b["moves"] = {}
        elif action == "move" and item in aquarium.MOVABLE:
            moves = b["moves"] = dict(b.get("moves") or {})  # a new place for one thing (counted; the display page picks the spot)
            moves[item] = int(moves.get(item) or 0) + 1
        await self.async_save()

    async def async_check(self, board_id: str, item_id: str | None, done: bool | None) -> dict[str, Any]:
        b = self.board(board_id)
        items = b.get("items", [])
        for item in items:
            if item["id"] == item_id or (item_id and item.get("text", "").strip().lower() == item_id.strip().lower()):
                was_all = bool(items) and all(i.get("done") for i in items)
                item["done"] = (not item.get("done")) if done is None else bool(done)
                item["at"] = time.time()
                await self.async_save()
                if not was_all and all(i.get("done") for i in items):
                    self._event(b, "done")  # the last item ticked off
                return b
        raise error(tr(self.p.language, "Punkten finns inte"))

    async def async_reset(self, board_id: str) -> None:
        b = self.board(board_id)
        for item in b.get("items", []):
            item["done"] = False
        b["last_reset"] = dt_util.now().date().isoformat()
        await self.async_save()

    # ------------------------------------------------------------------ progress (e.g. homework: one row per subject)
    def _progress_row(self, board_id: str, row_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
        b = self.board(board_id)
        row = next((r for r in b.get("rows") or [] if r.get("id") == row_id), None)
        if b["type"] != "progress" or row is None:
            raise error(tr(self.p.language, "Raden finns inte"))
        return b, row

    async def async_progress(self, board_id: str, row_id: str, delta: int) -> None:
        """One part more (or less) filled in."""
        _b, row = self._progress_row(board_id, row_id)
        parts = max(1, int(row.get("parts") or 1))
        before, pot = int(row.get("filled") or 0), int(_b.get("pot") or 0)
        row["filled"] = max(0, min(parts, before + delta))
        self._full_pot(_b)
        await self.async_save()
        if before < parts <= row["filled"]:
            self._event(_b, "row", {"step": row.get("name", "")})  # a subject full
        if int(_b.get("pot") or 0) > pot:
            self._event(_b, "done")  # "Full pott!"
            self._aquarium_reward()
            await self.async_save()

    @staticmethod
    def _full_pot(b: dict[str, Any]) -> None:
        """Every row full at once: one "Full pott!" – the next one only after a row has been emptied (reset)."""
        rows = b.get("rows") or []
        if rows and b.get("pot_ready", True) is not False and all(int(r.get("filled") or 0) >= max(1, int(r.get("parts") or 1)) for r in rows):
            b["pot"] = int(b.get("pot") or 0) + 1
            b["pot_ready"] = False

    async def async_pot(self, board_id: str, delta: int) -> None:
        b = self.board(board_id)
        b["pot"] = max(0, int(b.get("pot") or 0) + delta)
        await self.async_save()

    async def async_progress_reset(self, board_id: str, row_id: str) -> None:
        """Empty the row by hand (no trophy – trophies come only with the weekly reset)."""
        b, row = self._progress_row(board_id, row_id)
        row["filled"] = 0
        b["pot_ready"] = True
        await self.async_save()

    async def async_trophies(self, board_id: str, row_id: str, delta: int) -> None:
        _b, row = self._progress_row(board_id, row_id)
        row["trophies"] = max(0, int(row.get("trophies") or 0) + delta)
        await self.async_save()

    @staticmethod
    def _progress_due(row: dict[str, Any], now: datetime) -> datetime | None:
        """The latest reset time (on the row's weekday) that has passed, or None without a weekday."""
        day = row.get("reset_day")
        if day is None:
            return None
        at = _hm(row.get("reset_time"), "03:00")
        due = datetime.combine(now.date() - timedelta(days=(now.weekday() - int(day)) % 7), at, tzinfo=now.tzinfo)
        return due if due <= now else due - timedelta(days=7)

    async def _tick(self, _now=None) -> None:
        """Every minute: daily resets of checklists, weekly resets of progress rows (a full row earns a trophy),
        and a nudge to the displays when a schedule starts or ends."""
        now = dt_util.now()
        changed = False
        for b in self.boards:
            if b["type"] != "progress":
                continue
            for row in b.get("rows") or []:
                due = self._progress_due(row, now)
                if due is None:
                    continue
                last = row.get("last_reset")
                if last is None or datetime.fromisoformat(last) < due:
                    if last is not None:
                        if int(row.get("filled") or 0) >= max(1, int(row.get("parts") or 1)):
                            row["trophies"] = int(row.get("trophies") or 0) + 1
                        row["filled"] = 0
                        b["pot_ready"] = True
                    row["last_reset"] = due.isoformat()
                    changed = True
        for b in self.boards:
            if b["type"] != "checklist" or b.get("reset", "daily") != "daily":
                continue
            at = _hm(b.get("reset_time"), "03:00")
            today = now.date()
            due = today if now.time() >= at else today - timedelta(days=1)
            last = b.get("last_reset")
            if last is None or date.fromisoformat(last) < due:
                if last is not None:
                    for item in b.get("items", []):
                        item["done"] = False
                b["last_reset"] = due.isoformat()
                changed = True
        if changed:
            await self.async_save()
        else:
            self._check_shown()
            self.notify()  # schedules and night are minute-based: displays re-check

    # ------------------------------------------------------------------ high scores
    async def async_score(self, board_id: str, name: str, points: float, mode: str) -> dict[str, Any]:
        b = self.board(board_id)
        rows = b.setdefault("rows", [])
        low = name.strip().lower()
        row = next((r for r in rows if r.get("name", "").strip().lower() == low), None)
        if row is None:
            row = {"id": _new_id(), "name": name.strip(), "score": 0}
            rows.append(row)
        row["score"] = round((float(row.get("score") or 0) + points) if mode == "add" else points, 3)
        await self.async_save()
        return b

    # ------------------------------------------------------------------ where and when
    def night_now(self, now: datetime | None = None) -> bool:
        if not self.night.get("enabled"):
            return False
        now = now or dt_util.now()
        return in_window(now, _hm(self.night.get("from"), "22:00"), _hm(self.night.get("to"), "06:00"))

    # ---------------------------------------------------------- calendar
    def match_board(self, summary: str | None) -> dict[str, Any] | None:
        """The board an event is for: same title, or the longest board title found in the event's."""
        norm = lambda t: " ".join(str(t or "").split()).casefold()  # noqa: E731
        title = norm(summary)
        if not title:
            return None
        named = [b for b in self.boards if norm(b.get("title"))]
        exact = next((b for b in named if norm(b["title"]) == title), None)
        if exact:
            return exact
        inside = [b for b in named if norm(b["title"]) in title]
        return max(inside, key=lambda b: len(b["title"]), default=None)

    def board_events(self) -> list[tuple[str, datetime, datetime]]:
        """(board id, start, end) for calendar events named like a board (routines come first)."""
        out = []
        for ev in getattr(self.manager, "_events", None) or []:
            if ev.get("all_day") or ev.get("routine") or not ev.get("start") or not ev.get("end"):
                continue
            if b := self.match_board(ev.get("summary")):
                out.append((b["id"], ev["start"], ev["end"]))
        return out

    def place_boards(self, place: dict[str, Any] | None, now: datetime | None = None) -> list[str] | None:
        """The boards a place shows right now (None: none, so it is black or shows the clock)."""
        if not place or not place.get("boards") or place.get("mode", "off") == "off":
            return None
        now = now or dt_util.now()
        if self.night_now(now) and not place.get("night"):
            return None
        if place["mode"] == "idle":
            return list(place["boards"])
        if place["mode"] == "calendar":
            on = {bid for bid, s, e in self.board_events() if s <= now < e}
            ids = [bid for bid in place["boards"] if bid in on]
            return ids or None
        if any(in_window(now, _hm(w.get("from"), "15:00"), _hm(w.get("to"), "18:00"), w.get("days")) for w in place.get("schedule") or []):
            return list(place["boards"])
        return None

    def place_active(self, place: dict[str, Any] | None, now: datetime | None = None) -> bool:
        return self.place_boards(place, now) is not None

    def screen_windows(self, screen_id: str, ahead: timedelta) -> list[tuple[datetime, datetime]]:
        """When a screen should be on for its boards (scheduled places with "turn the screen on")."""
        place = self.places.get(f"screen:{screen_id}")
        if not place or place.get("mode") not in ("schedule", "calendar", "idle") or not place.get("boards"):
            return []
        # "When no routine is running": the screen is kept on (off at night unless "also at night").
        if place.get("mode") != "idle" and not place.get("turn_on"):
            return []
        now = dt_util.now()
        out = []
        if place["mode"] == "idle":
            # All the time – except the night, if the boards are hidden at night. Whole days, so the
            # windows stay the same from one check to the next.
            if self.night.get("enabled") and not place.get("night"):
                return [(dt_util.as_utc(s), dt_util.as_utc(e)) for s, e in
                        window_times(now, _hm(self.night.get("to"), "06:00"), _hm(self.night.get("from"), "22:00"), None, ahead)]
            day = datetime.combine(now.date(), dtime(0), now.tzinfo)
            return [(dt_util.as_utc(day + timedelta(days=n)), dt_util.as_utc(day + timedelta(days=n + 1))) for n in range(-1, ahead.days + 2)]
        if place["mode"] == "calendar":
            spans = [(dt_util.as_local(s), dt_util.as_local(e)) for bid, s, e in self.board_events() if bid in place["boards"]]
        else:
            spans = [
                se for w in place.get("schedule") or []
                for se in window_times(now, _hm(w.get("from"), "15:00"), _hm(w.get("to"), "18:00"), w.get("days"), ahead)
            ]
        for s, e in spans:
            if not place.get("night") and self.night.get("enabled"):
                # Cut the window where the night starts.
                for ns, ne in window_times(now, _hm(self.night.get("from"), "22:00"), _hm(self.night.get("to"), "06:00"), None, ahead):
                    if s < ns < e:
                        e = ns
                    if s < ne < e and ns <= s:
                        s = ne
            if e > s:
                out.append((dt_util.as_utc(s), dt_util.as_utc(e)))
        return out

    def place_key(self, scheme: str, view: str, screen_id: str | None) -> str:
        """Which place a display is: its screen (if that has boards or "show now"), else its address."""
        if screen_id:
            key = f"screen:{screen_id}"
            if key in self.overrides or self.places.get(key, {}).get("mode", "off") != "off":
                return key
        return f"{scheme}:{view if view in VIEWS else 'full'}"

    def place_for(self, scheme: str, view: str, screen_id: str | None) -> dict[str, Any] | None:
        return self.places.get(self.place_key(scheme, view, screen_id))

    def shown_ids(self) -> set[str]:
        """The boards on a screen or address now (shown by hand, or by their place's schedule), with the boards
        inside split screens."""
        ids = set(self.overrides.values())
        for key, place in self.places.items():
            ids.update(self.place_boards(place) or [])
        for b in self.boards:
            if b["id"] in ids and b["type"] == "split":
                ids.update(x[2:] for x in (b.get("left"), b.get("right")) if (x or "").startswith("b:"))
        return ids

    def boards_for_key(self, key: str) -> list[str] | None:
        """What a place shows now: a board shown with "show now", or its own boards."""
        if (bid := self.overrides.get(key)) and any(b["id"] == bid for b in self.boards):
            return [bid]
        return self.place_boards(self.places.get(key))

    async def async_show(self, key: str, board_id: str) -> None:
        self.board(board_id)
        self.overrides[key] = board_id
        self.override_at[key] = int(time.time() * 1000)
        await self.async_save()

    async def async_stop_showing(self, key: str) -> bool:
        if self.overrides.pop(key, None) is None:
            return False
        await self.async_save()
        return True

    # ------------------------------------------------------------------ for the display
    async def async_apply(self, state: dict[str, Any], key: str, image_url, photo_url, part: str | None = None,
                          screen_id: str | None = None) -> None:
        """Put this place's boards (or night) into a display state. Routines come first; a routine
        that is over shows "✓ Done" for a minute, then the boards take over. Two things at once (a routine and an
        agenda, two agendas, or one of them and boards on a schedule): a split screen (state["split"]).
        `part`: this page is one half of a split screen – "r:<routine>" (the state already has only that one),
        "b:<board>" or "boards" (this place's boards)."""
        state["rev"] = self.rev
        if part:
            if part.startswith("r:"):
                return
            ids = self.boards_for_key(key) if part == "boards" else [part[2:]]
            board = await self.async_board_state(self.places.get(key) if part == "boards" else None, image_url, photo_url, force=ids or [])
            state["routine"] = None
            if board:
                state["board"] = board
            return
        if key in self.overrides:
            # "Show now" wins over what was already running here; a routine that begins later ends it.
            routine = state.get("routine")
            if routine and routine["start"] > self.override_at.get(key, 0):
                self.p.create_task(self.async_stop_showing(key))
            elif board := await self.async_board_state(self.places.get(key) or {"rotate": 30}, image_url, photo_url, force=self.boards_for_key(key) or []):
                state["board"] = board
                state["routine"] = None
                return
        if split := await self.async_auto_split(key, screen_id):
            state["split"] = split
            state["routine"] = None
            return
        routine = state.get("routine")
        over = bool(routine) and state["now"] > routine["start"] + sum(st["minutes"] for st in routine["steps"]) * 60000 + DONE_SHOWN_MS
        if routine and not over:
            if key in self.overrides:
                # Something else is shown here now: "show now" is over.
                self.p.create_task(self.async_stop_showing(key))
            return
        place = self.places.get(key) or ({"rotate": 30} if key in self.overrides else None)
        if (ids := self.boards_for_key(key)) is not None:
            board = await self.async_board_state(place, image_url, photo_url, force=ids)
            if board:
                state["board"] = board
                state["routine"] = None
        elif self.night_now() and not routine:
            state["night"] = True


    async def async_auto_split(self, key: str, screen_id: str | None) -> dict[str, Any] | None:
        """Two things to show at the same time: [left, right] (the one that started first on the left).
        At most one routine (the one the display would show) – agendas and scheduled boards beside it."""
        sc = next((x for x in self.manager.settings.get("screens") or [] if screen_id and x.get("id") == screen_id), None)
        if sc is not None and sc.get("split") is False:
            return None
        running = await self.manager.async_running()
        routines = [i for i in running if not i["routine"].get("agenda")]
        items = [(i["start"], f"r:{i['routine']['id']}") for i in
                 ([max(routines, key=lambda i: (i["manual"], i["start"]))] if routines else []) + [i for i in running if i["routine"].get("agenda")]]
        place = self.places.get(key)
        if place and place.get("mode") in ("schedule", "calendar") and key not in self.overrides and self.place_boards(place):
            items.append((self._place_since(place), "boards"))
        if len(items) < 2:
            return None
        items.sort(key=lambda x: x[0])
        return {"parts": [p for _, p in items[:2]], "ratio": 50}

    def _place_since(self, place: dict[str, Any]) -> datetime:
        """When a place's scheduled boards began showing (for left/right in a split screen)."""
        now = dt_util.now()
        if place.get("mode") == "calendar":
            starts = [s for bid, s, e in self.board_events() if bid in place.get("boards", []) and s <= now < e]
            if starts:
                return dt_util.as_utc(min(starts))
        for w in place.get("schedule") or []:
            start = _hm(w.get("from"), "15:00")
            if in_window(now, start, _hm(w.get("to"), "18:00"), w.get("days")):
                at = datetime.combine(now.date(), start, tzinfo=now.tzinfo)
                return dt_util.as_utc(at if at <= now else at - timedelta(days=1))
        return dt_util.as_utc(now)

    async def async_board_state(
        self, place: dict[str, Any] | None, image_url: Callable[[str], str], photo_url: Callable[[str, str], str], force: list[str] | None = None
    ) -> dict[str, Any] | None:
        ids = force if force is not None else (place or {}).get("boards") or []
        out = []
        for board_id in ids:
            b = next((x for x in self.boards if x["id"] == board_id), None)
            if b:
                out.append(await self._board_json(b, image_url, photo_url))
        if not out:
            return None
        return {"rotate": int((place or {}).get("rotate") or 30), "list": out}

    async def _board_json(self, b: dict[str, Any], image_url, photo_url) -> dict[str, Any]:
        base = {"id": b["id"], "type": b["type"], "title": b.get("title") or "",
                # How much of the screen it uses ({"w", "h"} in %): on its own, and as half of a split screen
                "scale": _scale(b, "scale", "size"), "scale_split": _scale(b, "scale_split", "size_split")}
        if b["type"] == "highscore":
            rows = sorted(b.get("rows") or [], key=lambda r: float(r.get("score") or 0), reverse=b.get("order", "desc") == "desc")
            return {**base, "unit": b.get("unit") or "", "sep": b.get("sep", "."), "rows": [{"name": r.get("name", ""), "score": r.get("score", 0)} for r in rows[: int(b.get("top") or 10)]]}
        if b["type"] == "checklist":
            return {
                **base,
                "touch": b.get("touch", True) is not False,
                "items": [
                    {"id": i["id"], "text": i.get("text", ""), "done": bool(i.get("done")),
                     "image": image_url(i["image"]) if i.get("image") and self.manager.image_path(i["image"]) else None}
                    for i in b.get("items") or []
                ],
            }
        if b["type"] == "progress":
            return {**base, "pot": int(b.get("pot") or 0),
                    "rows": [{"id": r.get("id"), "name": r.get("name", ""), "parts": max(1, int(r.get("parts") or 1)),
                              "filled": int(r.get("filled") or 0), "trophies": int(r.get("trophies") or 0)} for r in b.get("rows") or []]}
        if b["type"] == "split":
            # Two things side by side (above each other on a screen standing on its side); the page shows each in a frame.
            def name(ref: str | None) -> str:
                if (ref or "").startswith("r:") and (r := self.manager.routine(ref[2:])):
                    return r.get("name", "")
                if (ref or "").startswith("b:") and (x := next((y for y in self.boards if y["id"] == ref[2:]), None)):
                    return x.get("title") or ""
                return ""
            return {**base, "parts": [b.get("left") or "", b.get("right") or ""], "names": [name(b.get("left")), name(b.get("right"))],
                    "ratio": int(b.get("ratio") or 50),
                    "scales": [b.get("left_scale") or _old_size(b.get("left_size")), b.get("right_scale") or _old_size(b.get("right_size"))]}
        if b["type"] == "aquarium":
            return {**base, **aquarium.board_json(b)}
        if b["type"] == "web":
            return {**base, "url": _web_url(b.get("url")), "zoom": int(b.get("zoom") or 100), "reload": int(b.get("reload") or 0), "clock": bool(b.get("clock"))}
        photos = [image_url(i) for i in b.get("images") or [] if self.manager.image_path(i)]
        if b.get("folder"):
            photos += [photo_url(b["id"], key) for key, _ in await self._folder(b)]
        if b.get("shuffle"):
            # The same order on every display (and for a day), so they stay in step.
            rnd = random.Random(f"{b['id']}{dt_util.now().date()}")
            rnd.shuffle(photos)
        return {**base, "seconds": max(4, int(b.get("seconds") or 12)), "kenburns": b.get("kenburns", True) is not False, "photos": photos}

    # ------------------------------------------------------------------ photo folders
    def media_roots(self) -> dict[str, str]:
        return dict(self.p.media_dirs or {"local": self.p.path("media")})

    def _folder_path(self, folder: str) -> Path | None:
        """"local/Semester 2024" -> /media/Semester 2024 (never outside the media folders)."""
        source, _, rel = (folder or "").partition("/")
        root = self.media_roots().get(source)
        if not root:
            return None
        base = Path(root).resolve()
        path = (base / rel).resolve()
        if base != path and base not in path.parents:
            return None
        return path

    async def _folder(self, b: dict[str, Any]) -> list[tuple[str, str]]:
        cached = self._folders.get(b["id"])
        if cached and time.monotonic() - cached[0] < FOLDER_CACHE_SECONDS:
            return cached[1]
        path = self._folder_path(b.get("folder") or "")

        def scan() -> list[tuple[str, str]]:
            if not path or not path.is_dir():
                return []
            found = []
            for dirpath, dirnames, files in os.walk(path):
                dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
                for name in sorted(files):
                    if Path(name).suffix.lower() in PHOTO_EXT and not name.startswith("."):
                        full = os.path.join(dirpath, name)
                        found.append((hashlib.sha1(full.encode()).hexdigest()[:16], full))
                        if len(found) >= MAX_FOLDER_PHOTOS:
                            return found
                if not b.get("subfolders", True):
                    break
            return found

        files = await self.p.run(scan)
        self._folders[b["id"]] = (time.monotonic(), files)
        return files

    async def async_photo(self, board_id: str, key: str) -> Path | None:
        """A photo from a board's folder, shrunk for the screen (and kept in a cache)."""
        b = next((x for x in self.boards if x["id"] == board_id), None)
        if not b or not b.get("folder"):
            return None
        src = next((p for k, p in await self._folder(b) if k == key), None)
        if not src:
            return None
        try:
            stat = await self.p.run(os.stat, src)
        except OSError:
            return None
        dest = self.cache_dir / f"{key}-{int(stat.st_mtime)}.jpg"
        if not await self.p.run(dest.is_file):
            try:
                await self.p.run(_resize_photo, Path(src), dest)
            except Exception as err:  # noqa: BLE001 – unreadable file: skip it
                _LOGGER.debug("Bildschema: photo %s: %s", src, err)
                return None
        return dest

    async def async_media_folders(self) -> list[str]:
        """Folders in the media library (a few levels deep) to choose from."""

        def scan() -> list[str]:
            out = []
            for source, root in self.media_roots().items():
                base = Path(root)
                if not base.is_dir():
                    continue
                out.append(f"{source}/")
                for dirpath, dirnames, _ in os.walk(base):
                    dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
                    rel = Path(dirpath).relative_to(base)
                    if len(rel.parts) >= 3:
                        dirnames[:] = []
                    for d in dirnames:
                        out.append(f"{source}/{(rel / d).as_posix()}")
                    if len(out) > 400:
                        return out
            return out

        return await self.p.run(scan)
