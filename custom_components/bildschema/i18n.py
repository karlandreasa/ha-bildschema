"""Backend texts. Swedish is the source language; English is used unless HA's language is Swedish."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

EN: dict[str, str] = {
    "Bildschema": "Visual schedule",
    "Ingen kalender är vald": "No calendar is chosen",
    "Kunde inte läsa kalendern: {err}": "Could not read the calendar: {err}",
    "Rutinen finns inte": "The routine does not exist",
    "Rutinen har inga moment": "The routine has no steps",
    "Filen är för stor (max {mb} MB)": "The file is too large (max {mb} MB)",
    "Filen kunde inte läsas": "The file could not be read",
    "Ljudet finns inte": "The sound does not exist",
    "Ingen uppläsningstjänst (TTS) är vald": "No text-to-speech engine is chosen",
    "Bildschema kan inte läsa kalendern ({err}). Om det är Google Kalender: logga in igen under Inställningar → Enheter och tjänster, och kontrollera att Google-projektet är publicerat (\"In production\"), annars går inloggningen ut efter 7 dagar.": "Bildschema cannot read the calendar ({err}). If it is Google Calendar: sign in again under Settings → Devices & services, and check that the Google project is published (\"In production\"), otherwise the sign-in expires after 7 days.",
    "Filtypen stöds inte": "The file type is not supported",
    "Bilden finns inte": "The picture does not exist",
    "Webbservern kunde inte starta på port {port}: {err}": "The web server could not start on port {port}: {err}",
    "Certifikatet kunde inte läsas: {err}": "The certificate could not be read: {err}",
}


def is_swedish(hass: HomeAssistant) -> bool:
    return (hass.config.language or "en").lower().startswith("sv")


def tr(hass: HomeAssistant, sv: str, **kwargs: Any) -> str:
    text = sv if is_swedish(hass) else EN.get(sv, sv)
    return text.format(**kwargs) if kwargs else text
