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
  `core/bildschema_core/const.py` (`VERSION`), `custom_components/bildschema/manifest.json` (`"version"`),
  `core/bildschema_core/web/bildschema-panel.js` (`const VERSION`). Kontrollera efteråt att alla tre har ändrats
  (och committa dem!).
- **Kärnan:** källan är `core/bildschema_core/`. Ändra aldrig kopian i `custom_components/bildschema/core/` –
  kör `sh dev/sync_core.sh` efter varje ändring i kärnan och `sh dev/check_core.sh` före commit.
  Kärnan får inte importera `homeassistant`, och använder bara relativa importer.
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
  - Fjärrkontrollens webbsida: `python3 dev/harness/remote_mock.py <port>` (elsa/hemlig, admin/admin1).
  - Fristående: `python3 dev/harness/standalone_server.py <port>` (admin/admin1, elsa/hemlig), UI-test
    `dev/harness/standalone_ui.py`; `dev/stubtests/standalone.py` kör servern på riktigt. aiohttp finns inte här:
    ersättaren `dev/stubtests/_aiohttp` används då (bara för test). install.sh har provats med låtsas-apt/systemctl.
  - Visningssidan: `python3 dev/harness/mock.py <läge> <port>` (lägen: running, idle, board-hs/-cl/-ph, board-nNN,
    board-web, agenda, agenda2, agendaall). Starta servrar i samma kommando som testet (bakgrundsprocesser dör).
- Nytt kommando i panelen = ny `@command` i `core/bildschema_core/api.py` (registreras automatiskt i HA).
- `dev/stubtests/*.py`: Python-tester. Kärnan testas med `fakeplatform.py` (ingen HA alls); `import_all.py`
  importerar hela integrationen med HA utbytt och skapar manager/boards/server – kör den efter flyttar.
- **`sh dev/run_tests.sh` före varje commit** (kopian av kärnan, importer, syntax, alla Python-tester).

## Struktur i dag
`core/bildschema_core/` (kärnan, utan HA): `platform.py` (gränssnittet kärnan använder: lagring, klocka/timers,
sökvägar, språk, notiser, kalender, media, ffmpeg, omstart), `clock.py` (`dt_util` – plattformen installerar
sin tidsmodul; `callback`), `errors.py` (`raise error(text)` – i HA blir det HomeAssistantError),
`manager.py`, `boards.py`, `showing.py` (**motorn: vad en skärm visar** – sidan, förhandsvisningen, fjärrkontrollen,
skärmstyrningen och HA:s entiteter frågar den), `migrate.py` (data från 0.0.148 → 0.0.149, en gång), `files.py` (bilder/
stillbilder/foton/ljud som HTTP-svar + uppladdning – alla skal använder den), `server.py` (visningsserver), `backup.py`, `screens.py`/`sound.py`/`wakelight.py`
(planeringen – när; `screens.py` har även tv-stegen och Pi/SSH – samma i båda – och når tv:n via `TvLink` från
`_tv_link`; ljud/ljus är abstrakta metoder: `_deliver`, `_light*`),
`control.py` (visa/sluta visa tavla, skärm på/av), `users.py` (fjärrkontrollens konton: hashade lösenord, sessioner 90 dagar, spärr vid felförsök), `api.py` (**panelens alla kommandon**: `@command(namn, schema,
admin=…)`, `run(p, caller, msg)`, `payload`, scheman; `Caller` = admin?, token, `sign(sökväg, tid)`), `const.py`, `i18n.py` (`tr(språk, …)`), `sound_cues.py`,
`web/` (`bildschema-panel.js` – panelen, `display.html` – visningssidan, `bildschema-agenda-card.js` – kortet, `bildschema-remote.js` + `remote.html` – fjärrkontrollen (fliken i panelen resp. webbsidan `/fjarrkontroll`), ikoner),
`sounds/` (inbyggda ljud). I integrationen: `platform_ha.py` (`HaPlatform.of(hass)`), och `manager.py`/`boards.py`/
`server.py`/`screens.py`/`sound.py`/`wakelight.py` är underklasser som ger kärnans klasser HA som plattform
(och behåller `.hass`); `screens.py` (`HaTv` = tv:n via HA-tjänster; asyncssh installeras av HA), `sound.py` (`_deliver` via media_player/TTS +
HTTP-vyer för ljud/uppladdning) och `wakelight.py` (`_light*` via lampor/scener) innehåller drivrutinerna; `backup.py` = bara HTTP-vyerna; `const.py` genväg, `i18n.py` omslag (`tr(hass, …)`).

`standalone/` (fristående skalet): `bildschema_standalone/` – `app.py` (alla delar + servern: panel/inloggning på
`/`, visningssidan på `/?k=`, panelens kommandon via `POST /api/bildschema/ws`, bilder/ljud/uppladdning/säkerhetskopia;
`Screens`/`Sounds` utan drivrutiner ännu), `platform.py`, `dt.py` (som HA:s dt_util), `store.py` (JSON i
`.storage/` med HA:s format), `system.py` (språk, tidszon, tangentbord + kommandona `system`/`system_set`),
`__main__.py` (`serve|setup|adduser|users --data`), `calendars.py`/`ical.py` (kalendrar), `devices/` + `control.py` (tv/högtalare), `web/index.html` (inloggning + ersättare för `hass`);
`install.sh`, `bildschema` (`update`), `bildschema-system` (enda root-hjälpen, via sudoers), `bildschema.service`.
Kärnans server har kroken `_add_routes(app)`.

`custom_components/bildschema/` (HA-skalet): `websocket.py` (registrerar kärnans kommandon i HA:s websocket +
HTTP-vyer för bilder), `control.py` (omslag med `hass`), `tls.py` (DuckDNS – bara HA), `select.py`/`switch.py`/
`entity.py` (entiteter), `__init__.py` (start, tjänster, panel),
`core/` (kopia av kärnan).

