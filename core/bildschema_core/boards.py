"""Boards: things the display shows besides routines – high scores, checklists, photos, an aquarium …

Each screen can have one board for when nothing else is shown (its setting "board"); a board is also shown while a
calendar event with its name is on, on its screens (like a routine), and any board can be shown now by hand. What a
screen shows in the end is decided in `showing`.
"""

from __future__ import annotations

import asyncio
import copy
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

from .const import BOARD_TYPES
from .i18n import tr
from . import aquarium, migrate

_LOGGER = logging.getLogger(__name__)


def showing_of(p):
    """What every screen shows (`showing.of`; imported here when needed – showing imports this module's neighbours)."""
    from .showing import of  # noqa: PLC0415
    return of(p)


TYPES = BOARD_TYPES
SPLIT_RATIOS = (30, 40, 50, 60, 70)
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
PHOTO_MAX = 1920
FOLDER_CACHE_SECONDS = 300
MAX_FOLDER_PHOTOS = 2000
DONE_SHOWN_MS = 60000
POT_UNDO_SECONDS = 120  # "Undo" after "Full pott!" in the remote control


def _new_id() -> str:
    return hashlib.sha1(f"{time.time()}{random.random()}".encode()).hexdigest()[:12]


def _web_url(url: str | None) -> str:
    """A web page's address: "klockren.nu" means https://klockren.nu (without a scheme the page would look for it
    on Bildschema's own server and show nothing)."""
    url = (url or "").strip()
    if url and not re.match(r"^[a-z][a-z0-9+.-]*:", url, re.I) and not url.startswith("/"):
        url = "https://" + url
    return url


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
        self.night: dict[str, Any] = {"enabled": False, "from": "22:00", "to": "06:00"}
        # "Show now": "screen:<id>" -> board id, until stopped, the screen is turned off or a routine starts there.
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
        if self.manager.settings.get("format") != migrate.FORMAT:
            # 0.0.148's data (boards per address/screen, …) into today's form, once.
            names = {"page": tr(self.p.language, "Helskärmssidan"), "https": tr(self.p.language, "Https-sida")}
            notes = migrate.migrate(self.p, self.manager.settings, self.manager.routines, data, names)
            await self.manager.async_save()
            await self._store.async_save(data)
            if notes:
                self.p.notify(tr(self.p.language, "Bildschema visar nu en tavla per skärm när inget annat pågår. De här skärmarna växlade mellan flera tavlor och visar nu den första: {names}. Välj en annan under Inställningar → Skärmar, eller gör en Delad skärm-tavla.",
                                 names=", ".join(notes)), title="Bildschema", notification_id="bildschema_boards")
        self.boards = data.get("boards", [])
        self.night = {**self.night, **(data.get("night") or {})}
        self.overrides = data.get("overrides") or {}
        self.override_at = {k: v for k, v in (data.get("override_at") or {}).items() if k in self.overrides}

    def start(self) -> None:
        self._unsub.append(self.p.every(timedelta(minutes=1), self._tick))
        self._unsub.append(self.manager.async_add_listener(self.notify))
        self.p.create_task(self._tick())
        self.p.create_task(migrate.async_accounts(self.p))

    def stop(self) -> None:
        for unsub in self._unsub:
            unsub()
        self._unsub.clear()
        self.notify()

    async def async_save(self) -> None:
        self.override_at = {k: v for k, v in self.override_at.items() if k in self.overrides}
        await self._store.async_save({"boards": self.boards, "night": self.night, "overrides": self.overrides,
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
        return {"boards": self.boards, "night": self.night, "overrides": self.overrides}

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

    def merged(self, b: dict[str, Any], stored: dict[str, Any] | None) -> dict[str, Any]:
        """A board from the panel (`b`, changed in place) with what is the server's taken from the stored one (`stored`):
        ticks, progress, trophies, the aquarium's fish and layout. Also for the editor's preview of an unsaved board."""
        stored = stored or {}
        if b["type"] == "checklist":
            prev = {i["id"]: i for i in (stored.get("items") or [])}
            for item in b.get("items", []):
                item["id"] = item.get("id") or _new_id()
                # Ticks come from the display and from automations too: the server's state wins.
                if item["id"] in prev:
                    item["done"] = prev[item["id"]].get("done", False)
            b["last_reset"] = stored.get("last_reset")
        elif b["type"] == "highscore":
            for row in b.get("rows", []):
                row["id"] = row.get("id") or _new_id()
        elif b["type"] == "progress":
            # How far each row has come, its trophies and last reset are the server's (they change from the
            # remote control and at the weekly reset); the panel sends names, parts and reset day/time.
            prev = {r["id"]: r for r in (stored.get("rows") or []) if r.get("id")}
            for row in b.get("rows", []):
                row["id"] = row.get("id") or _new_id()
                was = prev.get(row["id"], {})
                row["parts"] = max(1, int(row.get("parts") or 1))
                row["filled"] = min(row["parts"], int(was.get("filled") or 0))
                row["trophies"] = int(was.get("trophies") or 0)
                # A new reset day or time starts afresh (nothing is reset or awarded right away).
                same = (was.get("reset_day"), was.get("reset_time")) == (row.get("reset_day"), row.get("reset_time"))
                row["last_reset"] = was.get("last_reset") if same else None
            # "Full pott!": every row full at the same time (counted when the last one becomes full).
            b["pot"] = int(stored.get("pot") or 0)
            b.pop("pot_ready", None)  # (before 0.0.167)
            b.pop("pot_undo", None)
            if stored.get("pot_undo"):
                b["pot_undo"] = stored["pot_undo"]
        elif b["type"] == "aquarium":
            # The fish, the layout and when the plants were planted are the server's (changed with
            # board_aquarium and by "Full pott!"); the panel sends the settings.
            was = stored or aquarium.new_tank()
            for k in ("seed", "fish", "planted", "last_week", "moves"):
                b[k] = was.get(k)
            aquarium.clean_settings(b)
        return b

    def preview_board(self, draft: dict[str, Any], stored: dict[str, Any], local: dict[str, Any] | None) -> dict[str, Any]:
        """The editor's preview of a board not saved yet: its settings (`draft`, as Save merges them) and what the panel
        changed that Save sends with commands of their own (`local`): the aquarium's fish and look, emptied rows,
        trophies and "Full pott!"."""
        b = self.merged(copy.deepcopy(draft), stored)
        local = local or {}
        if b["type"] == "aquarium":
            for k in ("seed", "fish", "moves", "planted"):
                if k in local:
                    b[k] = copy.deepcopy(local[k])
        elif b["type"] == "progress":
            mine = {r.get("id"): r for r in local.get("rows") or [] if isinstance(r, dict)}
            for row in b.get("rows", []):
                if row["id"] in mine:
                    row["filled"] = min(row["parts"], max(0, int(mine[row["id"]].get("filled") or 0)))
                    row["trophies"] = max(0, int(mine[row["id"]].get("trophies") or 0))
            if "pot" in local:
                b["pot"] = max(0, int(local.get("pot") or 0))
        return b

    async def async_set(self, boards: list[dict[str, Any]], night: dict[str, Any]) -> None:
        old = {b["id"]: b for b in self.boards}
        for b in boards:
            b["id"] = b.get("id") or _new_id()
            self.merged(b, old.get(b["id"]))
            self._folders.pop(b["id"], None)
        self.boards = boards
        ids = {b["id"] for b in boards}
        self.overrides = {k: v for k, v in self.overrides.items() if v in ids}
        self.night = night
        await self.async_save()

    # ------------------------------------------------------------------ checklists
    def _event(self, b: dict[str, Any], kind: str, values: dict[str, Any] | None = None) -> None:
        if sounds := self.p.objects.get("sounds"):
            sounds.fire_event(b, kind, f"b:{b['id']}", {"routine": b.get("title", ""), **(values or {})})

    def _check_shown(self) -> None:
        """A board that starts being shown somewhere plays its "start" sound (once, however many screens).
        An aquarium that is shown gets the fish that are waiting for it (20 s later)."""
        now = self.showing.shown_ids()
        if self._shown_prev is not None:
            for b in self.boards:
                if b["id"] in now and b["id"] not in self._shown_prev:
                    self._event(b, "start")
        self._shown_prev = now
        changed = False
        for b in self.boards:
            if b["type"] == "aquarium":
                # Shown: waiting fish are dropped in 20 s later. No longer shown before that: they wait again (and are
                # dropped in from above next time, instead of just being there).
                changed |= aquarium.arrive_pending(b) if b["id"] in now else aquarium.wait_again(b)
        if changed:
            self.p.create_task(self.async_save())

    # ------------------------------------------------------------------ the aquarium
    def _aquarium_reward(self) -> tuple[str, str, str | None, list[str]] | None:
        """A "Full pott!" on a homework board: a new fish in the aquarium (at most one a week); too many fish: the
        oldest goes into the freezer. (aquarium id, fish id, the week before, frozen ids) – for undoing it."""
        shown = self.showing.shown_ids()
        for b in self.boards:
            if b["type"] == "aquarium":
                week = b.get("last_week")
                if fish := aquarium.reward(b, dt_util.now(), b["id"] in shown):
                    return b["id"], fish["id"], week, aquarium.enforce(b, spare=fish["id"])
        return None

    async def async_aquarium(self, board_id: str, action: str, fish: dict[str, Any] | None = None, item: str | None = None) -> None:
        b = self.board(board_id)
        if b["type"] != "aquarium":
            raise error(tr(self.p.language, "Tavlan finns inte"))
        school = b.setdefault("fish", [])
        if action == "add":
            # Random looks for whatever is not given (a fish made in the panel gives everything).
            given = {k: v for k, v in (fish or {}).items() if k in ("kind", "pattern", "c1", "c2", "c3", "name", "size", "count", "keep") and v not in (None, "")}
            school.append(new := aquarium.new_fish(given.pop("kind", None), taken=[f for f in school if not f.get("frozen")], **given))
            aquarium.enforce(b, spare=new["id"])
        elif action == "update":
            old = next((f for f in school if f["id"] == (fish or {}).get("id")), None)
            if old is None:
                raise error(tr(self.p.language, "Fisken finns inte"))
            keep = {k: old[k] for k in ("id", "born", "arrive", "frozen") if k in old}
            old.update(aquarium.clean_fish({**old, **(fish or {}), **keep}))
            if not (fish or {}).get("keep", old.get("keep")):
                old.pop("keep", None)
        elif action == "remove":
            b["fish"] = [f for f in school if f["id"] != (fish or {}).get("id")]
        elif action in ("freeze", "revive"):
            f = next((x for x in school if x["id"] == (fish or {}).get("id")), None)
            if f is None:
                raise error(tr(self.p.language, "Fisken finns inte"))
            if action == "freeze" and not f.get("frozen"):
                aquarium.freeze(f)
            elif action == "revive" and f.get("frozen"):
                aquarium.revive(b, f, b["id"] in self.showing.shown_ids())
        elif action == "new_tank":
            b["seed"] = aquarium.new_tank()["seed"]  # a new layout; the fish and the plants' age stay
            b["moves"] = {}
        elif action == "move" and item in aquarium.MOVABLE:
            moves = b["moves"] = dict(b.get("moves") or {})  # a new place for one thing (counted; the display page picks the spot)
            moves[item] = int(moves.get(item) or 0) + 1
        await self.async_save()

    async def async_aquarium_restore(self, board_id: str, data: dict[str, Any]) -> None:
        """An aquarium from a file the panel saved (Download): its fish (with their age), its look (seed and the
        things' places) and when the plants were planted. The settings come with the board itself (Save)."""
        b = self.board(board_id)
        if b["type"] != "aquarium":
            raise error(tr(self.p.language, "Tavlan finns inte"))
        fish = [aquarium.clean_fish({**f, "arrive": None}) for f in data.get("fish") or [] if isinstance(f, dict)]
        ids: set[str] = set()
        for f in fish:  # (ids unique, also if the file was edited by hand)
            while f["id"] in ids:
                f["id"] = aquarium.clean_fish({})["id"]
            ids.add(f["id"])
        b["fish"] = fish
        if isinstance(data.get("seed"), int):
            b["seed"] = data["seed"]
        b["moves"] = {k: int(v) for k, v in (data.get("moves") or {}).items() if k in aquarium.MOVABLE and isinstance(v, int) and v >= 0}
        if isinstance(data.get("planted"), int):
            b["planted"] = data["planted"]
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
        """One part more (or less) filled in. A row that becomes full earns a trophy at once (a "−" on a full row
        takes it back); every row full at the same time earns "Full pott!". Then the board is done until there is
        new homework (a row emptied): no more +/−, only "Undo" for POT_UNDO_SECONDS."""
        _b, row = self._progress_row(board_id, row_id)
        if self._all_full(_b):
            return  # done (the remote control shows no +/−)
        parts = max(1, int(row.get("parts") or 1))
        before = int(row.get("filled") or 0)
        row["filled"] = max(0, min(parts, before + delta))
        row_full = before < parts <= row["filled"]
        if before >= parts > row["filled"]:
            row["trophies"] = max(0, int(row.get("trophies") or 0) - 1)
        pot = row_full and self._all_full(_b)
        if row_full:
            row["trophies"] = int(row.get("trophies") or 0) + 1
        if pot:
            _b["pot"] = int(_b.get("pot") or 0) + 1
        await self.async_save()
        if row_full and not pot:  # (with "Full pott!" only its sound – it would cut the row's off anyway)
            self._event(_b, "row", {"step": row.get("name", "")})  # a subject full
        if pot:
            self._event(_b, "done")  # "Full pott!"
            undo = {"at": int(time.time() * 1000), "row": row["id"]}
            if reward := self._aquarium_reward():
                undo.update(aquarium=reward[0], fish=reward[1], week=reward[2], frozen=reward[3])
            _b["pot_undo"] = undo
            await self.async_save()

    async def async_progress_undo(self, board_id: str) -> None:
        """The remote control's "Undo" (within POT_UNDO_SECONDS of "Full pott!"): the last part is taken back – with
        its trophy, the "Full pott!" and the new fish (the week's fish is free again)."""
        b = self.board(board_id)
        undo = b.pop("pot_undo", None)
        if not undo or time.time() * 1000 - undo["at"] > POT_UNDO_SECONDS * 1000:
            await self.async_save()
            raise error(tr(self.p.language, "För sent att ångra"))
        row = next((r for r in b.get("rows") or [] if r["id"] == undo["row"]), None)
        if row:
            row["filled"] = max(0, int(row.get("filled") or 0) - 1)
            row["trophies"] = max(0, int(row.get("trophies") or 0) - 1)
        b["pot"] = max(0, int(b.get("pot") or 0) - 1)
        if undo.get("aquarium") and (aq := next((x for x in self.boards if x["id"] == undo["aquarium"]), None)):
            aq["fish"] = [f for f in aq.get("fish") or [] if f["id"] != undo.get("fish")]
            aq["last_week"] = undo.get("week")
            for f in aq["fish"]:  # back from the freezer (they never left the tank on the screen for long)
                if f["id"] in (undo.get("frozen") or []):
                    f.pop("frozen", None)
        await self.async_save()

    @staticmethod
    def pot_undo_until(b: dict[str, Any]) -> int:
        """Until when (ms) the last "Full pott!" can be undone (0 = it can't)."""
        undo = b.get("pot_undo")
        until = undo["at"] + POT_UNDO_SECONDS * 1000 if undo else 0
        return until if until > time.time() * 1000 else 0

    @staticmethod
    def _all_full(b: dict[str, Any]) -> bool:
        rows = b.get("rows") or []
        return bool(rows) and all(int(r.get("filled") or 0) >= max(1, int(r.get("parts") or 1)) for r in rows)

    async def async_pot(self, board_id: str, delta: int) -> None:
        b = self.board(board_id)
        b["pot"] = max(0, int(b.get("pot") or 0) + delta)
        await self.async_save()

    async def async_progress_reset(self, board_id: str, row_id: str) -> None:
        """Empty the row by hand (the trophy it earned stays)."""
        b, row = self._progress_row(board_id, row_id)
        row["filled"] = 0
        b.pop("pot_undo", None)  # new homework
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
        """Every minute: daily resets of checklists, weekly resets of progress rows (emptied),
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
                        row["filled"] = 0  # (the trophy came when the row became full)
                        b.pop("pot_undo", None)  # new homework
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
        try:
            if "manager" in self.p.objects:
                await self.showing.tidy()  # "show now" a routine took over, routines started by hand that are over
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Bildschema: tidying what is shown failed")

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

    @property
    def showing(self):
        return showing_of(self.p)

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
    async def async_board_state(
        self, place: dict[str, Any] | None, image_url: Callable[[str], str], photo_url: Callable[[str, str], str], force: list[str] | None = None,
        draft: dict[str, Any] | None = None, local: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """`draft` = a board as edited in the panel (not saved): shown instead of the stored one with the same id."""
        ids = force if force is not None else (place or {}).get("boards") or []
        out = []
        for board_id in ids:
            b = next((x for x in self.boards if x["id"] == board_id), None)
            if b and draft and draft.get("id") == board_id:
                b = self.preview_board(draft, b, local)
            if b:
                out.append(await self._board_json(b, image_url, photo_url))
        if not out:
            return None
        return {"rotate": int((place or {}).get("rotate") or 30), "list": out}

    async def _board_json(self, b: dict[str, Any], image_url, photo_url) -> dict[str, Any]:
        base = {"id": b["id"], "type": b["type"], "title": b.get("title") or "",
                # How much of the screen it uses ({"w", "h"} in %): on its own, and as half of a split screen
                "scale": b.get("scale"), "scale_split": b.get("scale_split"),
                "clock_view": b.get("clock_view")}  # the clock with it (None = the default)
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
                    "scales": [b.get("left_scale"), b.get("right_scale")]}
        if b["type"] == "aquarium":
            return {**base, **aquarium.board_json(b)}
        if b["type"] == "web":
            return {**base, "url": _web_url(b.get("url")), "zoom": int(b.get("zoom") or 100), "reload": int(b.get("reload") or 0), "clock": bool(b.get("clock"))}  # (clock: before 0.0.160, the default)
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
