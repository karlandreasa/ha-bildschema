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
    "Bilden kunde inte hämtas: {err}": "The picture could not be fetched: {err}",
    "Ljudet kunde inte konverteras: {err}": "The sound could not be converted: {err}",
    "Filtypen stöds inte utan ffmpeg (använd mp3, wav, ogg eller m4a)": "The file type is not supported without ffmpeg (use mp3, wav, ogg or m4a)",
    "Home Assistant saknar intern adress (Inställningar → System → Nätverk)": "Home Assistant has no internal address (Settings → System → Network)",
    "Välj tv:n (LG webOS) först": "Choose the TV (LG webOS) first",
    "Avstängd": "Turned off",
    "Tv:n startade inte. Slå på \"Quick Start+\" och \"Slå på via Wi-Fi\" i tv:ns inställningar, eller fyll i MAC-adressen.": "The TV did not start. Turn on \"Quick Start+\" and \"Turn on via Wi-Fi\" in the TV's settings, or fill in the MAC address.",
    "Sidan öppnad: {url}": "Page opened: {url}",
    "Tv:n öppnade inte webbläsaren: {err}": "The TV did not open the web browser: {err}",
    "Tv:n står kvar på {source}. Öppna webbläsaren på tv:n en gång för hand och försök igen.": "The TV stays on {source}. Open the web browser on the TV once by hand and try again.",
    "Fyll i adress och användarnamn": "Fill in the address and user name",
    "Ingen kontakt med {host} via SSH": "No contact with {host} over SSH",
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
