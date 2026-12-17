"""What every screen shows – decided in one place.

The display pages, the panel's preview, the remote control and the screens' power plan all ask here, so they
always agree. Nothing here changes anything: what runs out (a routine started by hand that is over, "show now" a
routine has taken over) is tidied away by `tidy()`, which runs on a timer.

A screen is a page with addresses of its own (the whole page, and if added: only the timeline / only the current
step): a TV, a Raspberry Pi, this computer's HDMI output, or just a page ("web": any browser; "https": the same over
HTTPS, to be shown inside other services such as DAKboard). Routines, untimed routines and boards by the calendar are
on every screen unless the screen is unticked for them. Each screen can have one board of its own for when nothing
else is shown – a screen that can be turned on is then kept on.

What a screen shows, in order:
1. "Show now" (a board pressed by hand) – until a routine for this screen starts after the press.
2. Two things at once (a routine and an untimed routine, two untimed routines, or one of them and a board by the
   calendar): the screen is split, the one that began first on the left (unless the screen says no).
3. A routine (started by hand wins, then the one that began last; one shown before its start with a countdown;
   one just over, for its linger time).
4. A board by the calendar, else the screen's own board (not at night, unless chosen).
5. At night: black.
"""

from __future__ import annotations

from datetime import datetime, time as dtime, timedelta
from typing import Any

from .boards import _hm, window_times
from .clock import dt_util
from .const import PI_LIKE, TV_TYPES, VIEWS
from .screens import show_before

DONE_SHOWN_MS = 60000  # a routine that is over shows "✓ Done" this long before the boards take over
LAYOUTS = ("full", *VIEWS)


def _ms(value: datetime) -> int:
    return int(value.timestamp() * 1000)


# ---------------------------------------------------------------- who is on which screen
def screen_of(settings: dict[str, Any], screen_id: str | None) -> dict[str, Any] | None:
    return next((x for x in settings.get("screens") or [] if screen_id and x.get("id") == screen_id), None)


def routine_on(settings: dict[str, Any], routine: dict[str, Any], screen_id: str | None) -> bool:
    """Is the routine on this screen? Its own choice, else the default under Settings (None = every screen).
    A page that is no screen (an old address whose screen was removed) shows everything."""
    if not screen_id:
        return True
    chosen = routine.get("screens")
    if chosen is None:
        chosen = settings.get("default_screens")
    return chosen is None or screen_id in chosen


def inst_on(settings: dict[str, Any], inst: dict[str, Any], screen_id: str | None) -> bool:
    """A run of a routine on this screen: by the calendar the routine's screens; started by hand the screens it was
    started on (its own, or the ones chosen with "Show now on"; a later start on some of them took those over)."""
    screens = inst.get("screens")
    if screens is not None:
        return not screen_id or screen_id in screens
    return routine_on(settings, inst["routine"], screen_id)


def board_on(board: dict[str, Any], screen_id: str | None) -> bool:
    """A board shown by the calendar: on its screens (None = every screen), like a routine."""
    chosen = board.get("screens")
    return not screen_id or chosen is None or screen_id in chosen


def routine_screens(settings: dict[str, Any], routine: dict[str, Any]) -> list[str]:
    """The (active) screens a routine is shown on."""
    return [sc["id"] for sc in settings.get("screens") or [] if sc.get("enabled", True) is not False and routine_on(settings, routine, sc["id"])]


def can_power(screen: dict[str, Any] | None) -> bool:
    return bool(screen) and (screen.get("type") in TV_TYPES or screen.get("type") in PI_LIKE)


