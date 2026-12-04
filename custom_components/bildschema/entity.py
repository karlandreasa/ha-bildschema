"""Entities so boards and screens can be switched from the rest of Home Assistant (dashboards, automations)."""

from __future__ import annotations

from typing import Any, Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, VERSION


def device_info() -> DeviceInfo:
    return DeviceInfo(identifiers={(DOMAIN, "bildschema")}, name="Bildschema", manufacturer="SERVAND.se", sw_version=VERSION)


class BildschemaEntity(Entity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._attr_device_info = device_info()

    def _listen(self, *sources) -> None:
        for src in sources:
            self.async_on_remove(src.async_add_listener(self._update))

    @callback
    def _update(self) -> None:
        if self.hass and self.entity_id:
            self.async_write_ha_state()


def track_new(hass: HomeAssistant, entry: ConfigEntry, keys: Callable[[], list[str]], make: Callable[[str], Entity], add) -> None:
    """Add entities for places/screens now, and for new ones when settings change."""
    made: set[str] = set()

    @callback
    def refresh() -> None:
        new = [k for k in keys() if k not in made]
        made.update(new)
        if new:
            add([make(k) for k in new])

    refresh()
    entry.async_on_unload(hass.data[DOMAIN]["manager"].async_add_listener(refresh))
