"""Stored data from 0.0.148 made into today's form (once, when 0.0.149 or later first starts).

Before 0.0.149 boards were chosen per "place": each address of the display page (whole page / only the timeline /
only the current step, over http and https) and each screen, and a screen without boards of its own showed the full
page's (without being turned on for them). Now the full page and the https page are screens of their own (types
"web"/"https"; their old addresses go on working, other parts of the page are addresses of the same screen), each
screen has one board for when nothing else is shown, and boards by the calendar have screens like routines.

Older leftovers go too (from here on only the latest version's data is read): "only the list" for untimed routines,
the sizes in three steps, the wake-up light per step, routines chosen per screen, the delay before start.
"""

from __future__ import annotations

from typing import Any

FORMAT = 149  # settings["format"]: the data is in today's form
LEGACY = {"http": "page", "https": "https"}  # the old full-screen addresses -> the page screens they became
OLD_SIZE = {2: {"w": 80, "h": 80}, 3: {"w": 60, "h": 60}}


def _scale(item: dict[str, Any], new: str, old: str) -> None:
    if item.get(new) is None and item.get(old) in OLD_SIZE:
        item[new] = dict(OLD_SIZE[item[old]])
    item.pop(old, None)


def migrate(p, settings: dict[str, Any], routines: list[dict[str, Any]], data: dict[str, Any], names: dict[str, str]) -> list[str]:
    """`data` = the boards' storage, changed in place (as are settings and routines). Returns notes for the user
    (screens that showed several boards in turn and now show the first)."""
    notes: list[str] = []
    places = data.pop("places", None) or {}
    overrides = data.get("overrides") or {}
    boards = data.get("boards") or []
    board_ids = {b["id"] for b in boards}
    screens = settings.setdefault("screens", [])
    ids = {sc["id"] for sc in screens}

    def used(key: str) -> bool:
        pl = places.get(key) or {}
        return (pl.get("mode", "off") != "off" and bool(pl.get("boards"))) or key in overrides

    # The full page and the https page become screens (the full page always: its address is in tablets).
    new = []
    for scheme, sid in LEGACY.items():
        wanted = scheme == "http" or settings.get("https") or any(used(f"https:{v}") for v in ("full", "timeline", "now"))
        if not wanted or sid in ids:
            continue
        views = [v for v in ("timeline", "now") if used(f"{scheme}:{v}")]
        screens.append({"id": sid, "name": names["page" if scheme == "http" else "https"], "type": "web" if scheme == "http" else "https",
                        "enabled": True, "legacy": scheme, "views": views, "minutes_before": 0, "turn_off": False})
        ids.add(sid)
        new.append(sid)
    # Every page showed every routine before: so do the new ones (routines with a list of screens get them).
    if isinstance(settings.get("default_screens"), list):
        settings["default_screens"] = [*settings["default_screens"], *new]
    for r in routines:
        if isinstance(r.get("screens"), list):
            r["screens"] = [*r["screens"], *new]

    # Each screen's own board: from its own place ("when no routine is running"); the page screens from their
    # addresses (whole page first). A TV that only showed the full page's boards gets none.
    def own_places(sc: dict[str, Any]) -> list[str]:
        if sc.get("legacy"):
            return [f"{sc['legacy']}:{v}" for v in ("full", "timeline", "now")]
        return [f"screen:{sc['id']}"]

    calendar: dict[str, set[str]] = {}
    for sc in screens:
        sc.pop("routines", None)
        sc.setdefault("views", [])
        for key in own_places(sc):
            pl = places.get(key) or {}
            if pl.get("mode", "off") == "off":
                continue
            ids_here = [b for b in pl.get("boards") or [] if b in board_ids]
            if pl.get("mode") == "idle" and ids_here and not sc.get("board"):
                sc["board"], sc["board_night"] = ids_here[0], bool(pl.get("night"))
                if len(ids_here) > 1:
                    notes.append(sc.get("name") or sc["id"])
            elif pl.get("mode") in ("calendar", "schedule"):
                for b in ids_here:
                    calendar.setdefault(b, set()).add(sc["id"])
    # Boards by the calendar: on the screens that showed them so; other boards on none (no old event wakes them).
    for b in boards:
        b["screens"] = [s for s in (sc["id"] for sc in screens) if s in calendar.get(b["id"], set())]
        _scale(b, "scale", "size")
        _scale(b, "scale_split", "size_split")
        if b.get("type") == "split":
            _scale(b, "left_scale", "left_size")
            _scale(b, "right_scale", "right_size")

    def sid_of(key: str) -> str | None:
        return key[7:] if key.startswith("screen:") else LEGACY.get(key.split(":")[0])

    data["overrides"] = {f"screen:{sid_of(k)}": v for k, v in overrides.items() if sid_of(k) in ids}
    data["override_at"] = {f"screen:{sid_of(k)}": v for k, v in (data.get("override_at") or {}).items() if sid_of(k) in ids}

    # Routines: "only the list" becomes the display choice; the wake-up light per step and its "keep on" go.
    only_list = bool(settings.pop("agenda_list_only", False))
    for r in routines:
        lo = r.pop("list_only", None)
        if r.get("agenda") and not r.get("display") and (lo if lo is not None else only_list):
            r["display"] = "list"
        r.pop("keep_light", None)
        _scale(r, "scale", "size")
        _scale(r, "scale_split", "size_split")
        for step in r.get("steps") or []:
            for k in ("light", "wake_light", "keep_light"):
                step.pop(k, None)
    settings.pop("lead_minutes", None)
    settings["format"] = FORMAT
    data.setdefault("night", {"enabled": False, "from": "22:00", "to": "06:00"})
    return notes


async def async_accounts(p) -> None:
    """Untimed routines, checklists and homework boards without a choice of accounts for the remote control (0.0.107
    and older: everyone) get today's accounts – a new account is then chosen where it should be, like everywhere else."""
    from .api import accounts  # noqa: PLC0415
    m, b = p.objects["manager"], p.objects.get("boards")
    routines = [r for r in m.routines if r.get("agenda") and r.get("remote_users") is None]
    boards = [x for x in (b.boards if b else []) if x.get("type") in ("checklist", "progress") and x.get("remote_users") is None]
    if not routines and not boards:
        return
    ids = [a["id"] for a in await accounts(p)]
    for item in routines + boards:
        item["remote_users"] = list(ids)
    if routines:
        await m.async_save()
    if boards:
        await b.async_save()