class Showing:
    """The one place that decides what a screen shows (see the module's text)."""

    def __init__(self, platform) -> None:
        self.p = platform

    @property
    def m(self):
        return self.p.objects.get("manager") or self.p.objects["boards"].manager

    @property
    def b(self):
        return self.p.objects.get("boards")

    # ------------------------------------------------------------ which screen a page is
    def page(self, screen_id: str | None, scheme: str) -> str | None:
        """The screen a display page belongs to: the one in its address, else (the full-screen page's old address,
        without a screen) the page screen it became – "Helskärmssidan" over http, the https page over https."""
        if screen_id:
            return screen_id
        sc = next((x for x in self.m.settings.get("screens") or [] if x.get("legacy") == scheme), None)
        return sc["id"] if sc else None

    def layout(self, url_view: str | None, routine: dict[str, Any] | None) -> str:
        """What part of the page: the address's (whole page, only the timeline, only the current step); a whole
        page shows what the routine chose (both parts, only the list of steps, or only the current step)."""
        view = url_view if url_view in LAYOUTS else "full"
        if view == "full" and routine:
            d = routine.get("display")
            return {"list": "timeline", "now": "now"}.get(d, "full")
        return view

    # ------------------------------------------------------------ routines
    def _instances(self, events: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        """Every run of a routine (by hand and from the calendar), from the last calendar read unless given."""
        return self.m._instances(self.m._events if events is None else events)  # noqa: SLF001

    def runs_for(self, screen_id: str | None, instances: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [i for i in instances if inst_on(self.m.settings, i, screen_id)]

    def pick_routine(self, screen_id: str | None, now: datetime, runs: list[dict[str, Any]]) -> dict[str, Any] | None:
        """The run a screen shows: running (started by hand first, else the one that began last), else one shown
        before its start, else one that just ended (for the linger time)."""
        linger = timedelta(minutes=float(self.m.settings.get("linger_minutes") or 0))
        running = [i for i in runs if i["start"] <= now < i["end"]]
        if running:
            return max(running, key=lambda i: (i["manual"], i["start"]))
        upcoming = sorted((i for i in runs if now < i["start"] <= now + show_before(i["routine"], screen_id)), key=lambda i: i["start"])
        if upcoming:
            return upcoming[0]
        finished = sorted((i for i in runs if i["end"] <= now < i["end"] + linger), key=lambda i: i["end"])
        return finished[-1] if finished else None

    def next_run(self, runs: list[dict[str, Any]], now: datetime, current: dict[str, Any] | None) -> dict[str, Any] | None:
        return min((i for i in runs if i["start"] > now and i is not current), key=lambda i: i["start"], default=None)

    # ------------------------------------------------------------ boards
    def calendar_boards(self, screen_id: str | None, now: datetime | None = None) -> list[tuple[str, datetime]]:
        """Boards shown by the calendar now on this screen – an event named like the board, as for routines:
        [(board id, when its event began)]."""
        b = self.b
        if not b:
            return []
        now = now or dt_util.now()
        out: dict[str, datetime] = {}
        for bid, s, e in b.board_events():
            board = next((x for x in b.boards if x["id"] == bid), None)
            if board and s <= now < e and board_on(board, screen_id):
                out[bid] = min(out.get(bid, s), s)
        return sorted(out.items(), key=lambda x: x[1])

    def idle_board(self, screen_id: str | None, now: datetime | None = None) -> str | None:
        """The screen's board for when nothing else is shown (not at night, unless chosen)."""
        sc = screen_of(self.m.settings, screen_id)
        bid = (sc or {}).get("board")
        b = self.b
        if not bid or not b or not any(x["id"] == bid for x in b.boards):
            return None
        if b.night_now(now or dt_util.now()) and not sc.get("board_night"):
            return None
        return bid

    def show_now(self, screen_id: str | None, runs: list[dict[str, Any]], now: datetime) -> str | None:
        """The board shown here with "show now" – unless a routine for this screen has started since the press."""
        b = self.b
        if not b or not screen_id:
            return None
        key = f"screen:{screen_id}"
        bid = b.overrides.get(key)
        if not bid or not any(x["id"] == bid for x in b.boards):
            return None
        at = b.override_at.get(key, 0)
        if any(i["start"] <= now < i["end"] and _ms(i["start"]) > at for i in runs):
            return None  # a routine began after the press: it takes over
        return bid

    # ------------------------------------------------------------ the decision
    async def decide(self, screen_id: str | None, part: str | None = None, now: datetime | None = None) -> dict[str, Any]:
        """What a screen shows now: {"routine": run|None, "next": run|None, "boards": [ids]|None, "rotate",
        "split": [refs]|None, "night"}. `part`: one half of a split screen ("r:<id>", "b:<id>" or "boards")."""
        events = await self.m._async_display_events()  # noqa: SLF001 – the calendar (cached)
        now = now or dt_util.utcnow()
        runs = self.runs_for(screen_id, self._instances(events))
        out: dict[str, Any] = {"routine": None, "next": None, "boards": None, "rotate": 30, "split": None, "night": False}
        if part:
            if part.startswith("r:"):
                out["routine"] = self.pick_routine(screen_id, now, [i for i in runs if i["routine"]["id"] == part[2:]])
            elif part == "boards":
                out["boards"] = [bid for bid, _ in self.calendar_boards(screen_id, dt_util.as_local(now))] or None
            else:
                out["boards"] = [part[2:]]
            return out
        out["next"] = self.next_run(runs, now, None)
        if (bid := self.show_now(screen_id, runs, now)) is not None:
            out["boards"] = [bid]
            return out
        current = self.pick_routine(screen_id, now, runs)
        out["next"] = self.next_run(runs, now, current)
        if (split := self.split(screen_id, runs, now)) is not None:
            out["split"] = split
            return out
        over = current is not None and now >= current["end"] + timedelta(milliseconds=DONE_SHOWN_MS)
        local = dt_util.as_local(now)
        ids = [bid for bid, _ in self.calendar_boards(screen_id, local)] or ([x] if (x := self.idle_board(screen_id, local)) else [])
        if current is not None and not (over and ids):
            out["routine"] = current
            return out
        if ids:
            out["boards"] = ids
        elif self.b and self.b.night_now(local):
            out["night"] = True
        return out

    async def async_state(self, screen_id: str | None, image_url, photo_url, sound_url=None, still_url=None,
                          part: str | None = None, url_view: str | None = None, preview: dict[str, Any] | None = None) -> dict[str, Any]:
        """The display page's state for a screen (the same for the page on the screen and the panel's preview).
        `preview`: a routine as if started `position` seconds ago, or a board ({"board": id}) – shown in the panel
        only, nothing on the screens changes."""
        d = await self.decide(screen_id, part)
        if preview:
            d = {**d, "routine": None, "boards": None, "split": None, "night": False}
        state = await self.m.async_display_state(image_url, sound_url, still_url, preview=preview if preview and preview.get("routine") else None,
                                                 screen_id=screen_id, decision=d)
        b = self.b
        state["rev"] = b.rev if b else 0
        ids = [preview["board"]] if preview and preview.get("board") else d["boards"]
        if ids and b:
            board = await b.async_board_state({"rotate": d["rotate"]}, image_url, photo_url, force=ids, draft=(preview or {}).get("board_draft"),
                                                local=(preview or {}).get("board_local"))
            if board:
                state["board"] = board
                state["routine"] = None
        if d["split"]:
            state["split"] = {"parts": d["split"], "ratio": 50}
            state["routine"] = None
        if d["night"]:
            state["night"] = True
        sc = screen_of(self.m.settings, screen_id) or {}
        state["layout"] = self.layout(url_view, state.get("routine"))
        state["clock_view"] = cv = self.clock_view(state, url_view)
        if (url_view if url_view in ("timeline", "now") else "full") in (sc.get("no_clock") or []):
            # This address of the screen: never the clock – whatever is shown, also nothing (the idle page).
            cv = state["clock_view"] = cv or {k: {**self.CLOCK_BASE, "on": False} for k in ("clock", "title")}
            cv["clock"] = {**cv["clock"], "on": False}
        state["clear"] = bool(sc.get("clear"))
        return state

    # Boards that fill the whole screen: the clock is on top of them, in the corner (the web page: none) unless set.
    FULL_BOARDS = ("photos", "aquarium", "web")
    CLOCK_BASE = {"on": True, "pos": "tc", "size": 100, "mode": "room"}

    def clock_view(self, state: dict[str, Any], url_view: str | None = None) -> dict[str, Any] | None:
        """The clock and the routine's name with what is shown: the routine's or board's own setting, else the default
        (under Appearance; boards filling the screen: the clock on top in the bottom right corner – a web page only if
        chosen – and no name). Only a part of a routine (its Display, unless it has its own setting) and the screen's
        extra addresses: none. None = nothing shown (the idle page)."""
        dflt = self.m.settings.get("clock_view") or {}
        hidden = {k: {**self.CLOCK_BASE, "on": False} for k in ("clock", "title")}

        def view(own: dict[str, Any] | None) -> dict[str, Any]:
            return {k: {**self.CLOCK_BASE, **(dflt.get(k) or {}), **((own or {}).get(k) or {})} for k in ("clock", "title")}
        if state.get("split"):
            return view(None)
        if r := state.get("routine"):
            if url_view in ("timeline", "now"):
                return hidden
            if state.get("layout", "full") != "full" and not r.get("clock_view"):
                return hidden
            return view(r.get("clock_view"))
        lst = (state.get("board") or {}).get("list") or []
        if not lst:
            return None
        b = lst[0]
        if not b.get("clock_view") and b.get("type") in self.FULL_BOARDS:
            return {"clock": {"on": b.get("type") != "web" or bool(b.get("clock")), "pos": "br", "size": 100, "mode": "overlay"},
                    "title": {**self.CLOCK_BASE, "on": False}}
        # (a board has no name under the clock – an empty one took a band of its own, black above the board)
        return {**view(b.get("clock_view")), "title": {**self.CLOCK_BASE, "on": False}}

    def split(self, screen_id: str | None, runs: list[dict[str, Any]], now: datetime) -> list[str] | None:
        """Two things at once: [left, right], the one that began first on the left. At most one routine (the one the
        screen would show), untimed routines beside it, and boards on a schedule."""
        sc = screen_of(self.m.settings, screen_id)
        if sc is not None and sc.get("split") is False:
            return None
        running = [i for i in runs if i["start"] <= now < i["end"]]
        timed = [i for i in running if not i["routine"].get("agenda")]
        items = [(i["start"], f"r:{i['routine']['id']}") for i in
                 ([max(timed, key=lambda i: (i["manual"], i["start"]))] if timed else []) + [i for i in running if i["routine"].get("agenda")]]
        if cal := self.calendar_boards(screen_id, dt_util.as_local(now)):
            items.append((dt_util.as_utc(cal[0][1]), "boards"))
        if len(items) < 2:
            return None
        items.sort(key=lambda x: x[0])
        return [p for _, p in items[:2]]

    # ------------------------------------------------------------ for the screens' power
    def windows(self, screen: dict[str, Any], ahead: timedelta) -> list[tuple[datetime, datetime, str]]:
        """When a screen is to be on (UTC): (on, off, why). A routine: from its wake-up time (or earlier, if shown
        before its start) to its end + linger; boards: their rules that turn the screen on ("when no routine is
        running" with it keeps the screen on); "show now": while it lasts."""
        sid = screen["id"]
        now = dt_util.utcnow()
        before = timedelta(minutes=float(screen.get("minutes_before") or 0))
        linger = timedelta(minutes=float(self.m.settings.get("linger_minutes") or 0))
        out: list[tuple[datetime, datetime, str]] = []
        for inst in self.runs_for(sid, self._instances()):
            on = inst["start"] - max(before, show_before(inst["routine"], sid))
            if on <= now + ahead and now < inst["end"] + linger:
                out.append((on, inst["end"] + linger, f"r|{inst['routine']['id']}|{inst['start'].timestamp():.0f}"))
        b = self.b
        if b:
            # Boards by the calendar (like routines), and the screen's own board: kept on while it shows it.
            for bid, start, end in b.board_events():
                board = next((x for x in b.boards if x["id"] == bid), None)
                if board and board_on(board, sid) and start - before <= now + ahead and now < end:
                    out.append((dt_util.as_utc(start) - before, dt_util.as_utc(end), f"b|{bid}|{start.timestamp():.0f}"))
            if screen.get("board") and any(x["id"] == screen["board"] for x in b.boards):
                for s, e in self.idle_windows(screen, ahead):
                    out.append((s, e, f"idle|{s.timestamp():.0f}"))
            if b.overrides.get(f"screen:{sid}"):
                out.append((now - timedelta(seconds=1), now + ahead, "show"))
        return out

    def idle_windows(self, screen: dict[str, Any], ahead: timedelta) -> list[tuple[datetime, datetime]]:
        """When a screen shows its own board (UTC): all the time, except the night unless chosen. Whole days, so
        the windows stay the same from one check to the next."""
        b = self.b
        now = dt_util.now()
        night = b.night if b else {}
        if night.get("enabled") and not screen.get("board_night"):
            return [(dt_util.as_utc(s), dt_util.as_utc(e)) for s, e in
                    window_times(now, _hm(night.get("to"), "06:00"), _hm(night.get("from"), "22:00"), None, ahead)]
        day = datetime.combine(now.date(), dtime(0), now.tzinfo)
        return [(dt_util.as_utc(day + timedelta(days=n)), dt_util.as_utc(day + timedelta(days=n + 1))) for n in range(-1, ahead.days + 2)]

    def needed(self, screen: dict[str, Any], margin: timedelta = timedelta(minutes=5)) -> bool:
        """Is the screen needed now, or within its wake-up time + margin (so it is not turned off in between)?"""
        now = dt_util.utcnow()
        return any(on - margin <= now < off - timedelta(seconds=30) for on, off, _ in self.windows(screen, timedelta(days=1)))

    # ------------------------------------------------------------ the whole house
    def shown_ids(self) -> set[str]:
        """The boards on some screen now (by hand or by their rules), with the boards inside split screens."""
        b = self.b
        if not b:
            return set()
        ids = set(b.overrides.values())
        local = dt_util.now()
        ids.update(bid for bid, s, e in b.board_events() if s <= local < e)
        for sc in self.m.settings.get("screens") or []:
            if sc.get("enabled", True) is not False and (x := self.idle_board(sc["id"], local)):
                ids.add(x)
        for x in b.boards:
            if x["id"] in ids and x["type"] == "split":
                ids.update(y[2:] for y in (x.get("left"), x.get("right")) if (y or "").startswith("b:"))
        return ids

    async def tidy(self) -> None:
        """Clear what has run out: "show now" that a routine has taken over (and boards that are gone), and
        routines started by hand that are over (after the linger time)."""
        b = self.b
        now = dt_util.utcnow()
        instances = self._instances(await self.m._async_display_events())  # noqa: SLF001
        if b:
            for key in list(b.overrides):
                sid = key.split(":", 1)[1]
                runs = self.runs_for(sid, instances)
                if b.overrides[key] and self.show_now(sid, runs, now) is None:
                    await b.async_stop_showing(key)
        await self.m.async_prune(now)




def of(p) -> Showing:
    """The platform's Showing (made on first use, e.g. in tests that build the parts by hand)."""
    s = p.objects.get("showing")
    if s is None:
        s = Showing(p)
        p.objects["showing"] = s
    return s
