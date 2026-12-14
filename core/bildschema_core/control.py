"""Show / stop showing and turn screens on / off – the only way the panel, the remote control, the services and the
entities do it: `async_show(ref, screens)` and `async_stop(ref, screens)`, ref = "r:<routine id>" / "b:<board id>"
("r:" / "b:" = any routine / any board; None = everything)."""

from __future__ import annotations

from typing import Any

from .errors import error
from .i18n import tr
from .platform import Platform

def _d(p: Platform) -> dict[str, Any]:
    return p.objects


def places(p: Platform) -> list[tuple[str, str]]:
    """Where a board can be shown now: every screen ("screen:<id>", name)."""
    return [(f"screen:{sc['id']}", sc.get("name") or sc.get("type") or sc["id"]) for sc in _d(p)["manager"].settings.get("screens") or []]


def find_place(p: Platform, wanted: str) -> str:
    """A screen by key ("screen:abc"), id or name (any case)."""
    low = (wanted or "").strip().lower()
    for key, name in places(p):
        if wanted == key or name.strip().lower() == low or key.split(":", 1)[1] == wanted:
            return key
    raise error(tr(p.language, "Skärmen finns inte: {name}", name=wanted))


def screen(p: Platform, screen_id: str) -> dict[str, Any] | None:
    return next((x for x in _d(p)["screens"]._screens() if x["id"] == screen_id), None)  # noqa: SLF001


def find_screen(p: Platform, wanted: str) -> dict[str, Any]:
    low = (wanted or "").strip().lower()
    for sc in _d(p)["screens"]._screens():  # noqa: SLF001
        if wanted in (sc["id"], f"screen:{sc['id']}") or (sc.get("name") or "").strip().lower() == low:
            return sc
    raise error(tr(p.language, "Skärmen finns inte: {name}", name=wanted))


def _ref(p: Platform, ref: str | None) -> tuple[str, str]:
    kind, _, item = (ref or "").partition(":")
    if ref is not None and kind not in ("r", "b"):
        raise error(tr(p.language, "Okänt: {name}", name=ref))
    return kind, item


async def async_show(p: Platform, ref: str, screens: list[str] | None = None) -> None:
    """Show a routine (started now) or a board now – on `screens` (ids), or on its own: the routine's screens, the
    board's calendar screens. A screen that is off is turned on. "Show now" lasts until a routine for the screen
    begins; a routine started by hand takes over only the screens it is shown on."""
    d = _d(p)
    kind, item = _ref(p, ref)
    if kind == "r":
        await d["manager"].async_start_now(item, screens)
        return
    board = d["boards"].board(item)
    ids = [sc["id"] for sc in d["manager"].settings.get("screens") or [] if sc.get("enabled", True) is not False]
    mine = [s for s in (screens if screens is not None else board.get("screens") if board.get("screens") is not None else ids) if s in ids]
    if not mine:
        raise error(tr(p.language, "Tavlan har inga skärmar – välj en skärm."))
    for sid in mine:
        await d["boards"].async_show(f"screen:{sid}", item)
        sc, scr = screen(p, sid), d["screens"]
        # Turn it on with the page, unless Bildschema already has the page open there.
        if sc and not scr.is_showing(sc):
            p.create_task(scr._safe(sc, "on"))  # noqa: SLF001


async def async_stop(p: Platform, ref: str | None = None, screens: list[str] | None = None) -> None:
    """Stop showing: a routine this time (started by hand, or its run from the calendar – the calendar is not
    changed), a board shown now (only on `screens`, if given), or everything. A screen Bildschema turned on or
    switched for it is put back (turned off if it was off), unless something else needs it now."""
    d = _d(p)
    kind, item = _ref(p, ref)
    if kind in ("", "r"):
        await d["manager"].async_stop_now(item or None)
        p.create_task(d["screens"].async_after_stop())
    if kind in ("", "b"):
        for key, bid in list(d["boards"].overrides.items()):
            sid = key.split(":", 1)[1]
            if (item and bid != item) or (screens is not None and sid not in screens):
                continue
            await d["boards"].async_stop_showing(key)
            sc, scr = screen(p, sid), d["screens"]
            # Put back only what Bildschema turned on/switched itself (a TV it never touched stays as it is).
            if sc and scr.is_showing(sc) and not scr._needed_soon(sc):  # noqa: SLF001
                p.create_task(scr._safe(sc, "end"))  # noqa: SLF001


async def async_screen(p: Platform, sc: dict[str, Any], on: bool) -> None:
    """Open the display page on a screen (turning it on), or put the screen back as it was."""
    screens = _d(p)["screens"]
    if on:
        await screens._safe(sc, "on")  # noqa: SLF001
    else:
        await _d(p)["boards"].async_stop_showing(f"screen:{sc['id']}")
        await screens._safe(sc, "end" if sc.get("type") not in ("pi", "local") else "off")  # noqa: SLF001
