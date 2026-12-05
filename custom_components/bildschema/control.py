"""Show / stop boards and turn screens on / off (the core's control, with Home Assistant as the platform)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .core import control as _c
from .core.control import VIEW_NAMES  # noqa: F401
from .platform_ha import HaPlatform


def places(hass: HomeAssistant) -> list[tuple[str, str]]:
    return _c.places(HaPlatform.of(hass))


def find_place(hass: HomeAssistant, wanted: str) -> str:
    return _c.find_place(HaPlatform.of(hass), wanted)


def screen(hass: HomeAssistant, screen_id: str) -> dict[str, Any] | None:
    return _c.screen(HaPlatform.of(hass), screen_id)


def find_screen(hass: HomeAssistant, wanted: str) -> dict[str, Any]:
    return _c.find_screen(HaPlatform.of(hass), wanted)


async def async_show(hass: HomeAssistant, place: str, board_id: str) -> None:
    await _c.async_show(HaPlatform.of(hass), place, board_id)


async def async_stop(hass: HomeAssistant, place: str) -> None:
    await _c.async_stop(HaPlatform.of(hass), place)


async def async_screen(hass: HomeAssistant, sc: dict[str, Any], on: bool) -> None:
    await _c.async_screen(HaPlatform.of(hass), sc, on)
