"""Backend texts. Swedish is the source language; English is used unless the language is Swedish."""

from __future__ import annotations

from typing import Any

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
    "Certifikatet finns inte ännu ({file}).": "The certificate does not exist yet ({file}).",
    "DuckDNS svarar inte ({err}). Försök igen om en stund.": "DuckDNS does not answer ({err}). Try again in a while.",
    "DuckDNS godkände inte namnet och token. Kontrollera att namnet finns under \"domains\" på duckdns.org och att token är rätt kopierad.": "DuckDNS did not accept the name and token. Check that the name is listed under \"domains\" on duckdns.org and that the token is copied correctly.",
    "Inställningen pågår redan.": "The setup is already running.",
    "Den automatiska inställningen kräver Home Assistant OS (eller Supervised), där appar finns.": "The automatic setup needs Home Assistant OS (or Supervised), where apps are available.",
    "Namnet får bara innehålla a–z, 0–9 och bindestreck.": "The name may only contain a–z, 0–9 and hyphens.",
    "Det där ser inte ut som en DuckDNS-token. Kopiera raden \"token\" överst på duckdns.org.": "That does not look like a DuckDNS token. Copy the \"token\" line at the top of duckdns.org.",
    "Hittar inte Home Assistants lokala adress (Inställningar → System → Nätverk).": "Cannot find Home Assistant's local address (Settings → System → Network).",
    "DuckDNS-appen används redan för {names}. Kryssa i \"Ersätt\" om Bildschema får ta över den.": "The DuckDNS app is already used for {names}. Tick \"Replace\" if Bildschema may take it over.",
    "DuckDNS-appen finns inte att installera på den här datorn.": "The DuckDNS app cannot be installed on this computer.",
    "Fanns redan": "Was already there",
    "Inget certifikat ännu. Titta i DuckDNS-appens logg. Bildschema fortsätter vänta och startar HTTPS så fort certifikatet finns.": "No certificate yet. Look in the DuckDNS app's log. Bildschema keeps waiting and starts HTTPS as soon as the certificate is there.",
    "Gäller till {date}": "Valid until {date}",
    "HTTPS startade inte.": "HTTPS did not start.",
    "Välj tv:n först": "Choose the TV first",
    "Lämnad på": "Left on",
    "Påslagen": "On",
    "Tv:n startade inte. Kontrollera att den går att slå på från Home Assistant, eller fyll i MAC-adressen.": "The TV did not start. Check that it can be turned on from Home Assistant, or fill in the MAC address.",
    "Återställd (tv:n var på innan)": "Put back (the TV was on before)",
    "Återställd": "Put back",
    "Välj tv:n från integrationen Android Debug Bridge eller Android TV Remote": "Choose the TV from the Android Debug Bridge or Android TV Remote integration",
    "Webbläsaren öppnad (den visar sin startsida, som ska vara {url})": "Browser opened (it shows its start page, which should be {url})",
    "Tavlan finns inte": "The board does not exist",
    "Punkten finns inte": "The item does not exist",
    "Fyll i ett användarnamn": "Fill in a user name",
    "Användarnamnet {name} är upptaget": "The user name {name} is taken",
    "Lösenordet måste ha minst 4 tecken": "The password must have at least 4 characters",
    "För många försök. Vänta {s} sekunder.": "Too many tries. Wait {s} seconds.",
    "Fel användarnamn eller lösenord": "Wrong user name or password",
    "Filen är ingen säkerhetskopia från Bildschema ({err}).": "The file is not a Bildschema backup ({err}).",
    "Det finns ingen återställning att ångra.": "There is no restore to undo.",
    "Filen är för stor.": "The file is too large.",
    "Platsen finns inte: {name}": "The place does not exist: {name}",
    "Skärmen finns inte: {name}": "The screen does not exist: {name}",
    "Ingen tavla (som vanligt)": "No board (as usual)",
    "Tavla på {name}": "Board on {name}",
    "Helskärmssidan": "Full-screen page",
    "Hela sidan": "Whole page",
    "Bara tidslinjen": "Timeline only",
    "Bara aktuellt moment": "Current step only",
    "Highscore": "High score",
    "Checklista": "Checklist",
    "Fotoram": "Photo frame",
    "Webbsida": "Web page",
}


def is_swedish(language: str | None) -> bool:
    return (language or "en").lower().startswith("sv")


def tr(language: str | None, sv: str, **kwargs: Any) -> str:
    """The text in the given language (Swedish is the source; English otherwise)."""
    text = sv if is_swedish(language) else EN.get(sv, sv)
    return text.format(**kwargs) if kwargs else text
