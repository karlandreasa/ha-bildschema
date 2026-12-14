"""One switch per screen: on = the display page is open there (the TV is turned on and switched to it),
off = the screen is put back as it was (input, volume, off if it was off)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import control
from .const import DOMAIN
from .core.const import PAGE_TYPES
from .entity import BildschemaEntity, track_new


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    def keys() -> list[str]:
        # (not the screens that are only a page: there is nothing to turn on)
        return [s["id"] for s in hass.data[DOMAIN]["manager"].settings.get("screens") or [] if s.get("type") not in PAGE_TYPES]

    track_new(hass, entry, keys, lambda k: ScreenSwitch(hass, k), add)


class ScreenSwitch(BildschemaEntity, SwitchEntity):
    _attr_icon = "mdi:television-play"

    def __init__(self, hass: HomeAssistant, screen_id: str) -> None:
        super().__init__(hass)
        self.screen_id = screen_id
        self._attr_unique_id = f"{DOMAIN}_screen_{screen_id}"

    async def async_added_to_hass(self) -> None:
        d = self.hass.data[DOMAIN]
        self._listen(d["screens"], d["manager"])

    @property
    def _screen(self) -> dict[str, Any] | None:
        return control.screen(self.hass, self.screen_id)

    @property
    def name(self) -> str:
        sc = next((s for s in self.hass.data[DOMAIN]["manager"].settings.get("screens") or [] if s["id"] == self.screen_id), None)
        return (sc or {}).get("name") or self.screen_id

    @property
    def available(self) -> bool:
        return self._screen is not None

    @property
    def is_on(self) -> bool:
        sc = self._screen
        return bool(sc) and self.hass.data[DOMAIN]["screens"].is_showing(sc, strict=True)

    async def async_turn_on(self, **kwargs: Any) -> None:
        if sc := self._screen:
            await control.async_screen(self.hass, sc, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        if sc := self._screen:
            await control.async_screen(self.hass, sc, False)