## Beslutad plan: fristående version (pågår)
Ett repo, gemensam kärna, två tunna skal. Varje gemensam ändring görs i kärnan och ska fungera i båda.
```
core/        Python utan HA: modell, schema/vad som visas, skärmplan, webb (visningssida, panel, inloggning, API),
             kontakter (gränssnitt för kalender, lagring, skärmar, högtalare, lampor)
custom_components/bildschema/   HA-skalet (HACS kräver den platsen): HA:s kalendrar/tv/högtalare/lampor,
             entiteter, tjänster, panel, kort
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
  Bildschemas egna konton är i HA alltid Användare (rollvalet visas bara fristående; `_webAdmins` i panelen,
  `admin_url()` = None i HA).

Ordning (HA-versionen ska fungera efter varje steg):
1. CLAUDE.md, testmiljö i repot ✅
2. Flytta logiken till `core/` (HA använder kärnan), testa noga – i fyra releaser, användaren provar mellan varje:
   - 2a ✅ kärnans mappar, kopieringsskript, const/i18n/sound_cues och webbfilerna
   - 2b ✅ plattformsgränssnitt (lagring med SAMMA nycklar/format, klocka/timers, sökvägar, språk, notiser);
        flytta rutiner/dagordningar/tavlor/visningsserver/säkerhetskopia
   - 2c ✅ skärmar, ljud, väckningsljus: planering i kärnan, drivrutiner i HA (känsligast – styr tv:n)
   - 2d ✅ panelens kommandon till kärnan, HA-websocket som tunna omslag
3. Användare/behörigheter + den gemensamma sidan med avbockning (i HA först) ✅ (0.0.69: fliken/sidan heter Fjärrkontroll)
4. Fristående skal: server, lagring, inloggning, visningsskärm, installationsskript
   - 4a ✅ (0.0.72) panelen klarar en ersättare för `hass` med `standalone: true` (+ `logout()`): döljer
        väckningsljus, DuckDNS, TTS, HA-sidomenyn; rollval för konton. HA oförändrat.
   - 4b ✅ (0.0.73) fristående skal på port 8124 (panel på `/`, visningssida, fjärrkontroll), lagring i `/var/lib/bildschema`
        i samma format som HA (säkerhetskopior går att flytta), systemd som användaren `bildschema`, program i
        `/opt/bildschema`, installation `curl … | sudo bash` (ingen .deb), `sudo bildschema update`.
        Installationsskriptet frågar efter första administratören och visar sedan en QR-kod till panelen i
        terminalen (inget skrivs efter den). Språk, tidszon och tangentbordslayout ändras under Inställningar.
        Första installationen (0.0.74): frågar admin först, väntar på klocka/apt-lås, `full-upgrade`, tidszon via
        ipapi.co om den är UTC/Europe/London, omstart efter 60 s vid behov (QR sist). Paketkällor rörs inte
        (deb.debian.org/archive.raspberrypi.com väljer närmaste själva). `update` = bara Bildschema. ffmpeg behålls.
        0.0.75: apt visar en rad med procent + paket (APT::Status-Fd), och säger till om annan installation pågår.
5. Kalendrar (Google, CalDAV) ✅ (0.0.76) – `standalone/bildschema_standalone/calendars.py` + `ical.py`: Google via
   enhetsinloggning (eget Google-projekt, typen "TVs and Limited Input devices"), REST med aiohttp; CalDAV utan
   bibliotek (PROPFIND/REPORT/PUT/DELETE, upprepningar expanderas själv med dateutil, ändringar = EXDATE/UNTIL).
   Kalendrarna ser ut som HA:s `calendar.*` för panelen (ersättaren för `hass`: states, callApi calendars/…,
   calendar/event/create|delete → `bildschema/cal_*`). Inloggningar i `.storage/bildschema.calendars`.
   Säkerhetskopia (kärnan, även HA): valfritt lösenord → krypterad fil (`crypt.py`, AES-GCM + scrypt); kalender-
   inloggningar bara med lösenord (och i ångra-kopiorna, 0600). Tester: `dev/stubtests/calendars.py`,
   `backup_password.py`, låtsasservrar i `fake_calendars.py`; UI `dev/harness/standalone_calendar_ui.py` (FAKE_CAL=1).
6. Enhetssökning, tv, högtalare (inkl. AirPlay 2) ✅ (0.0.78) – `standalone/bildschema_standalone/devices/`:
   `discovery.py` (zeroconf + SSDP), `drivers.py` (aiowebostv, samsungtvws, androidtvremote2, pychromecast, soco,
   cliairplay för AirPlay 1+2: PCM via ffmpeg på stdin, `--cmdpipe` START/STOP, PIN-parkoppling via stdin),
   `__init__.py` (Devices: lagring `.storage/bildschema.devices`, parkopplingsflöden, kommandon `dev_*`). Enheterna
   syns för panelen som HA:s `media_player.*` + `hass.entities` (plattformsnamn som HA:s integrationer).
   `control.py`: Screens/Sounds fristående (tv-stegen ligger sedan 0.0.96 i kärnan, se nedan);
   Pi-kommandona ligger nu i kärnan `remote_cmds.py` (HA importerar dem). Bibliotek i venv `/opt/bildschema/venv`
   (`standalone/requirements.txt`, pip); cliairplay v0.5.9 från music-assistant/airplay-cli (sha256 i install.sh,
   setcap för PTP-portar). Säkerhetskopia: enheternas nycklar bara med lösenord (`SECRET_PARTS`).
   Tester med låtsasdrivrutiner: `dev/stubtests/devices.py`, UI `dev/harness/standalone_devices_ui.py` (FAKE_DEV=1).
   OBS: drivrutinerna är skrivna mot bibliotekens källkod men inte provade mot riktiga enheter här.
7. Tailscale från enhetssidan ✅ (0.0.79) – bara Tailscale. `remote_access.py` (kommandon `ts_status|ts_install|ts_up|
   ts_down`), root-hjälpen `tailscale-install` (Tailscales officiella skript + `tailscale set --operator=bildschema`,
   så tjänsten ansluter/kopplar från utan root). Kortet *Fjärråtkomst (Tailscale)* under Inställningar visar
   inloggningslänk + QR (`/api/bildschema/qr.svg?d=` via qrencode). Ingen Funnel/Serve. Test `dev/stubtests/tailscale.py`.
8. Lokal skärm + HDMI-CEC ✅ (0.0.81) – `bildschema-kiosk.service` (användaren `bildschema-kiosk`, tty1, PAM
   `/etc/pam.d/bildschema-kiosk`) kör `bildschema-kiosk`: cage + cog mot `http://127.0.0.1:<port>/kiosk` (porten i
   `/run/bildschema/port`). `/kiosk` skickar vidare till visningssidan med `screen=`, `kiosk=1`, `qr=<till, ms>`
   (QR-kod till inloggningen i hörnet i 2 min, adressen från `/api/bildschema/login_url`). Skärmtypen `local`
   (`standalone/…/kiosk.py` + `control.py`): på = HDMI-CEC på + utgångarna på, av = utgångarna av (wlr-randr via
   cage-socketen i `/run/bildschema-kiosk`, gruppen bildschema-kiosk – cage saknar output-power-management, så
   avstängd utgång = ingen signal) + CEC standby. Efter QR-tiden stängs den av om inget ska visas. Paketen installeras
   alltid; kiosken slås på första gången (om /dev/dri finns och ingen display-manager), skärmen läggs till en gång
   (`.storage/bildschema.kiosk`). Av/på under Inställningar → Datorn (root-hjälpen `kiosk on|off`).
   Fristående visningsadresser har alltid `k=` (panelen ligger också på `/`). Test `dev/stubtests/kiosk.py`.
   0.0.85: cog `--webprocess-failure=restart` (laddar om sidan om den kraschar). Inget ljud i kiosken (`kiosk=1`):
   cues som sidan skulle spela (browser) spelas av Bildschema själv via ffmpeg till ALSA – HDMI (`hdmi:CARD=vc4hdmi…`)
   eller 3,5 mm (`plughw:CARD=Headphones`), val under Inställningar → Datorn (`audio_output` i `bildschema.system`),
   bara medan den lokala skärmen är på. Kärnan: `SoundScheduler._extra_players(item)` (tom i HA).
   Uppdatera Bildschema från panelen (Inställningar → Datorn): `update_check` (VERSION på main), `update_run` →
   root-hjälpen `update` (systemd-run `bildschema update`), panelen väntar på ny version och laddar om.
   OBS: inte provat på riktig Pi/skärm (Pi 3-prestanda, CEC). Pi 3: cog kraschade med bilder (inte med en
   dagordning utan bilder, inte ljudet) – misstänkt "glas"-oskärpan (canvas) eller minnet; väntar på test.
   0.0.86: "glaset" (den suddiga bakgrunden runt bilderna) görs av servern: `/glass/<bild>?f&w&ar&ex&ey&ew&eh&x&y&z&b`
   (`manager._make_glass` med Pillow – samma geometri som den gamla canvasen, PNG ~1/10 av rutan, minnescache 300),
   visningssidan visar bara en bild (ingen canvas/blur-filter) – gäller alla skärmar, även i HA. Test `dev/stubtests/glass.py`; mock.py gör riktiga glas för "eat"/"dress".
   0.0.87: ingen muspekare på den lokala skärmen – install.sh gör ett osynligt pekartema
   (`/usr/local/share/bildschema/cursors/bildschema-blank`, + `default` eftersom cog läser temat "default"),
   kiosken sätter XCURSOR_PATH/XCURSOR_THEME (cage läser XCURSOR_THEME). Krav framåt: pekaren ska vara dold även med
   pekskärm (cage döljer den när bara touch finns; pekskärmar som syns som mus får det osynliga temat).
   0.0.88: bilduppladdning från mobilen gav "Content Too Large" i den fristående versionen – panelens kommandon går
   som POST-text och aiohttp tar bara 1 MB. `DisplayServer.CLIENT_MAX_SIZE` (1 MB, HA:s visningsserver), fristående
   16 MB (`upload_size.py`; stubben `_aiohttp` nekar nu också för stora kroppar). 0.0.89: bilder upp till 12 MB
   (`MAX_IMAGE_BYTES`), fristående 24 MB per anrop. Safari kan inte göra WebP:
   `shrink()` i panelen gör då JPEG om bilden saknar genomskinliga delar (annars PNG som förut).
   0.0.90: python3-pil (Pillow) saknades i den fristående installationen – glaset (500), förminskning av foton och
   GIF-stillbilder fungerade inte där. Nu med i install.sh (apt).
   0.0.91: root-hjälpen `update` startar inte en ny om `bildschema-update.service` redan kör (felet "already loaded"),
   `system` → `updating` (panelen visar "Uppdaterar …"). Knapparna Starta om/Stäng av datorn under Inställningar →
   Datorn: kommandot `power` → root-hjälpen `power reboot|poweroff` (systemd-run 3 s senare); efter omstart väntar
   panelen tills /ping slutat svara och svarar igen, och laddar om.
   0.0.92: den lokala skärmen heter "HDMI ut" (gamla automatiska namnet byts) och läggs till bland förvalda skärmar
   (`default_screens`, om det är en lista). Panelen: kalendern bredvid rutinen bara om rutinens kolumn rymmer sitt
   innehåll (`_mergedFits` mäter efter ritning, annars tillbaka till egen flik tills fönstret blir bredare).
   0.0.93: glaset – de utdragna kantraderna blandas mer ju längre från bilden: en mycket suddigare kopia (12 % av
   bredden) blandas in med en mask från 0 vid bildkanten till fullt en fjärdedels ruta bort (inga ränder vid smala bilder).
   0.0.94: panelens förhandsvisningar använder samma glas (kommandot `glass` → data-URL, cache i panelen per ruta);
   canvasen och `drawGlass` är borta.
   0.0.95: HA:s websocket tar högst 4 MB per meddelande – panelen skickar en förminskad bild över 3 MB som
   filuppladdning (`/api/bildschema/upload_image`) i stället, i båda versionerna.
   0.0.96: tv-stegen (väcka, notera, volym, öppna, OK, återställa, stänga av) och Pi/SSH ligger i kärnan
   (`core/screens.py`), med `TvLink` per plattform: HA `HaTv` (tjänster), fristående `DeviceTv` (drivrutinerna).
   HA:s steg oförändrade – `dev/stubtests/ha_screens.py` jämför med `ha_screens.golden` (`--print`, `--save`).
   Fristående följer nu HA:s steg exakt (webOS 4 försök, OK med kontroll att sidan fått tangenten).
   0.0.97: "Saknas här" – kalendrar/tv/högtalare (+ lampor/TTS i HA) som rutiner eller inställningar använder men som
   inte finns (t.ex. säkerhetskopia från HA till fristående): rad överst i panelen + kort först i Inställningar, välj
   ersättare eller Ta bort → kommandot `replace_entities` (byter strängen överallt i inställningar och rutiner).
   Fristående: bara när `hass.statesLoaded`.
   0.0.98: helskärmssidan låste upp ljuden vid första tangent/tryck genom att spela alla med volym 0 – tv:ns OK-tryck
   (ca 1 min före start när skärmen väcks i förväg) hördes som pling/dubbelpling (tv:ns webbläsare struntar i volym).
   Nu `muted` + paus direkt. "Stoppa den här gången" för en rutin som går enligt kalendern (rutinens knappar + Just nu):
   `stop_now {routine_id}` → `manager.skipped` ("rutin-id|start", sparas, rensas efter 2 dygn; dagordningar stängs),
   `export()["runs"]` = körningar nu/i dag. Test `dev/stubtests/stop_scheduled.py`.
   0.0.99: "Visa rutinen innan start" per rutin och skärm (rutinens Skärmar, förval av): `routine["show_before"]` =
   {skärm-id: minuter}; visningssidan med `screen=` visar en kommande rutin bara så länge före, annars som utan rutin;
   skärmen väcks senast då (`screens.show_before`). Den gemensamma `lead_minutes` är borttagen (ignoreras, schemat tar
   emot den från äldre paneler); sidor utan skärm visar aldrig i förväg. Test `dev/stubtests/show_before.py`.
   0.0.100: Ljus per rutin (bara HA): avdelningen "Ljus" under Ljud/Skärmar (hopfälld) ersätter väckningsljuset per
   moment och "Behåll morgonljuset tänt". `routine["light"]` = väckningsljus (fullt ljus `offset` min före rutinens
   start, minus = efter; soluppgången `duration` min) + `off` (släck när rutinen slutar/stoppas under `fade` min,
   av som förval = lyser kvar) + `dim` {on, lights, step (moment-id), bri %, minutes}: tända lampor dimmas när
   momentet börjar (0 % = släck). Gamla inställningar per moment tas bort vid start (användaren valde att börja om).
   Momentets ljudknapp = högtalare med ljudvågor (SVG), "Ladda upp" som text. Test `wakelight_restart.py`.
   0.0.101: tv:n hoppade ur helskärm vid byte rutin/tavla – nu skickas inget till tv:n om sidan redan är öppen där och
   rapporterat senaste minuten (`screens.page_alive`, "Visar redan sidan"), och på tv/Bildschemas skärmar lämnar ett
   klick aldrig helskärm (tv-webbläsare kan göra OK till klick). Textstorlek 1–4 (100/115/130/150 %, bara text, inte
   bilder; tavlor oförändrade – de fyller redan skärmen): `text_size` (skärmar) och `text_size_embedded` (inbäddade,
   t.ex. DAKboard), CSS-variabeln `--ts` i visningssidan. Kalender: "Ändra tid" (datum + starttid; återkommande:
   denna / denna och kommande, inte för COUNT-serier) = skapa ny + ta bort gammal (HA:s Google kan inte uppdatera).
   Fristående Google skapar utan påminnelser (`reminders.useDefault=false`); i HA en text om Googles
   standardaviseringar i "Lägg in i kalendern" (HA kan inte välja bort dem).
   0.0.102: 0.0.98:s knep (muted + paus) räckte inte – LG-tv:n spelade hela ljudet vid OK-trycket. Nu ett enda
   ljudelement på visningssidan som låses upp med ett tyst klipp (0,1 s WAV som data-URL) och byter fil vid varje cue;
   de riktiga ljuden hämtas bara i förväg (XHR), spelas aldrig vid upplåsningen. Två cues samtidigt: den senare avbryter.
   Även: kalendercachen (`manager._events_at`) startar på -inf i stället för 0 – precis efter en omstart av datorn är
   `time.monotonic()` under en minut, och då hämtades inga händelser den första minuten (gav ett flaxande test).
   0.0.103: teman för visningssidan: "rand" (80-tal: regnbågsrand – brunt, varma ränder, kursiv fet) och "texttv"
   (80-tal: text-tv – svart, starka färger, Courier, versaler, blå titelrad), body-klasserna `t-rand`/`t-ttx`
   (`applyTheme`). Tema per skärm: `screen["theme"]` (None = som under Utseende), `THEMES` i api.py/panelen.
   0.0.104: fyra 90-talsteman: "win95"/"win98" (grått fönster med upphöjda/nedsänkta kanter, blå titelrad = rubriken;
   CSS-variabler --wf/--wt1/--wt2/--wcur/--wdesk) och "pastel"/"pasteldark" (pastellklotter: rundade hörn åt två håll,
   skugga på aktuellt moment, zick-zack/~~~ som ::before/::after; variabler --p*). "Utan bakgrund" (bg=transparent,
   DAKboard) gäller alla teman: `body.clear` gör sidan och #app genomskinliga och tar bort dekorationerna.
   Obs: `.col.done .bar i` (0,3,1) slår temaregler som `body.t-x .bar i` – sätt den egna regeln för done också.
   0.0.105: dagordningar "bara listan" (utan stora rutan): förval `agenda_list_only` under Utseende, per dagordning
   `routine["list_only"]` (None = förvalet) i avdelningen "Visning"; visningssidan `body.listonly` (rutorna 4:5,
   centrerade). Panelen: rubrikfältet vid momenten är bara så brett som den längsta rubriken (`titleWidth`, CSS `--tw`),
   kolumnerna efter krymper (dagordningar utan minutkolumn).
   0.0.106: helskärmsvakt – sidan rapporterar `fullscreen` var ~20 s; har Bildschema öppnat sidan på en tv (snap finns)
   och den inte är i helskärm (t.ex. sidan laddat om sig själv efter fel/ny version/6 h utan rutin) trycks OK
   (`screens.page_report` → `_fs_press`; högst 1/min, 3 gånger per halvtimme, bara när tv:n visar webbläsaren).
   Momentnamnen: luft överst så prickarna/ringen på Å Ä Ö inte klipps (text-tv: radhöjd 1,25).

   0.0.107: tavlan "Läxor" (typ `progress`): rader {id, name, parts 1–50, filled, reset_day (None|0–6, mån=0),
   reset_time "03:00", last_reset, trophies}; filled/trophies/last_reset är serverns (behålls vid `save_boards`, ny
   veckodag/tid = börjar om utan att nollställa). `_tick`: på veckodagen+tiden töms raden, full rad → pokal (🏆, x2 …).
   +/− bara i Fjärrkontrollen (`remote_progress`, admin=False, `remote_data()["progress"]`); panelen: `board_progress`
   reset (ingen pokal) / trophy_add / trophy_remove. Visningssidan `.bd.pg` (namn vänster, pokal höger, stapel med
   delar under). Test `dev/stubtests/progress_board.py`. Dagordning "bara listan" = exakt som adressen med
   `view=timeline` (sidan byter `view` och body-klassen `v-timeline` när `list_only` är satt; egna listonly-regler borta).
   0.0.108: Läxor "Full pott!" (👑, `board["pot"]`, `pot_ready`): direkt när alla rader (även utan veckodag) är fulla
   samtidigt, nästa först efter att en rad tömts (veckovis/för hand); `board_progress` pot_add/pot_remove.
   Pekskärm: checklista `touch` (förval på), dagordning `routine["touch"]` (förval av) → `POST /agenda_check`
   (`key`, `step`); aldrig på tv (sidans TV-test + state `tv` = skärmtyp i TV_TYPES, servern nekar med `screen=`).
   Fjärrkontrollen per konto: `remote_users` på dagordningar/checklistor/läxor (None = alla, som före 0.0.108; nya =
   [] = ingen), `api.remote_ok`, `Caller.user` (Bildschema-kontots id eller "ha:<id>"), `remote_accounts`
   (Bildschemas konton utan admin + HA:s icke-admin via `HaPlatform.async_other_users`). Administratörer alltid.
   Ljus: dimning i steg (≤10 s) i stället för en lång övergång i lampan, och när rutinen stoppas (tasken avbryts)
   stannar dimning/soluppgång där de är (ett anrop med nuvarande nivå, 0,5 s). Test `remote_users.py`, `wakelight_restart.py`.
   0.0.109: Delad skärm. Automatiskt när två saker visas samtidigt (högst en rutin – den visningen väljer – plus
   pågående bildordningar, plus tavlor på schema/kalender för platsen, inte "när ingen rutin pågår"); den som började
   först till vänster, 50/50; av per skärm (`screen["split"] = False`). `boards.async_auto_split` → state["split"]
   {parts, ratio}. Halvorna är visningssidan igen i iframes med `part=` ("r:<id>" → `async_display_state(routine_only=)`,
   "b:<id>", "boards" = platsens tavlor); halvorna rapporterar inte (`diag`), klick skickas till förälderns `bsTap`.
   Stående skärm (`.split.tall`): ovanpå varandra. Tavlan "Delad skärm" (typ `split`: left/right "r:"/"b:", ratio 30–70).
   Test `dev/stubtests/split.py`, mock-läget `split`. Bildordningar: "Dagordning" heter "Bildordning" i svenska
   texter (koden säger fortfarande agenda). Flimmer: signerade bildlänkar återanvänds en timme (`api._signed`), och
   Fjärrkontrollen/kortet ritas bara om när något ändrats.
   0.0.110: Dimning "När momentet [börjar/slutar]" (`dim["when"]` = "start"|"end", saknas = start). Väckningsljus:
   "Fullt ljus [N] minuter [före/efter] rutinens start" – lagringen oförändrad (`offset` > 0 = före, < 0 = efter).
   0.0.111: Storlek per tavla (ersatt i 0.0.112), inte på skärmar under 500 px. I delad skärm visar bara hela sidan
   klockan (halvorna `body.part` döljer sin).
   0.0.112: Storleken är bredd och höjd i % (30–100) i stället för tre steg: `scale`/`scale_split` = {w, h} (None = hela)
   på rutiner, bildordningar och tavlor; delad skärm-tavlan `left_scale`/`right_scale` (None = det visades egen), till
   halvan som `sw=`/`sh=`. 0.0.111:s `size` (2 = 80 %, 3 = 60 %) läses fortfarande (`_old_size`/`oldSize`).
   Visningssidan `curScale()`/`layout()`: rutin/bildordning = hela sidan (#app) mindre; tavla = bara #board (klockan kvar).
   0.0.113: Textstorlek per sort under Utseende (tabell): rutiner = de gamla `text_size`/`text_size_embedded`,
   övriga i `settings["text_sizes"]` = {agenda|highscore|checklist|progress: [skärmar, inbäddade]} (saknas: bildordningar
   som rutiner, tavlor 1). Visningssidan `setTextSize(s, kind)`; tavlor: storleken som får plats × steget, rullar om det
   inte får plats. Fotovisare/webbsida har egna inställningar.
   0.0.114: Fjärrkontrollen: checklistor/läxor bara om de visas nu (`boards.shown_ids()`: "visa nu", platsernas schema,
   delade skärmars b:-delar) eller är fästa (`settings["remote_pinned"]` = ["b:<id>"], Inställningar → "Fjärrkontroll –
   vad som visas"). Administratörer: meny från höger (HA:s egen meny är till vänster) med rutiner, bildordningar,
   tavlor, delade skärmar + "Stäng allt": `remote_data()["menu"]` (+ `on`), `remote_show {ref}` (r: = starta nu,
   b: = visa nu på `settings["remote_screens"]`, None = alla) och `remote_close_all` (stop_now + alla "visa nu").
   Fjärrkontrollens webbsida: konton med rollen admin (fristående) får `REMOTE_ADMIN`-kommandona. Test `remote_admin.py`.
   0.0.115: "Stäng allt" längst ner i menyn och bara när något visas på en skärm (`menu["busy"]`: startad för hand,
   pågående rutin/bildordning eller en tavla som visas).
   0.0.116: Storleken i en egen hopfälld avdelning "Storlek" (rutiner, bildordningar, tavlor; `_sizeOpen`), fyra
   skjutreglage med tre lägen (50/75/100 %; äldre värden avrundas till närmaste i panelen, `snapScale`).
   0.0.117: Fjärrkontrollens meny: på stora liggande skärmar (≥ 700 px) en ruta under Visa-knappen (max 70 % av
   höjden, rullar), på mobil/stående menyn från höger som förut; knappen längst till höger.
   0.0.118: Panelens kalender känner igen bildordningar (`_match` tar `_calOk`: rutiner med tid + bildordningar med
   moment); en bildordning varar som händelsen, inte momentens längd.
   0.0.119: "Bildordning" heter nu "Rutin utan tid" (pl. "Rutiner utan tid") i svenska texter – kalenderns "startar en
   rutin" gäller då båda. Engelska (0.0.120): "untimed routine". Koden säger fortfarande agenda.
   0.0.121: Fjärrkontrollen (admin): knappen "🔊 Ljud" bredvid Visa – egen ruta med ljudeffekt (inbyggda + uppladdade)
   och mottagare (påslagna tv/högtalare, `menu["sounds"]`/`menu["speakers"]` via plattformens `speakers()`: HA =
   media_player.* som inte är off/unavailable/standby; fristående = parkopplade enheter, okänt läge räknas som på).
   `remote_sound {sound, players}` → `sounds.async_test`. Mottagarna kommer ihåg per enhet (localStorage).
   0.0.122: Ljud för händelser – avdelningen "Ljud" (som rutinernas: ljud/uppläsning, högtalare och/eller
   helskärmssidan, volym) även för rutiner utan tid (`routine["sound"]`, cues start/done) och tavlor (`board["sound"]`,
   `BOARD_SOUND`: start = börjar visas någonstans (`boards._check_shown`, en gång oavsett antal skärmar, inte vid
   uppstart), done = checklistan helt avbockad / Läxor Full pott!, row = ett ämne blir fullt). `sounds.fire_event(owner,
   kind, ref, values)` spelar på högtalarna och lägger en "live cue" (20 s) som visningssidor som visar `ref` spelar
   en gång (`state["live_cues"]`, sidan `liveSounds`; tv som är högtalare och visar sidan spelar själv). Rutin utan tid:
   start planeras i `SoundScheduler._plan`, done i `manager.async_agenda_check`. Panelen: scope "e" (`_evSound`,
   `_eventSoundHtml`, `evKinds`). Test `dev/stubtests/event_sounds.py`.
   0.0.123: Buggar: helskärm räknas också som "sidan fyller hela skärmen" (`isFull()` – tv-webbläsares egen helskärm
   syns inte i API:t; helskärmsvakten tryckte annars OK i onödan), och på tv/skärm görs inget vid klick om sidan redan
   fyller skärmen. Halvorna i delad skärm visar inga tips. Förhandsvisningen visar delad skärm på riktigt (`halves` i
   preview_state/preview_board, halvorna = `#preview&half=N`, `sendHalves`) och väljer första skärmen som förval.
   Webbsida-tavla: adress utan https:// får det (`_web_url`/`webUrl`). Fjärrkontrollens ljud: aldrig tv-apparater
   (`const.is_speaker` + skärmarnas mediaspelare), "Skärmarna (helskärmssidan)" = live cue med ref "*" (hela sidan,
   inte halvorna). Mobilmenyn: höjd 100dvh och "Stäng allt" fast längst ner (sticky).
   0.0.124: Tavlor sparas med knappen Spara (och Ångra ändringar) som rutiner (`_bdUnsaved`; se 0.0.151). "Så visas tavlan" kan döljas för
   gott ("OK, dölj förklaringen", localStorage `bildschema.boardhelp`) – sedan en rad med var den visas.
   0.0.125: kalendern bredvid rutinredigeraren redan från 1140 px panelbredd (`WIDE_PX`, var 1760): kolumnerna
   minmax(490px) + minmax(600px), listan över rutiner/tavlor ligger då ovanför redigeraren som rader av knappar,
   kalenderns veckorutnät får krympa (ingen min-width). Förhandsvisningen kräver ingen bredd (container-enheter).
   0.0.126: Fjärrkontrollen (admin): spela in i ljudrutan – mikrofonen i sidan (MediaRecorder, kräver https/localhost),
   annars telefonens egen inspelare via filväljaren (`capture`). Spela nu / Spara / Spara och spela / Kasta; namn eller
   "Inspelning N" (`manager.recording_name`). `remote_record {data base64 ≤ 2,5 MB, ext, name, save, players}` (i
   REMOTE_ADMIN); bara spelad = tillfälligt ljud `rec-<id>` (`manager._temp_sounds`, inte listat/säkerhetskopierat,
   tas bort efter en timme och vid start). Sparade ljud tas bort under Inställningar → Ljud som förut. Test `remote_record.py`.
   0.0.127: filväljaren för inspelning utan https har inte `capture` längre (öppnade kameran på Android) – telefonen
   erbjuder då inspelningsappar eller ljudfiler; en rad förklarar att mikrofonen i sidan kräver https.
   0.0.128: tavlan Akvarium (typ `aquarium`, högst en – panelen visar inte "+ Akvarium" om en finns). Servern
   (`core/aquarium.py`) äger fiskarna {id, kind (tetra/angel/guppy/discus/sword + eel/catfish), pattern 0–7, c1/c2/c3,
   name, size, born ms, arrive (None | "pending" | ms)}, `seed` (utseendet), `planted`, `last_week`; `save_boards`
   behåller dem, inställningarna (feed, chase, pump, cap/shoe/castle/corals/stones, plants, water, lamp, grow_weeks,
   max_visible, quality) kommer från panelen. `board_aquarium {add|update|remove|new_tank}` sparas direkt. Full pott! →
   `boards._aquarium_reward`: högst en fisk per ISO-vecka, "pending" tills akvariet visas (`_check_shown` →
   `arrive_pending`), sedan 20 s. Ritningen: `web/aquarium.js` (ES5, canvas, ≤30 bilder/s, still bakgrund en gång;
   keps/sko/sandslott som egna små bilder med genomskinligt hål, fiskar i dem ritas emellan; malen putsar rutan –
   algfilm som den torkar bort; `max_visible` – övriga gömmer sig och turas om; lampa av = mörkare och enklare).
   Visningssidan laddar `aquarium.js` första gången (servern `/aquarium.js`, förhandsvisningen /bildschema_static/),
   panelen använder `drawFish` för bilderna i fisklistan. Test `dev/stubtests/aquarium.py`, mock-läget `board-aq`
   (EXTRA=n, DROP=1, LAMP=0, MAXV). Pumpen = innerfilter på sidoglaset (låda med sugkoppar, motorhuvud, munstycke som
   blåser bubblor i sidled, luftslang till ytan; `filterGeom`). "+ Lägg till fisk" = slumpat förslag som kan ändras (🎲).
   0.0.129: pumpen ritad som ett litet innerfilter av klassisk modell (förebild Eheim pickup 60, utan märke): mörk
   behållare med rundade hörn och intagsspringor nertill, pumphuvud med grönt lock, runt vridbart utlopp i sidled
   (bubblorna), luftslang till ytan, sugkoppar bakom. Ungefär dubbelt så hög som bred.
   0.0.130: pumpen omritad efter användarens skiss: runt utblås som en hatt på svart lock (munstycket i sidled, bubblorna),
   stort grönt filter, svart insugsdel nästan lika hög med springor ända upp utom under texten, svart kabel från mitten
   av baksidan upp till ytan. Röd kursiv text i insugsdelens övre vänstra hörn: `pump_text` = date (11DEC, förval) |
   clock | custom (`pump_label`, högst 6 tecken) | none – fetstil om den får plats, ritas varje bild (`paintFilterText`).
   Malen går upp på rutan mer sällan.
   0.0.131: malen hälften så stor, mörkbrun (förvalet; `aquarium.migrate` byter den gamla ljusa förvalsfärgen vid
   laddning, ändrade färger rörs inte) och med en stor sugmun som "tuggar" (formen ändras, `lk.chew`) – den tuggar sig
   fram på marken och på rutan (rör sig i ryck). Skon/kepsen/slottet: insidan ritas varje bild över det som är bakom
   (`paintInside`) – förut syntes växter bakom genom hålet.
   0.0.132: listan över rutiner/tavlor ligger kvar till vänster även när kalendern står bredvid (0.0.125:s lista ovanför
   var inte önskad). I stället: kolumnerna minmax(745px) (lista + redigerare) + minmax(400px) (kalendern), `WIDE_PX` 1190.
   0.0.133: akvariet – en fisk i kepsen/skon/slottet ritas efter föremålet, klippt till hålet (syns bara i öppningen,
   inget av kanten/spännet framför), och vänder sig inte fram och tillbaka där inne (riktningen låst; ålen ligger
   still och sticker långsamt ut huvudet). "Antal" per fisk (`count` 1–30): visningssidan gör kopior (`id#n`, lite
   olika storlek); max_visible räknar kopiorna.
   0.0.134: akvariet – en fisk på väg in i slottet fastnade ovanför porten (golvet för simmande fiskar låg ovanför
   porten): på väg in får den gå ner till öppningen, och når den inte fram inom 20 s ger den upp (`caveSince`; den som
   skulle gömma sig simmar ut ur bild i stället).
   0.0.135: akvariet – vid matning kommer ålen ut ur sitt gömställe, och varannan gång simmar den upp i en båge och
   nappar en bit på vägen ner (läget `snap`). Inställningar "Ålen och malen": `eel_speed`/`catfish_speed`
   (slow|normal|fast) och `algae` (off|little|normal|much – algfilmen som malen putsar).
   0.0.136: pumpens text centreras mellan pumpens vänsterkant och den första springan till höger om texten
   (`textLayout` – samma beräkning bestämmer vilka springor som börjar under texten), och fetstilen är fetare
   ("Arial Black" + en kontur i samma färg).
   0.0.137: akvariet – fiskarnas färger väljs i en egen ruta med 24 färger (`FISH_PALETTE`, ett tryck väljer och
   stänger; "Annan färg …" = webbläsarens väljare) i stället för webbläsarens färgväljare direkt. Stimfiskar besöker
   inte kepsen/skon/slottet på egen hand, andra stannar 6–12 s (`stay`) och simmar sedan upp och bort från öppningen.
   Ålen fyra gånger snabbare (fart 0,2) och varierande, men nästan stilla i gömstället.
   0.0.138: "Visa nu" avslutades direkt om en rutin (eller rutin utan tid) redan pågick på platsen – nu vinner "Visa
   nu" över det som redan pågick (även före automatisk delad skärm), och bara en rutin som börjar efter knapptrycket
   avslutar den. `boards.override_at` (place → ms, sparas som `override_at` i bildschema.boards, saknas = 0 = som förut).
   Test `dev/stubtests/show_now.py`.
   0.0.139: fel i akvariets ritning laddar inte längre om visningssidan (var 5:e minut) – de fångas i akvariet
   (`Tank._frame`, `buildAquarium`), och sidans senaste fel (`window.bsLastError`, även från `window.onerror`) skickas
   med i rapporten (`d=` fält 8 → `screens.seen[…]["error"]`) och visas i panelen under skärmen ("Senaste fel på
   sidan"). Malen/ålen simmar inte baklänges: vänder när de rör sig åt andra hållet även långsamt, och på rutan pekar
   malen dit den kryper (`gang`, svänger mjukt).
   0.0.140: Visning för alla rutiner (med och utan tid): `routine["display"]` = "both" (förval) | "list" (alla moment,
   övre delen = som `view=timeline`) | "now" (bara pågående moment, nedre delen = som `view=now`); `manager.routine_display`
   läser äldre `list_only`/`agenda_list_only` (kryssrutan under Utseende borta). Test `dev/stubtests/routine_display.py`.
   Akvariet: fiskarna dubbelt så stora (inte ålen), malen 5/3; munnar (öppnas när de äter/nafsar, ibland av sig själva;
   diskus: rund mun, `KINDS.mouth`); halväten kanelbulle (`bun`, av/på, egen slump i `layout` så inget annat flyttas),
   fiskar nafsar på den ibland (läget `nibble`, en åt gången); kräfta (`crayfish`, `crawl`): kryper, hoppar bakåt,
   gräver ner sig (sanden yr – `puffs`, sedan en sandhög med ett spröt), kommer upp igen. Mock: CRAY=1, DISCUS=1, DISP=.
   0.0.141: akvariet – var tredje vanlig växt blir hög (55–70 %), och kelp (växtsort 4, `paintKelp`, 1–3 st efter
   `plants`, egen slump). Dykare (`diver`, av/på; första gången 3–8 min efter start, sedan var 15–30 min) som simmar
   tvärs över; hälften av gångerna en haj tätt bakom med öppet gap och tänder – dykaren 2–4 gånger så fort; fiskarna
   flyr. `_spawnDiver(now, shark)` för test, `BildschemaAquarium.paint` (haj/dykare/kräfta) för förslagsbilder.
   0.0.142: hajens gap – insidan grå (inte rött/svart; 0.0.143: genomskinlig – munnen är ett hål i klippningen), tunn underkäke i hajens färg som går mjukt över i hakan
   (inget "gångjärn"); nosen några cm bakom dykarens fenspetsar (`gap` + 4 % av bredden, pendlar 0–3 % till).
   0.0.144: kräftan fyra gånger så stor (`len` 0,44); 0.0.145: hälften av det (0,22).
   0.0.146: akvariet – "Ny plats:" en 🎲-knapp per föremål (slott, keps, sko, kanelbulle): `board_aquarium` action
   `move` + `item` räknar upp `moves[item]` (sparas direkt, behålls vid Spara, nollställs av nytt akvarium); `layout`
   flyttar då föremålet till en slumpad plats så långt från de andra som möjligt (resten av utseendet orört).
   Växter framför föremål: aldrig framför keps/sko/bulle, framför slottet bara vid sidorna (`plantFront`, i `_resize`);
   bullen ritas varje bild efter växterna bakom (`makeBun`). Mock: SEED=, MOVES={"bun":1}.
   0.0.147: föremål med öppning ritas ett i taget bakifrån och fram – insidan, föremålet, fiskarna i det (klippta till
   hålet) – så ett föremål framför täcker det bakom, öppningen också. Ordningen: större sorter längre bak
   (`caveGeom` → `base`; nya sorter behöver bara sin storlek där).
   0.0.148: "Script error." utan fil och rad (inte från Bildschemas egna skript – troligen tv:ns webbläsare) räknas
   inte längre som fel som laddar om visningssidan; sparas som "~…" i `bsLastError`, panelen förklarar det.
   0.0.149: (även: kräftan kryper en bit ner i sanden, `CRAWL` – högen och sanden den gräver upp ligger på botten.)
   STORSTÄDNINGEN (se avsnittet nedan). Motorn `showing.py`: ordningen Visa nu → delad skärm → rutin →
   tavla enligt kalendern → skärmens egen tavla → natt; `async_state(sid, …, part, url_view, preview)` ger sidans svar
   (även `layout` = full|timeline|now och `clear`), förhandsvisningen (`preview_state {screen, view, routine|board}`)
   får exakt samma svar; `windows()`/`needed()` styr skärmarna, `tidy()` (timer) städar. "Visa nu" (`overrides`/
   `override_at` med nycklarna "screen:<id>") gäller tills en rutin för skärmen BÖRJAR. Rutiner startade för hand:
   `manager.manual` (lista med `screens`), ersätter bara på de skärmar den nya visas. Helskärmssidan är borta: skärmtyperna
   `web` (Webbsida) och `https` (Https-sida, f.d. DAKboard); den flyttade webbsidan har `legacy: "http"` (gamla adressen
   utan `screen=`), https-sidan `legacy: "https"`. `screen["views"]` = extra adresser (timeline/now), `screen["board"]`
   + `board_night` = EN tavla när inget annat visas (styrbar skärm hålls på), `screen["clear"]`. Tavlor enligt kalendern:
   `board["screens"]` (None = alla). Ingen rotation, inga "places". Flytten (`migrate.py`, `settings["format"] = 149`).
   Bort: places, keep_light, lead_minutes, size/oldSize, list_only/agenda_list_only, sc.routines, https-only, image
   checked, aquarium.migrate, kiosknamn 0.0.92, säkerhetskopior före 0.0.69, `preview_board`, `remote_users` None (= alla).
   Säkerhetskopia: utan "Inkludera användarkonton och inloggningar" inga konton/inloggningar/nycklar (adressnyckel, SSH)
   och ingen kryptering; med = två lösenord. Återställning slår ihop konton/inloggningar/nycklar (befintligt vinner), ångra
   = exakt (`merge=False`). Buggen bakom "förhandsvisningen visar bara klockan": två saker hette `_signed` i api.py (nu en
   signering). Panelen: ett kort per skärm (adresser, "+ Lägg till adress", tavla, natt, genomskinlig), natten under
   Utseende, tavlans "Var tavlan visas" (kalenderskärmar), förhandsvisningen väljer skärm/adress, en hopfällningsmekanism
   (`data-act="fold"`, `_isOpen`), `lists` (teman, skärmtyper, tavelsorter) från kärnan. Kalendern bredvid från 1080 px
   (kalenderkolumnen minst 290 px; 0.0.150: rutinkolumnen mäts). Tester: `migration.py`, `day_scenario.py` (sida == förhandsvisning en hel dag).
   0.0.150: Bildutsnittet: "Hela bilden"/"Fyll rutan" och "Centrerad i sidled" borta. Ett logaritmiskt reglage per ruta
   (storlek k jämfört med hela bilden, 0,5–max(4, fill·3); märken vid hela bilden och "fyller rutan" = `fillSize`,
   snäpper där); lagras som förut: under fill `fit: contain` + zoom (nu även < 1, glaset fyller runt; VIEW-schemat
   0,5–4, visningssidan skalar även < 1), från fill `fit: cover` + zoom (fortsätter fylla när rutan ändrar form).
   Nyp (två fingrar) och styrplattans zoom (wheel med ctrl) i rutan. Dra: shift/↕ = bara upp/ner, ctrl/↔ = bara i sidled
   (knapparna hålls in, även med ett finger på bilden); mellanslag/⊕ centrerar (shift = höjdled, ctrl = sidled) rutan
   man senast rörde. Ny bild: varje ruta fyller, utom när mer än hälften av bilden skulle skäras bort (då hela bilden,
   `defaultView`; Återställ följer samma regel). `lock_x` används inte längre. Momentens miniatyrer och rutinens
   förhandsvisning visar vald GIF-bildruta (`_stepBg`). Rutinkolumnen bredvid kalendern mäts efter de bredaste
   momentraderna (`_measureLeft` → `--lw`, minst 560 px) i stället för fasta 745 px; kalendern bredvid när
   bredden ≥ lw + 290 + 46.
   0.0.151: Tavlor sparas BARA med Spara (utom avbockningar: checklistor, "Bocka ur alla nu", fjärrkontrollens +/−,
   och rutiner utan tid): ny/borttagen tavla, highscore-poäng, akvariet (fiskar, ny plats, nytt utseende) och Läxor
   (töm, pokaler, Full pott!) ändras i panelen och skickas vid Spara (`_bdSave`: save_boards, sedan `_aqSend` = skillnaden
   mot serverns akvarium som board_aquarium-kommandon, och `b._pgOps` som board_progress, sist `boards`). Ny fisk =
   `fish_proposal` (inget sparas; `tank: true` = ett nytt akvariums fiskar, som ersätter serverns vid första Spara).
   "Visa nu" kräver att tavlan är sparad. Natten sparas med "Spara inställningar" (`save_boards` utan `boards` = bara natten).
   0.0.152: Rutinens förhandsvisning (raden i rutininställningen): bilderna i raden är stilla (vald GIF-bildruta, ingen
   animering vid hovring); under raden den stora rutan (`.pbig`, 2,47:1, `previewInset("big")` + stora rutans utsnitt +
   glas, rubriken) med det moment pekaren är över (`_pbigHover`, annars det första), animerad.
   0.0.153: Buggar. Fjärrkontrollens inställningar (skärmar/fästa) använde `data-rs` som rutinens skärmval också
   (rutinens hanterare tog klicket) – nu `data-rmt`. Fjärrkontrollens meny/ljudruta på mobil: z-index 20/21 (över panelens
   flikrad, 15), "Stäng allt" sist i listan (inget eget lager). Popup-fönster låser sidan bakom (`lockScroll` i panelen och
   fjärrkontrollen: alla rullande förfäder genom shadow roots får overflow hidden medan .modal/menyn är öppen).
   Kalendern bredvid: `_measureLeft` räknar momentradens naturliga bredd (bild + `--tw` via en prob + minuter + knappar)
   i stället för att mäta den ritade (som krympte) – ingen återkoppling; `_mergedFits`/`_narrowAt` borta (de gjorde att
   det aldrig blev delat och flimrade); tavlor/rutiner utan moment = `LEFT_PX` 760; kolumnerna minmax(--lw, 1fr) +
   minmax(290px, 1.6fr); redigeraren rullar i sidled om något ändå är för brett. Förhandsvisningen (iframe) är dold tills
   panelen skickat läget (klockan blinkade förbi när ramen laddades om). Bildutsnittet: glaset hämtas först när bilden
   stannat (inte vid varje steg i en dragning), och ingen omritning av hela panelen när man släpper (ryckte på mobil).
   Inbränningsskyddet: inte i halvor (`PART`) eller på genomskinliga sidor; pixlarna sätts i en ImageData-buffert och
   läggs ut med ett putImageData högst var 50:e ms (förut fillRect per pixel – tv:n hackade).
   0.0.154: "Visa nu på [Rutinens/Tavlans skärmar | en skärm | Alla skärmar]" + "Sluta visa" (+ "Stoppa den här
   gången" när en rutin går enligt kalendern) – samma rad överst för rutiner, rutiner utan tid och tavlor
   (`_showRowHtml`, `_showNow`; `_showOn`). `start_now {routine_id, screens?}` → `manager.manual[...]["screens"]`;
   en körning startad för hand visas på SINA skärmar även om rutinen inte är vald där (`showing.inst_on`). Tavlor:
   board_show per skärm. Tavlans redigerare har en egen förhandsvisning (iframe som fliken, den sparade tavlan, på
   förhandsvisningens valda skärm); "Förhandsvisa →" borta. Förhandsvisningsfliken listar rutiner utan tid (ingen
   tidsreglage). Fristående: `/bildschema_static/` släppte inte igenom .html – förhandsvisningen var alltid svart där.
   Test `dev/stubtests/start_on.py`.
   0.0.155: Akvariet. Sanden (och kullarna bakom) går ända ut till båda kanterna (punkterna räknas med index, inte
   x += W/n). Föremålens sand är en egen bild (`g.sand`) som ritas EFTER fiskarna inne i föremålet – de är bakom den;
   sanden har kräftans mjuka gradient (`mound(ctx, w, h, S)`), lägre runt kepsen. Vändning: så länge `face` inte är ±1
   ritas fisken via en egen canvas (`_turnCv`): minst 20 % bred, 7 % högre, skuggad rund (mörka kanter, ljus mitt), utan
   snedställning (inte i `low`). Säkerhetskopia av akvariet: "⬇ Ladda ner" (den sparade tavlan som JSON
   `{bildschema_aquarium: 1, aquarium}`) och "⬆ Återställ från fil …" (visas direkt, skickas vid Spara som
   `board_aquarium_restore {board, data: {fish, seed, moves, planted}}`; inställningarna följer tavlan).
   0.0.156: Rutinens förhandsvisning i redigeraren följer Visning: "list" = bara raden, "now" = bara stora rutan
   (det moment som senast pekades på, annars det första), "both" = båda.
   0.0.157: akvariet – den ljusa randen överst (vattenytan när lampan är på) är borttagen.
   0.0.158: Bara tidslinjen (view=timeline / Visning "list") på en egen skärm och i förhandsvisningen: raden lika hög
   som på hela sidan (28rem, samma rem), centrerad i höjdled (`tlsame`); inbäddad i en annan sida (iframe, t.ex.
   DAKboard) fyller raden fönstret som förut. Panelens `_ratios` mätta på sidan i 1920×1080: stora rutan 2,467
   (both/list) resp. 2,046 ("now"), rutin utan tid 2,078 resp. 1,908 och rutor (1920−4u)/n−1,2u breda; `.pbig` får
   förhållandet inline (bildutsnitt, fillSize och defaultView följer).
   0.0.159: Rutinredigerarnas förhandsvisning (med och utan tid) = visningssidan själv i en 16:9-ram (1920×1080, som
   tavlans; `_pvFrameHtml`), på rutinens första skärm. Den egna raden/stora rutan i panelen är borta (`_previewHtml`,
   `_pbigHtml`, `.preview/.pbig`-CSS). `preview_state` tar `draft` (rutinen som redigeras, `_clean()`-form, inte sparad)
   och `step` (rutin utan tid: momentet visas som aktuellt, `focus` i state → `renderAgenda`); rutin med tid = `position`
   strax efter momentets start. Peka på ett moment i momentlistan eller över ramens rad (`_pvHover`) → det momentet;
   ändringar skickas efter 120 ms (`_pvSendSoon`), och var 15:e s (`_edPreviewTick`). Senaste svaret skickas direkt när
   en ny ram laddats (`_pvLast` per `_pvKey`). Redigerarna visar alltid hela sidan (inte skärmens extra adresser);
   förhandsvisningsfliken har kvar storleksvalet. `_ratios` används bara av bildutsnittet.
   0.0.160: Klocka och rubrik per rutin/tavla: `clock_view` = {clock, title: {on, pos tc|tl|tr|bl|br, size 50–200 %,
   mode room|overlay}} (None = förvalet). Förval `settings["clock_view"]` under Utseende (saknas: på, uppe i mitten,
   100 %, room); tavlor som fyller skärmen (foto/akvarium/webbsida) har eget förval: klockan ovanpå nere till höger,
   ingen rubrik, webbsidan bara med det gamla `clock: true` (kryssrutan "Visa klockan i hörnet" borta, värdet läses
   som förval). `showing.clock_view(state)` → `state["clock_view"]`; visningssidan `applyClock` flyttar #clock/#title
   till header (övre bandet), #foot (nedre) eller #ov (ovanpå, `.ovp.p-<pos>`), `--cks`/`--tts` = storlek. Panelen:
   `clockRows` (Visning för rutiner, ny hopfälld "Visning" för tavlor, Utseende), `cleanClock`. Test `clock_view.py`,
   mock `CLOCK=<json>`. Bildutsnittet: "↶ Ångra" (+ ctrl/cmd+Z): `_vHist` (ögonblicksbilder av stegets utsnitt och
   stillbild, `_vCommitSoon` 350 ms efter ändring).
   0.0.161: Tavlans förhandsvisning visar osparade ändringar: `preview_state` tar `board_draft` (`cleanBoard`, bara
   tavlor med id) → `async_board_state(draft=)` → `boards.merged(draft, stored)` – samma sammanslagning som Spara
   (`async_set` använder den): serverns delar (avbockningar, Läxornas fyllda/pokaler, akvariets fiskar/utseende) från
   den sparade. Det som skickas med egna kommandon vid Spara (fiskar, ny plats, pokaler) syns först efter Spara.
   `_board_json` har `clock_view` (webbsidan även `clock`), så `showing.clock_view` läser tavlan ur svaret (ingen uppslagning).
   0.0.162: Förhandsvisningens reglage även för rutiner utan tid (0–1000 över momenten: två moment = byte vid mitten,
   `_pvStepAt` → `step`) och ovanför förhandsvisningen i rutinredigerarna – samma kod (`_pvSliderHtml`, `_pvCtx` =
   rutinen + läget: fliken `this._pv`, redigeraren `this._edPv`, `_pvSetPos`, `_pvStepPos` när man pekar på ett moment).
   En timer (`_startPreview`) för fliken och redigeraren: ▶ flyttar fram, fliken frågar varje sekund, redigeraren var 15:e
   (eller varje sekund när ▶ spelar); `_pvStep`/`_edPreviewTick` borta.
   0.0.163: Storstädningen steg 2, del A: allt visa/sluta visa via `control.async_show(p, ref, screens)` och
   `control.async_stop(p, ref, screens)` (ref "r:<id>"/"b:<id>", "r:"/"b:" = vilken som helst, None = allt; screens None =
   egna: rutinens skärmar / tavlans kalenderskärmar, annars alla). Panelens kommandon `show {ref, screens?}` och
   `stop {ref?, screens?}` ersätter start_now/stop_now/board_show/board_stop; remote_show/remote_close_all (fjärrkontrollens
   behörighet + svar) och HA:s tjänster/väljare är tunna omslag. agenda_close (avbockningens "Stäng", användare) kvar.
   45 kommandon. Test `start_on.py`. Kvar: del B (skärmstyrningen som önskat läge per skärm med kö).
   0.0.164: Kalendern bredvid: listan fast, redigeraren 44 % / kalendern 56 % av resten (`.merged` calc, samma för alla
   rutiner; bredvid när redigeraren ≥ `EDITOR_PX` 380 och kalendern ≥ 290) – `_measureLeft`/`--lw`/`LEFT_PX` borta.
   Förhandsvisningens svarta ruta = exakt sidans storlek, centrerad, följer kolumnen (`.pvbox` + ResizeObserver i
   `_pvLayout`). Fiskens namnfält halva bredden. Fjärrkontrollens meny på mobil: padding-top + safe-area (rubriken låg
   under statusraden). "Skärmar" (`_showOnHtml`, en ruta per skärm) för rutiner och tavlor – tavlans "Var tavlan visas"
   och förklaringen borta; tavlor: "Alla skärmar" = `screens` None. Alla confirm() → `_ask(text, ok)` (egen ruta med två
   knappar; HA-appen visade bara OK), `_click`/`_bdAction` async. Admin-fjärrkontroll (HA): `settings["remote_admins"]`
   (konto-id / "ha:<id>"), kryssrutor under Användare (`_remoteAdminsHtml`); `api.run` sätter `Caller.remote_admin` →
   `REMOTE_ADMIN`-kommandona (nu i api.py; HA-websocket utan require_admin för dem), `remote_data()["admin"]` + meny,
   `remote_ok` alla. Klocka/rubrik när bara en del av rutinen visas (Visning list/now): dolda som förval, rutinens egen
   inställning visar dem (`showing.clock_view(state, url_view)`; skärmens extra adresser alltid utan; visningssidan visar
   banden när klockan/rubriken är på även i v-timeline/v-now).
   0.0.165: Buggar från 0.0.161: förhandsvisningsfliken visade inga tavlor (`_pvSend`: tavelgrenen bröt else-if-kedjan,
   "b:<id>" skickades som rutin). Tavlor visar aldrig rubriken under klockan (`showing.clock_view`: title av) – en egen
   klockinställning tog annars med förvalets rubrik, och den tomma rubriken gav ett svart band överst (akvariet).
   0.0.166: Tavlans förhandsvisning visar även det som Spara skickar med egna kommandon: `preview_state` tar
   `board_local` (panelens fish/seed/moves/planted, rows/pot) → `boards.preview_board(draft, stored, local)`. Inbrännings-
   skyddet borttaget helt (visningssidan). Muspekaren på tv:n visades vid varje omritning: webbläsaren skickar mousemove
   när sidan under en stilla pekare ändras – nu bara när pekaren flyttats (`screenX/Y`). Dykarens bubblor stod still när
   dykaren försvunnit (uppdaterades bara medan han fanns). Fjärrkontrollen: menyerna behåller sin rullning vid omritning,
   och ingen omritning medan inspelningens namn skrivs (tangentbordet stängdes). Fiskens 🎲 först på övre raden.
   Bildutsnittets "↶ Ångra" till höger om Klar.
   0.0.167: Fjärrkontrollens Visa (admin): det som visas har ett rött ✕ och stängs vid tryck; allt annat stänger först
   allt som visas (även rutiner enligt kalendern, den här gången – `control.async_stop(p, None)`) och visas sedan
   (`api._remote_on`: manuella + pågående rutiner + "visa nu"-tavlor). Ljudrutan: Spela-knappen ovanför mottagarna;
   `settings["remote_tap_play"]` (Inställningar → Fjärrkontroll) = ljuden spelas vid tryck, gråa tills en mottagare är
   vald. Läxor: pokal direkt när en rad blir full, Full pott! när den sista raden gör alla fulla (igen varje gång);
   veckotömningen ger ingen pokal, `pot_ready` borta. HA: högtalarna startas samtidigt (`asyncio.gather` i `_deliver`).
   0.0.168: Fjärrkontrollen visar en tavla på tavlans egna skärmar (som panelens Visa nu; inga valda = alla) –
   skärmvalet `remote_screens` under "Fjärrkontroll – vad som visas" är borta (schemat tar emot det, `save_settings` tar bort det).
   0.0.169: Ljudsynk (Inställningar → Ljud): `screen["sound_delay"]` (hur sent sidans webbläsare spelar, ms) och
   `settings["sound_delays"]` {högtalare: ms}. Planerade ljud: varje mottagare startas sin fördröjning tidigare
   (`_plan` startar timern den långsammastes tid före, `_async_play(at=)` väntar per grupp; sidan spelar `at - sound_delay`,
   `state["sound_delay"]`, setTimeout på ms). Ljud nu (händelser, fjärrkontrollen = `async_play_now`): hörs efter den
   långsammaste + 400 ms (`LIVE_MARGIN_MS`, när sidor är med) – live cue `play` (ms) + `delay` (sidans). Testa-knappen
   (`sound_sync_test`, ljudet "tick") med värdena i fälten, osparade. Avstängd tv (skärmens mediaspelare / inte högtalare)
   får aldrig ljud (`_async_play`), sidan spelar där den visas. Klockan för `at`: `dt_util` (som sidornas `now`). Test `sound_sync.py`.
   0.0.170: Storstädningen steg 2, del B: skärmarnas kö. Allt som styr en skärm (timrar, Visa nu/Sluta visa, rutin
   stoppad, panelens Slå på/Stäng av, HA:s switch/tjänster, fjärrkontrollen) går via `screens.request(screen, action)`
   → en arbetare per skärm (`_work`), en sak i taget; det som väntar ersätts av en nyare önskan, samma sak görs inte två
   gånger. `_safe` = request + vänta, `async_do` (test_screen) väntar och kastar fel, "test" direkt. `doing(sid)` →
   panelen ("⏳ Slår på …", `screen_status[...]["doing"]`). Tv-stegen oförändrade (`ha_screens.golden`). Test `screen_queue.py`.
   Tv:ar får aldrig ljud via mediaspelaren (skärmarnas mediaspelare + `speaker: False`); sidan spelar där den visas.
   En tv som stängts av mitt i lämnas av; fjärrkontrollen (admin) har "Avstängda skärmar → Slå på X igen" för skärmar
   som ska visa något nu men är av (`menu["screens_off"]`, `remote_screen_on`; Pi/lokal bara när `pi_on` är False). 47 kommandon.
   0.0.171: Läxor: när Full pott! nås är tavlan klar – inga +/− i fjärrkontrollen (servern ignorerar dem) förrän det
   kommer nya läxor (en rad töms, veckovis eller för hand); i stället "↶ Ångra" i 2 min (`POT_UNDO_SECONDS`,
   `b["pot_undo"]` = {at, row, aquarium, fish, week}, `remote_progress_undo`, admin=False, `progress[...]["done"/"undo"]`
   (undo = till när, ms)): sista delen, dess pokal, Full pott! och den nya fisken tillbaka (veckans fisk ledig igen).
   "−" på en full rad tar tillbaka radens pokal. Akvariet: en fisk som inte hunnit släppas i (20 s) när akvariet slutar
   visas väntar igen (`aquarium.wait_again`) och släpps i uppifrån nästa gång. 48 kommandon.
   0.0.172: Akvariets frys. Fisk `frozen` (ms) = i frysen (behåller allt, ålder står still: `born` flyttas fram vid
   återupplivning), `keep` = 🔒 fryses aldrig av sig själv. `max_fish` (förval 20, kopior räknas; `max_visible` oförändrad,
   finns av prestandaskäl): fler → den äldsta (inte keep, inte den nya) fryses – vid "add" och Full pott! (`aquarium.enforce`;
   ångra Full pott! tar ut dem igen, `pot_undo["frozen"]`). Återuppliva = släpps i uppifrån, max höjs om akvariet är fullt.
   `board_aquarium` freeze/revive; panelen: ❄️/🔒 per fisk, hopfälld "❄️ Frysen" (Återuppliva, ✕, Avfrosta frysen = ta
   bort alla frysta), skickas vid Spara (`_aqSend`). Visningssidan får en nyss fryst fisk i 90 s (`FROZEN_SHOWN_MS`) –
   den simmar ut ur bild (`s.gone`). Test `aquarium_freezer.py`.
   0.0.173: Akvariets redigerare: två hopfällda avdelningar (`foldHead`): "🐟 Fiskar" (antal / max; listan, + Lägg till
   fisk, Frysen) och "⚙ Akvariets inställningar" (föremålen med en 🎲 "Ny plats" framför varje påslaget – raden "Ny plats:"
   borta –, Slumpa nytt akvarium, alla val, säkerhetskopian sist).
   0.0.174: Fjärrkontrollens Visa: det som visas stängs bara med sitt ✕ (`remote_show {ref, close: true}`); ett tryck på
   resten av rutan gör inget (`data-a="shown"`). Akvariet: Frysen är en egen hopfälld avdelning direkt efter "Fiskar"
   (0.0.175; inte inuti den).
   0.0.176: Bugg: en borttagen tavla kom tillbaka – borttagningen väntade på Spara, som sitter i tavlans egen redigerare
   (borta med tavlan). Nu tas den bort på servern direkt (`save_boards` med de sparade tavlorna utom den; andra osparade
   ändringar förblir osparade). "+ Ny tavla" (som "+ Ny rutin") i stället för en liten knapp per sort → rutan
   `_choose(text, [[värde, etikett]])` med sorterna.
   0.0.177: (0.0.176 pushades med inaktuell kärnkopia – releasen skapades inte; kör testerna med `> logg; grep FAIL`,
   inte `| tail` före `&&`.) Fjärrkontrollens Visa stängde av tv:n vid byte tavla → tavla: det gamla stängdes först
   (skärmen behövdes inte → "end"). Nu visas det nya först och sedan stängs det andra (`before - {ref}`, ett i taget).
   Test `remote_switch.py`.
   0.0.178: Läxor: vid Full pott! spelas bara Full pott!-ljudet (inte radens pokalljud, som ändå avbröts).
   0.0.179: "Utan klocka" per adress i skärmens kort (`screen["no_clock"]` = ["full"|"timeline"|"now"]): sidans klocka
   av på den adressen, även med tavla/delad skärm (efter `showing.clock_view` i `async_state`). Test `no_clock.py`.
   0.0.180: "Utan klocka" gäller även när inget visas (vilosidan: `clock_view` None → klocka/rubrik av).
   0.0.181: Visningssidans ljud med Web Audio (tv:ns fördröjning varierade 700–1100 ms): ljuden hämtas och avkodas i
   förväg (`prefetch` → `decodeAudioData`, `buffers`), bokas på exakt tid i ljudklockan (`bookSound(url, wait)`,
   upp till 1,5 s före; en senare cue stoppar den förra), ett ljud som inte hämtats än (fjärrkontrollen) hämtas först och
   bokas på resten av väntetiden. Upplåsning: `resume()` + en tyst buffert. Utan Web Audio / ej upplåst / ej avkodat:
   ljudelementet som förut. Uppläst text oförändrad. Ingen automatisk `outputLatency`-kompensation (ljudsynken kalibreras för hand).
   0.0.182: Pumpens text slutar alltid före de två sista springorna (som går ända upp) – förut berodde antalet på textens
   bredd, alltså på vilka typsnitt webbläsaren har (tv:n: en). Bredare text pressas ihop (`textLayout`).
   0.0.183: Akvariet – julslinga på sandslottet (`xmas`, förval av, kryssruta bredvid Sandslott): en slinga som slingrar
   sig i spiral runt varje torn och upp i spirorna (`CASTLE_TOWERS`, `castleLights(S)`); tråden (mörkgrön, bara framsidan)
   bakas in i slottets bild i rätt lager (de bakre tornens bakom muren, `paintWires`), varmvita lampor med sken
   (`bulbGlow`-sprite) ritas i en egen bild ~8 ggr/s (`paintBulbs` → `g.bulbCv`) som läggs över slottet varje bild;
   långsam andning, några blinkar snabbare; lyser även med lampan av (större sken). Mock `XMAS=1`.
   0.0.184: julslingan omgjord: EN slinga som hänger i bågar från hörn till hörn (tinnarnas hörn, takens nedre hörn) –
   vänstra tornet, de bakre tornens tak, ner bakom högra tornet till muren, längs de främre tornen och porten
   (`castleLights` → `way`); delar bakom muren/främre torn syns inte (`back` + `castleFront`). Slingan lyser upp slottet
   (`castleGlow`: varma ljuspooler klippta till slottet, "lighter" ovanpå, starkare med lampan av). Tomteluva på hajen:
   egen kryssruta `santa_hat` (förval av, visas när Dykare är på; `paintSantaHat`). Mock `XMAS=1`, `HAT=1`.
   0.0.185: prestanda (tv:n): slingans sken på slottet bakas in i slottets bild (`makeDecor`, inget "lighter"-lager per
   bild); med enklare kvalitet (`low`, även lampan av) bakas också tråden och lamporna in, stilla (`g.baked`, ingen
   `paintBulbs`). Mock `QUALITY=low`.
   0.0.186: bugg från 0.0.185: med lampan av saknades slingans delar utanför slottet (de upp till mitttornet) –
   mörkläggningen lämnade "source-atop" kvar i `makeDecor`, så det inbakade ritades bara ovanpå slottet.
B. Releaser på GitHub ✅ (0.0.82) – `.github/workflows/release.yml`: vid push till main skapas taggen + releasen
   `v<VERSION>` om den inte finns (kontrollerar att de tre versionsnumren stämmer, kärnans kopia, syntax).
   Versionshöjning = release; HACS erbjuder releaserna som uppdateringar. Releasetexten = commit-raderna sedan förra.

## Bildschema OS (påbörjad 0.0.83, inte provad på riktig Pi än)
- **Bygg ALDRIG en ny avbildning (starta inte workflowen) utan att fråga användaren först.**
- `.github/workflows/image.yml` (knappen *Bildschema OS* under Actions): pi-gen (gren arm64, trixie) i docker på
  GitHubs ARM-maskin, stage0–2 + `image/stage-bildschema` (kör `install.sh --image` i chroot, låser pi-användaren;
  `01-sources` samlar källkoden). Lägger `Bildschema-OS-<v>.img.xz` (+ .sha256) och `…-sources.tar.xz` i releasen
  `v<VERSION>` (som måste finnas). Värdnamn bildschema, ingen SSH, ingen förstagångsguide för användare,
  utan Raspberry Pi Connect (sluten källkod, fjärråtkomst via deras moln – Tailscale används).
- `install.sh --image`: inga frågor, inget startas; code.txt i /boot/firmware, drop-in `bildschema-os.conf`
  (BILDSCHEMA_CODE_FILE, BILDSCHEMA_EXTRA_PORT=80, CAP_NET_BIND_SERVICE), `bildschema-firstboot` (tidszon vid första
  starten om den är standard, sedan omstart av tjänsten), unattended-upgrades, kiosken på. Språket = systemets.
- Reservinloggning/första admin: `standalone/…/rescue.py` (bara när BILDSCHEMA_CODE_FILE finns), `/api/bildschema/setup`,
  `me` → setup/code/admins, formuläret i `web/index.html`; root-hjälpen `codefile reset`. Test `dev/stubtests/rescue.py`.
- Källkod: Raspberry Pis paket som källpaket, Debians som lista med snapshot.debian.org-adresser, Python-bibliotek
  som lista, cliairplay (GPL-3.0) med undermoduler.

## Senare: färdig avbildning "Bildschema OS" (efter steg 5–8)
- Bara Raspberry Pi (64-bit, Pi 3 och nyare); kanske en VM-avbildning i framtiden. Datorer använder install.sh.
- Raspberry Pi OS Lite byggd med pi-gen + samma steg som install.sh, på GitHub **bara vid knapptryck** (workflow_dispatch),
  .img.xz läggs till releasen.
  Namn "Bildschema OS" – "bygger på Raspberry Pi OS/Debian, för Raspberry Pi", ingen Raspberry Pi-logga.
- Första administratören / reservinloggning: avbildningen har `code.txt` på startpartitionen (FAT) med raderna
  `användare=` och `lösenord=` (tomma). Står något i båda vid en uppstart (vilken som helst) går det att logga in
  med dem som tillfällig administratör (inget konto skapas). Filen återställs till de tomma raderna först när
  någon har lyckats logga in med ett vanligt administratörskonto – fram till dess fungerar code.txt igen,
  t.ex. efter utloggning. Finns ingen administratör och filen är tom: webben visar ett
  formulär där admin-lösenordet sätts. Finns ingen administratör men filen är ifylld: inget öppet formulär –
  man skickas till inloggningen och måste logga in med uppgifterna i code.txt.
  Finns administratör och filen är ifylld: inloggningssidan visar en text om att reservinloggningen i code.txt
  är aktiv och att filen töms när man loggar in med ett vanligt administratörskonto. Saknas filen (raderad) vid en uppstart visas formuläret oavsett om det
  finns administratörer (enkel räddning utan datorvana – samma fysiska åtkomst som att fylla i filen), tills en ny
  administratör skapats där; befintliga konton ligger kvar. Filen skapas på nytt med de tomma raderna.
- Allt förinstallerat i avbildningen; vid första starten bara Pi OS egna steg, sedan startar Bildschema direkt
  (inloggningen så snart nätverket är uppe). Tidszonsuppslag och uppdateringar i bakgrunden.
- Värdnamn `bildschema` som standard (→ `http://bildschema.local`), och sidan nås även på port 80 (tjänsten får
  bara rätt till porten, körs inte som root); 8124 fungerar som förut.
- Tidszon från Imagers inställning, annars slås den upp vid första starten. unattended-upgrades på.
- Källpaket för allt i avbildningen publiceras vid varje release och sparas minst 3 år (GPL). Firmware
  (Broadcom/Cypress) får spridas binärt, oförändrat, för Raspberry Pi – licenstexterna ska ligga kvar.

## Storstädning av vad som visas (beslutad 2026-12-14; release 1 = 0.0.149 ✅)
Kvar: (release 2) ~~allt via två kommandon "visa"/"sluta visa"~~ ✅ 0.0.163 + ~~skärmstyrningen med kö~~ ✅ 0.0.170; bildutsnittet ✅ (0.0.150, 0.0.152). Agenda-kortet och fjärrkontrollen använder redan
samma kommandon (agenda_check/agenda_close).
- **Motor** `showing.py`: EN funktion avgör vad en skärm visar (tv-sida, förhandsgranskning, fjärrkontroll, skärmstyrning,
  HA-entiteter använder den). Inga sidoeffekter vid läsning; utgånget städas av en timer (`tidy`).
  Ordning: Visa nu → delad skärm → rutin → skärmens tavla → natt.
- **Regler:** "Visa nu" gäller tills en rutin för skärmen BÖRJAR (inte under nedräkning). En rutin visas bara på sina
  valda skärmar (är skärmen vald och visar annat: Visa nu vinner / delad skärm som i dag). Rutin startad för hand
  ersätter en tidigare manuell bara på de skärmar där den nya visas.
- **Skärmar = sidor.** Helskärmssidan försvinner: typerna `web` (Webbsida) och `https` (Https-sida, f.d. "DAKboard" –
  byt namn i text och kod, DAKboard bara som exempel). Gamla adressen utan `screen=` = Webbsida-skärmen "Helskärmssidan";
  DAKboard-adressen behålls (blir Https-sidan). Varje skärm ett kort med allt: adresser (Hela sidan från början,
  "+ Lägg till adress" för Bara tidslinjen / Bara aktuellt moment), tavla, tema, delad skärm, väckning m.m.
- **Tavlor:** skärmen har EN tavla för när inget annat visas (rullgardin, förval Ingen) + "Även på natten". Styrbar
  skärm med tavla hålls på (ingen "slå på"-inställning, inget "aldrig"). Kalendertavlor fungerar som rutiner: händelse
  med tavlans namn visar den på tavlans skärmar (lista som rutiner, alla förvalda), väcker skärmen, delas med rutin.
  Ingen rotation mellan flera tavlor. Kortet "Tavlor – var de visas" försvinner (natten under Utseende).
- **Visningsläge** (hela/lista/aktuellt) i motorn: adressens view, rutinens val när hela sidan.
- **Förhandsgranskningen** = exakt samma svar som skärmens sida (även när tv:n är av).
- **Knappar:** allt via två kommandon "visa"/"sluta visa". Skärmstyrning som önskat läge per skärm + kö (ett steg i taget).
- **Flytt (bara från 0.0.148, inget äldre behövs):** places → skärmarnas tavla (tv som bara visade Helskärmssidans
  tavlor får Ingen; flera tavlor → första, avisering), kalenderläge → tavlans skärmar (övriga tavlor tom lista);
  `remote_users` None → dagens konton; gamla HA-väljare "Tavla på …" tas bort ur entitetsregistret (avisering).
  Sedan bort med alla gamla läsvägar: keep_light, lead_minutes, size/left_size/oldSize, list_only/agenda_list_only,
  sc.routines, https-only 0.0.29, image checked, aquarium.migrate, kiosk-namn 0.0.92, backup före 0.0.69, `_count_frames`.
- **Dubbletter att städa:** StillView två gånger (websocket.py), upload ljud/bild (HA sound.py), bild/ljud-vyer i tre
  skal → kärnan, momentens JSON två gånger (manager), ny bild två vägar, momentkolumner två gånger (display.html),
  listor (skärmtyper, fiskarter, teman, tavelsorter) bara i kärnan → panelen får dem, agenda-kortet = fjärrkontrollens
  avbockning, tv-test på ett ställe, tre ljudinställnings-UI → en, hopfällda avdelningar → en mekanism, signering på ett
  ställe, ~70 oanvända + 6 dubbla översättningar.
- **Bildutsnittet (zoomsidan):** bort med "hela bilden"/"fyll rutan" – ett reglage zoomar både ut och in (även nyp på
  touch och styrplattans zoom). "Centrera i sidled" ersätts: håll ctrl = centrerad i höjdled, shift = i sidled (mobil: två
  knappar att hålla), ingen = fri flytt. Alla stillbilder (i och utanför zoomrutan) visar vald gif-bildruta. Förhandsgranskningen
  får en större ruta under med rätt proportioner: bilden man håller musen över visas där, animerad; de övre följer inställningarna.
- **Säkerhetskopia:** kryssruta "Inkludera användarkonton och inloggningar" → två lösenordsfält (lika, krävs). Utan: ingen
  kryptering, inga konton/inloggningar/nycklar (adressnyckel, SSH-nyckel). Återställning: konton/inloggningar/nycklar som
  finns behålls (samma namn: befintligt vinner), nya i filen läggs till; övrigt ersätts som i dag.

## Plan framåt: wifi och hotspot (fristående, inte påbörjat)
- Wifi-flik i inställningarna: wifi-klient (söka nät, ansluta, glömma) ELLER hotspot – aldrig båda samtidigt.
- Hotspot automatiskt bara innan något admin-konto finns, och bara när datorn inte har något nät alls (ingen kabel, inget wifi):
  synligt wifi-namn och slumpat lösenord, som visas som QR-kod det första man ser på den egna skärmen.
- Hotspot inställd under wifi-fliken: eget lösenord, som INTE visas på skärmen.
- Sitter kabel i med internet delas det vidare ut i hotspoten (NAT), men hotspoten når inga andra enheter på LAN.
- Vid anslutning: "logga in på det här nätverket" (captive portal) → Bildschemas inloggning; efter inloggning den
  vanliga förstasidan – administratör: allt, användare: bara de sidor användare får se.
- Den automatiska hotspoten stängs av när datorn får annat nät, eller när wifi ställs om under inställningarna.

## Plan framåt: städa inställningarna (väntar – användaren tänker igenom det)
- Förslag 0.0.96: grupper (Just nu, Visning, Skärmar och tavlor, Ljud, Kalendrar, Enheter, Användare, Säkerhetskopia,
  Uppdateringar, Datorn, Avancerat), samma i HA och fristående. Beslutat: kategorierna börjar alltid hopfällda.
- Uppdateringar (fristående): söks efter regelbundet och föreslås; man ska kunna välja att uppdateringen körs på
  natten, när den inte krockar med schemalagd visning. Automatiska säkerhetsuppdateringar: svar "nej, enbart på
  os/dator" – oklart om install.sh ska slå på dem, fråga innan.

## Plan framåt: uppläst text (TTS) i den fristående versionen (inte påbörjat)
- Samma syntes som HA:s lokala: Piper (OHF-Voice/piper1-gpl, GPL-3.0 – körs som eget program, inte importerat).
- Röster följer med: svenska `sv_SE-nst` (NST-datat, CC0) och engelska med kommersiellt tillåten licens (t.ex.
  `en_US-ljspeech`, LJ Speech = public domain). INTE röster byggda på Blizzard/lessac (bara icke-kommersiellt, t.ex.
  lessac och amy). Andra språk hämtas vid behov från samma ställe som HA (Hugging Face rhasspy/piper-voices);
  visa röstens licens och visa/tillåt bara röster vars licens tillåter kommersiellt bruk (maskinen säljs).

## Öppna frågor / väntar
- Inga just nu (varningen om väckningsljus som tänds igen i samma rutin föll bort med 0.0.100).
