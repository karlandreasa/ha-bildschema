# Bildschema – arbetsanteckningar för Claude

Bildschema är en Home Assistant-integration (repo `karlandreasa/ha-bildschema`, installeras via HACS) som gör
kalenderhändelser till en bildtidslinje på helskärm: **rutiner** (moment med tider), **dagordningar** (moment utan
tid som bockas av) och **tavlor** (highscore, checklista, fotovisare, webbsida). Skärmar (LG webOS, Android TV,
Samsung, Raspberry Pi) slås på/återställs automatiskt, ljud spelas i högtalare, väckningsljus styr lampor.

Ägare: Andreas Andersson / SERVAND. Skriver på svenska – svara på svenska.

## Arbetssätt (viktigt)
- **Är något oklart: kom med förslag och fråga INNAN koden ändras.** Lägg inte till egna påhitt utöver det som
  uttryckligen efterfrågats. Nämn hellre en idé som förslag.
- Inget får exponeras mot internet (inga öppna portar, ingen Funnel). Tailscale används för fjärråtkomst.
- Kreditera "SERVAND.se" – ingen supportmejl i koden/dokumentationen.
- Versionsnumret är 0.0.x och höjs vid varje release, på **tre** ställen:
  `custom_components/bildschema/const.py` (`VERSION`), `manifest.json` (`"version"`),
  `frontend/bildschema-panel.js` (`const VERSION`). Kontrollera efteråt att alla tre har ändrats (och committa dem!).
- Lagringsformatet (`.storage/bildschema*`, bilder) får inte ändras utan migrering – användarens rutiner och bilder
  ska alltid överleva en uppdatering.
- Gränssnittstexter skrivs på svenska med engelsk översättning (tabellen överst i `bildschema-panel.js`,
  `i18n.py`, `translations/*.json`, `strings.json` = engelska).

## Git
- Författare: `Andreas Andersson <andreas@servand.se>`.
- Commit-meddelanden: `0.0.NN: kort beskrivning på svenska`, avslutade med de attribution-rader sessionen anger.
- Push: `git -c push.negotiate=true fetch --depth=20 origin main`, kontrollera `git log HEAD..origin/main`
  (ska vara tomt), sedan `git push origin HEAD:main`. Taggar kan inte pushas härifrån.

## Testa
- `dev/harness/`: Playwright-testmiljö med låtsas-HA.
  - `sh dev/harness/sync.sh` kopierar in aktuell panel/visningssida/kort.
  - Panelen: `python3 -m http.server 8710` i `dev/harness`, öppna t.ex. `panel_bd.html` (objektet `p` = panelen,
    `window.calls` = websocket-anrop).
  - Visningssidan: `python3 dev/harness/mock.py <läge> <port>` (lägen: running, idle, board-hs/-cl/-ph, board-nNN,
    board-web, agenda, agenda2, agendaall). Starta servrar i samma kommando som testet (bakgrundsprocesser dör).
- `dev/stubtests/*.py`: Python-logik med HA bortstubbat (`python3 dev/stubtests/boards.py` osv.).
- `node --check` på JS och `python3 -m py_compile` på Python före commit.

## Struktur i dag
`custom_components/bildschema/`: `manager.py` (lagring, kalender, vad som visas), `boards.py`, `screens.py`
(tv-styrning), `sound.py`, `wakelight.py`, `server.py` (egen aiohttp-server för visningssidan, http 8124 / https 8125),
`tls.py` (DuckDNS-certifikat), `backup.py` (säkerhetskopia till/från zip), `websocket.py`, `control.py` + `select.py`/`switch.py`/`entity.py` (entiteter),
`frontend/` (`bildschema-panel.js` – panelen, `display.html` – visningssidan, `bildschema-agenda-card.js` – kortet).

## Beslutad plan: fristående version (pågår)
Ett repo, gemensam kärna, två tunna skal. Varje gemensam ändring görs i kärnan och ska fungera i båda.
```
core/        Python utan HA: modell, schema/vad som visas, skärmplan, webb (visningssida, panel, inloggning, API),
             kontakter (gränssnitt för kalender, lagring, skärmar, högtalare, lampor)
ha/          HA-skalet (HA:s kalendrar/tv/högtalare/lampor, entiteter, tjänster, panel, kort)
standalone/  Fristående: egen lagring, Google + CalDAV (iCloud m.fl.), tv/högtalardrivrutiner, enhetssökning,
             Tailscale m.fl., installationsskript, systemd, lokal skärm
```
- HACS kopierar bara `custom_components/bildschema` → **kärnan kopieras in i integrationen vid release** (val A),
  med en kontroll att kopian är aktuell. Ett versionsnummer för allt.
- Panelens JS är gemensam; bara transporten skiljer (HA-websocket resp. egen websocket, samma kommandonamn).

Beslut för den fristående versionen:
- Körs direkt på systemet (ingen Docker): Raspberry Pi OS Lite 64-bit (Trixie) och Debian 13. Pi 3 till gammal PC.
- Vanligast utan egen skärm – viktigast att info når andra enheter. Egen bild-/ljudutgång ska fungera (kiosk-webbläsare
  mot egna sidan, HDMI-CEC), men får vara mindre flytande.
- Kalendrar: Google (API) och CalDAV (iCloud, Nextcloud, Fastmail …). Ingen iCal-länk / Proton (bara läsning – man
  redigerar schemat i Bildschema).
- Tv-styrning och ljudstyrning med samma Python-bibliotek som HA använder; AirPlay 2 enligt Music Assistants upplägg
  (kontrollera licenser innan kod lånas). Ljusstyrning bara i HA.
- Inställningar → enhetssida: söka enheter i LAN (mDNS/SSDP) som HA, parkoppla; installera Tailscale (och ev.
  liknande) därifrån – begränsade rättigheter för just de kommandona, tjänsten körs inte som root.
- Användare skapas under Inställningar (namn + lösenord), behörigheter **Administratör** och **Användare**.
  En sida som anpassar sig efter behörighet och vad som pågår (som visningsskärmen): Användare ser bara avbockning
  (dagordningar, mer kommer), Administratör ser allt. Visningsskärmen når alla.
- I HA: panelen får vara upplåst för alla HA-användare (visar bara avbockning för icke-admin; servern nekar resten),
  plus samma sida som html-sida i Bildschemas server med Bildschema-inloggning.

Ordning (HA-versionen ska fungera efter varje steg):
1. CLAUDE.md, testmiljö i repot ✅
2. Flytta logiken till `core/` (HA använder kärnan), testa noga
3. Användare/behörigheter + den gemensamma sidan med avbockning (i HA först)
4. Fristående skal: server, lagring, inloggning, visningsskärm, installationsskript
5. Kalendrar (Google, CalDAV)
6. Enhetssökning, tv, högtalare (inkl. AirPlay 2)
7. Tailscale m.fl. från enhetssidan
8. Lokal skärm + HDMI-CEC

## Öppna frågor / väntar
- Varning när väckningsljus tänds igen senare i samma rutin – användaren vill vänta med det.
