"""One select per screen: the board it shows now ("show now") – or none (as usual)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import control
from .const import DOMAIN
from .entity import BildschemaEntity, track_new
from .i18n import tr
from .platform_ha import HaPlatform

TYPE_NAMES = {"highscore": "Highscore", "checklist": "Checklista", "photos": "Fotoram", "web": "Webbsida", "progress": "Läxor",
              "split": "Delad skärm", "aquarium": "Akvarium"}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    _remove_old(hass, entry)
    track_new(hass, entry, lambda: [k for k, _ in control.places(hass)], lambda k: PlaceSelect(hass, k), add)


def _remove_old(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """The selects of the full-screen page's addresses (before 0.0.149) are gone: the page is a screen now."""
    reg = er.async_get(hass)
    old = [e for e in er.async_entries_for_config_entry(reg, entry.entry_id)
           if e.domain == "select" and e.unique_id.startswith((f"{DOMAIN}_place_http:", f"{DOMAIN}_place_https:"))]
    for ent in old:
        reg.async_remove(ent.entity_id)
    if old:
        HaPlatform.of(hass).notify(
            tr(hass, "Bildschema tog bort de här väljarna, eftersom helskärmssidan nu är en skärm med en egen väljare: {names}. Byt dem i automationer och instrumentpaneler.",
               names=", ".join(e.entity_id for e in old)),
            title="Bildschema", notification_id="bildschema_selects")


class PlaceSelect(BildschemaEntity, SelectEntity):
    _attr_icon = "mdi:television-guide"

    def __init__(self, hass: HomeAssistant, key: str) -> None:
        super().__init__(hass)
        self.key = key
        self._attr_unique_id = f"{DOMAIN}_place_{key}"

    async def async_added_to_hass(self) -> None:
        d = self.hass.data[DOMAIN]
        self._listen(d["boards"], d["manager"])

    @property
    def _none(self) -> str:
        return tr(self.hass, "Ingen tavla (som vanligt)")

    def _labels(self) -> list[tuple[str, str]]:
        out, seen = [], {}
        for b in self.hass.data[DOMAIN]["boards"].boards:
            label = (b.get("title") or "").strip() or tr(self.hass, TYPE_NAMES.get(b["type"], b["type"]))
            seen[label] = seen.get(label, 0) + 1
            out.append((b["id"], label if seen[label] == 1 else f"{label} ({seen[label]})"))
        return out

    @property
    def name(self) -> str:
        return tr(self.hass, "Tavla på {name}", name=dict(control.places(self.hass)).get(self.key, self.key))

    @property
    def available(self) -> bool:
        return self.key in dict(control.places(self.hass))

    @property
    def options(self) -> list[str]:
        return [self._none] + [label for _, label in self._labels()]

    @property
    def current_option(self) -> str | None:
        bid = self.hass.data[DOMAIN]["boards"].overrides.get(self.key)
        return next((label for i, label in self._labels() if i == bid), self._none)

    async def async_select_option(self, option: str) -> None:
        sid = self.key.split(":", 1)[1]
        if option == self._none:
            await control.async_stop(self.hass, "b:", [sid])
            return
        bid = next((i for i, label in self._labels() if label == option), None)
        if bid is None:
            raise HomeAssistantError(tr(self.hass, "Tavlan finns inte"))
        await control.async_show(self.hass, f"b:{bid}", [sid])
