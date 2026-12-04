"""Show / stop boards and turn screens on / off – shared by the panel, the services and the entities."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .i18n import tr

VIEW_NAMES = {"full": "Hela sidan", "timeline": "Bara tidslinjen", "now": "Bara aktuellt moment"}


def _d(hass: HomeAssistant) -> dict[str, Any]:
    return hass.data[DOMAIN]


def places(hass: HomeAssistant) -> list[tuple[str, str]]:
    """Every place a board can be shown: (key, name). The addresses that are on, then the screens."""
    s = _d(hass)["manager"].settings
    out: list[tuple[str, str]] = []
    if s.get("http", True):
        out += [(f"http:{v}", f"{tr(hass, 'Helskärmssidan')} · {tr(hass, n)}") for v, n in VIEW_NAMES.items()]
    if s.get("https"):
        out += [(f"https:{v}", f"DAKboard (https) · {tr(hass, n)}") for v, n in VIEW_NAMES.items()]
    for sc in s.get("screens") or []:
        out.append((f"screen:{sc['id']}", sc.get("name") or sc.get("type") or sc["id"]))
    return out


def find_place(hass: HomeAssistant, wanted: str) -> str:
    """A place by key ("http:full", "screen:abc") or by name (a screen's name, any case)."""
    low = (wanted or "").strip().lower()
    for key, name in places(hass):
        if wanted == key or name.strip().lower() == low or key.split(":", 1)[1] == wanted:
            return key
    raise HomeAssistantError(tr(hass, "Platsen finns inte: {name}", name=wanted))


def screen(hass: HomeAssistant, screen_id: str) -> dict[str, Any] | None:
    return next((x for x in _d(hass)["screens"]._screens() if x["id"] == screen_id), None)  # noqa: SLF001


def find_screen(hass: HomeAssistant, wanted: str) -> dict[str, Any]:
    low = (wanted or "").strip().lower()
    for sc in _d(hass)["screens"]._screens():  # noqa: SLF001
        if wanted in (sc["id"], f"screen:{sc['id']}") or (sc.get("name") or "").strip().lower() == low:
            return sc
    raise HomeAssistantError(tr(hass, "Skärmen finns inte: {name}", name=wanted))


async def async_show(hass: HomeAssistant, place: str, board_id: str) -> None:
    """Show a board now on one address or screen (a screen that is off is turned on)."""
    d = _d(hass)
    await d["boards"].async_show(place, board_id)
    if place.startswith("screen:"):
        sid = place.split(":", 1)[1]
        sc, screens = screen(hass, sid), d["screens"]
        # Turn it on with the page, unless Bildschema already has the page open there.
        if sc and not screens.is_showing(sc):
            hass.async_create_task(screens._safe(sc, "on"))  # noqa: SLF001


async def async_stop(hass: HomeAssistant, place: str) -> None:
    """Stop "show now"; a screen is put back (and turned off if it was off before)."""
    d = _d(hass)
    await d["boards"].async_stop_showing(place)
    if place.startswith("screen:"):
        sid = place.split(":", 1)[1]
        sc, screens = screen(hass, sid), d["screens"]
        # Put back only what Bildschema turned on/switched itself (a TV it never touched stays as it is).
        if sc and screens.is_showing(sc) and not screens._needed_soon(sc):  # noqa: SLF001
            hass.async_create_task(screens._safe(sc, "end"))  # noqa: SLF001


async def async_screen(hass: HomeAssistant, sc: dict[str, Any], on: bool) -> None:
    """Open the display page on a screen (turning it on), or put the screen back as it was."""
    screens = _d(hass)["screens"]
    if on:
        await screens._safe(sc, "on")  # noqa: SLF001
    else:
        await _d(hass)["boards"].async_stop_showing(f"screen:{sc['id']}")
        await screens._safe(sc, "end" if sc.get("type") != "pi" else "off")  # noqa: SLF001
