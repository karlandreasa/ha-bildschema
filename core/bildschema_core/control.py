"""Show / stop boards and turn screens on / off – shared by the panel, the services and the entities."""

from __future__ import annotations

from typing import Any

from .errors import error
from .i18n import tr
from .platform import Platform

VIEW_NAMES = {"full": "Hela sidan", "timeline": "Bara tidslinjen", "now": "Bara aktuellt moment"}


def _d(p: Platform) -> dict[str, Any]:
    return p.objects


def places(p: Platform) -> list[tuple[str, str]]:
    """Every place a board can be shown: (key, name). The addresses that are on, then the screens."""
    s = _d(p)["manager"].settings
    out: list[tuple[str, str]] = []
    if s.get("http", True):
        out += [(f"http:{v}", f"{tr(p.language, 'Helskärmssidan')} · {tr(p.language, n)}") for v, n in VIEW_NAMES.items()]
    if s.get("https"):
        out += [(f"https:{v}", f"DAKboard (https) · {tr(p.language, n)}") for v, n in VIEW_NAMES.items()]
    for sc in s.get("screens") or []:
        out.append((f"screen:{sc['id']}", sc.get("name") or sc.get("type") or sc["id"]))
    return out


def find_place(p: Platform, wanted: str) -> str:
    """A place by key ("http:full", "screen:abc") or by name (a screen's name, any case)."""
    low = (wanted or "").strip().lower()
    for key, name in places(p):
        if wanted == key or name.strip().lower() == low or key.split(":", 1)[1] == wanted:
            return key
    raise error(tr(p.language, "Platsen finns inte: {name}", name=wanted))


def screen(p: Platform, screen_id: str) -> dict[str, Any] | None:
    return next((x for x in _d(p)["screens"]._screens() if x["id"] == screen_id), None)  # noqa: SLF001


def find_screen(p: Platform, wanted: str) -> dict[str, Any]:
    low = (wanted or "").strip().lower()
    for sc in _d(p)["screens"]._screens():  # noqa: SLF001
        if wanted in (sc["id"], f"screen:{sc['id']}") or (sc.get("name") or "").strip().lower() == low:
            return sc
    raise error(tr(p.language, "Skärmen finns inte: {name}", name=wanted))


async def async_show(p: Platform, place: str, board_id: str) -> None:
    """Show a board now on one address or screen (a screen that is off is turned on)."""
    d = _d(p)
    await d["boards"].async_show(place, board_id)
    if place.startswith("screen:"):
        sid = place.split(":", 1)[1]
        sc, screens = screen(p, sid), d["screens"]
        # Turn it on with the page, unless Bildschema already has the page open there.
        if sc and not screens.is_showing(sc):
            p.create_task(screens._safe(sc, "on"))  # noqa: SLF001


async def async_stop(p: Platform, place: str) -> None:
    """Stop "show now"; a screen is put back (and turned off if it was off before)."""
    d = _d(p)
    await d["boards"].async_stop_showing(place)
    if place.startswith("screen:"):
        sid = place.split(":", 1)[1]
        sc, screens = screen(p, sid), d["screens"]
        # Put back only what Bildschema turned on/switched itself (a TV it never touched stays as it is).
        if sc and screens.is_showing(sc) and not screens._needed_soon(sc):  # noqa: SLF001
            p.create_task(screens._safe(sc, "end"))  # noqa: SLF001


async def async_screen(p: Platform, sc: dict[str, Any], on: bool) -> None:
    """Open the display page on a screen (turning it on), or put the screen back as it was."""
    screens = _d(p)["screens"]
    if on:
        await screens._safe(sc, "on")  # noqa: SLF001
    else:
        await _d(p)["boards"].async_stop_showing(f"screen:{sc['id']}")
        await screens._safe(sc, "end" if sc.get("type") not in ("pi", "local") else "off")  # noqa: SLF001
