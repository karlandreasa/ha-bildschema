"""Backend texts. Swedish is the source language; English is used unless HA's language is Swedish."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

EN: dict[str, str] = {
    "Bildschema": "Visual schedule",
    "Ingen kalender är vald": "No calendar is chosen",
    "Kunde inte läsa kalendern: {err}": "Could not read the calendar: {err}",
    "Kunde inte lägga in händelsen: {err}": "Could not add the event: {err}",
    "Rutinen finns inte": "The routine does not exist",
    "Rutinen har inga moment": "The routine has no steps",
    "Bilden är för stor (max {mb} MB)": "The picture is too large (max {mb} MB)",
    "Filtypen stöds inte": "The file type is not supported",
    "Bilden kunde inte läsas": "The picture could not be read",
    "Bilden finns inte": "The picture does not exist",
    "Ogiltig tid": "Invalid time",
    "Webbservern kunde inte starta på port {port}: {err}": "The web server could not start on port {port}: {err}",
    "Certifikatet kunde inte läsas: {err}": "The certificate could not be read: {err}",
}


def is_swedish(hass: HomeAssistant) -> bool:
    return (hass.config.language or "en").lower().startswith("sv")


def tr(hass: HomeAssistant, sv: str, **kwargs: Any) -> str:
    text = sv if is_swedish(hass) else EN.get(sv, sv)
    return text.format(**kwargs) if kwargs else text
