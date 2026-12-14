# Bildschema – routines as a picture timeline for Home Assistant

🇬🇧 English · 🇸🇪 [Svenska](README.sv.md)

Turns the events in a calendar (e.g. Google Calendar) into a picture timeline shown full screen on a tablet, phone or TV.

## How it works

1. **Routines** (the *Visual schedule* tab in the sidebar): make a routine, e.g. *Morning routine*, and add steps with a title, length in minutes and a picture. Pictures are uploaded right in the panel or picked from HA's media library, and kept in a picture library of their own. Moving GIFs keep their animation, but only move while their step is active. The rest of the time a still is shown, and with ⛶ you choose which frame. With ⛶ next to a step you choose the framing for the row and for the big picture separately: whole picture or fill the box, zoom and which part shows.
2. **Calendar**: choose the calendar in control (e.g. Google Calendar, synced through Home Assistant). The tab shows a week calendar where each routine is drawn with **the end time it will actually get**. An event **with the same name as a routine** shows that routine. The routine starts when the event begins, and the steps' lengths decide when it ends. Choose a routine and click in the calendar: you see right away when it ends and can add it once or repeating: every day, every weekday, every week, every other week, every month or custom (every N days/weeks/months, chosen weekdays, an end date or a number of times). Click an event to delete it.
   - **Week or month** (with week numbers; click one to open that week), and **other calendars** (work, holidays …) can be shown alongside in their own colours. They are only shown; only the chosen calendar drives the screens. The choices are remembered, but the calendar always opens on today.
   - On a **very wide screen** (e.g. ultrawide) the calendar sits beside the routine editor instead of on its own tab: change a step's minutes and the end times in the calendar follow at once.
   - On a **phone** the tabs sit at the bottom of the screen.
3. **Preview**: see exactly what a screen's page shows right now (also when the TV is off), or play a routine or board on that screen in any screen format without affecting the screens.
4. **Settings** (⚙ top right): every **screen** has its own page on Bildschema's **own small web server** (default `http://<HA address>:8124/`), which needs no Home Assistant login. HTTPS (for https pages, set up automatically) and an access key are optional. Sound, appearance and screens are here too.

## A screen's page

- Large digital clock at the top.
- One box per step, its width in proportion to the time (20 min = 4 × the width of 5 min), with a faded picture as background and the total time at the bottom.
- Under each box: the title in bold, a bar filling from left to right, and the time passed. Finished bars stay full, so the row becomes one long time bar.
- At the bottom, centred and larger: the current step with its bar and the time left.
- Before the start the routine is shown with a countdown, after the end with ✓ Done (times set under *Settings*). Otherwise the clock and the next routine are shown.
- Everything scales to the window – from a phone in landscape to a 720p/1080p TV, and stays clear of a phone's notch. Tap once for full screen.
- **iPhone/iPad** (Safari, and Firefox/Chrome there): web pages can't go full screen, so add the page to the home screen (*Share → Add to Home Screen*). Opened from there it runs without the browser's bars. Android can do the same.

## Untimed routines: steps without times, ticked off

An untimed routine (under *Routines → Untimed routines*) looks like a routine on the screen, but without times – only the clock is shown. It is shown when a calendar event with its name begins and stays until the event ends (or, with *Show on the screen now*, until it is closed). Steps are ticked off in the panel or with the **Bildschema – untimed routine** card (`type: custom:bildschema-agenda-card`, optional `agenda: <name>`) on any dashboard – every user can use it. A ticked-off step leaves the screen and the rest are centred; tap again to undo. The box below shows the first step not ticked off. When everything is ticked off, *✕ Close the untimed routine* appears. Untimed routines have no sounds or wake-up light, and the burn-in protection doesn't run while they are shown.

## Remote control: tick off from any device

The **Remote control** tab in the panel shows the untimed routines that are running and all checklist boards, to tick off. Every Home Assistant user can open the panel; users who aren't administrators see only this tab (the server refuses everything else).

The same page is also a web page in Bildschema's own server: `http://<HA address>:8124/fjarrkontroll` (and `https://…:8125/fjarrkontroll` with HTTPS on) – for phones and tablets without a Home Assistant account. You log in with Bildschema's own accounts, created under *Settings → Remote control – users* (name, user name and password). Passwords are stored hashed, a login lasts 90 days on each device, and after repeated wrong passwords the login pauses for a while. Changing a password logs that user out everywhere. Like everything else, the page is only reachable in the home network (or via Tailscale).

## Boards: high score, checklist, photo frame and web page

Under **Routines**, below the routines, you make **boards** – things to show when no routine is running:

- **High score**: names and scores, sorted, with a unit (points, pages, minutes …). Highest or lowest first. Points are given in the panel (+1/−1) or from automations.
- **Checklist**, e.g. "When we get home": items are ticked off by tapping the screen (touch screens), in the panel or from automations. Unticked again every day at a chosen time, or only by hand.
- **Photo frame**: pictures fade into each other with a slow zoom and pan (Ken Burns). Upload pictures, and/or choose a folder in HA's *Media* (subfolders too; pictures are shrunk for the screen automatically).
- **Web page**: any web page full screen, with zoom, reload and a corner clock if you like. Some websites don't allow being shown inside another page; on https pages only https web pages work.

Each screen has **one board for when nothing else is shown** (*Settings → Screens*, default none; at night it is put out unless *Also at night* is ticked). A TV or Raspberry Pi with a board is kept on. Boards can also run **by the calendar**: while an event with the board's name is on, the board is shown on the screens chosen under the board, just like a routine (the screen is turned on, and if a routine runs at the same time the screen is split). Boards can be put in the calendar from the panel too, with an end time of your choice.

**Show now**: on a board's page, pick a screen and press *Show now* (a screen that is off is turned on). It is shown until you press *Stop showing* or a routine begins on that screen – each screen on its own. **At night** the boards can be turned off (black, or see-through on a page with a transparent background); routines are always shown. Changes show up on the displays at once. The order on a screen is: *Show now* → split screen → routine → board by the calendar → the screen's own board → night.

**From the rest of Home Assistant**: each screen gets a select (`select.bildschema_…`) for which board is shown now, and each TV/Pi a switch (`switch.bildschema_…`): on = the page is opened (the TV is turned on), off = the screen is put back. Use them on dashboards and in automations.

High score lists with many names are laid out in two columns, and if they are still too long the list scrolls slowly.

## Wake-up light

Tick 🌅 on a step and the chosen lamps brighten slowly so they are fully lit when the step begins (or a chosen number of minutes before/after). In the window behind 🌅 you choose the lamps, how long it takes, brightness from–to (default 0–100 %) and white from–to (default warmest white to 3000 K). Colour lamps start red and go via orange to the same white light. Several steps in a row with 🌅: the light stays on. At the first step without 🌅, or when the routine ends or is stopped, the lamps fade out – unless *Keep the morning light on after the routine is done* is ticked. If someone turns a lamp off meanwhile, it stays off. *Try it* runs a 30-second sunrise and then puts the lamps back.

## Sound

Each routine can play a sound or read text aloud **when a step starts**, **any number of seconds before a step ends**, **when a step ends** and **when the routine is done**. The routine's settings apply to all steps. With the **speaker symbol** next to a step you choose other sounds, texts and speakers for just that step.

There are built-in sounds, and you can upload your own clips, even from video files. With ffmpeg (included in Home Assistant OS) they are converted to mp3 with an even loudness. The clips are kept in `config/bildschema_sounds/`, so they don't show up among your music in HA's media library.

- **Home Assistant speakers**: Sonos works directly. AirPlay 2 works through Music Assistant (open source) or the Apple TV integration (HomePod). Music Assistant also handles Chromecast, Snapcast and Squeezebox. Speakers that support *announce* (e.g. Sonos and Music Assistant) pause the music and resume it after the sound. HA plays the sounds, so they are heard even when no display is on. Reading aloud on speakers needs a TTS engine (chosen under *Settings*).
- **In the browser**: the sounds can also play on the screens' pages, where the browser's own speech synthesis reads the text aloud. Browsers only play sound after a tap on the screen. Chromium in kiosk mode can be started with `--autoplay-policy=no-user-gesture-required`.

## Web pages and https pages (e.g. for DAKboard)

Besides TVs and Raspberry Pis, *Settings → Screens* has two kinds of screens that are only a page:

- **Web page**: opened in any browser (tablet, phone, TV). The first one is called *Full-screen page* and keeps the old address `http://<HA address>:8124/`.
- **Https page**: the same page over https, for services that only embed https pages (e.g. DAKboard: add a *Website* block and paste the address). With *Transparent background* the service's own background shows through.

Every screen has the whole page as its address; with *+ Add address* it also gets *Only the timeline* (`view=timeline`, without the clock and the big box) and *Only the current step* (`view=now`). All the addresses are ready to copy under the screen.

## HTTPS with DuckDNS, with nothing reachable from the internet

*Settings → HTTPS with DuckDNS* sets it all up with a free name from [DuckDNS](https://www.duckdns.org) that points at Home Assistant's **local** address. You sign in at DuckDNS, add a name and paste the name and token into Bildschema. Then Bildschema, on its own:

1. checks the name and token and points the name at HA's local address (e.g. `192.168.1.50`),
2. installs and configures the official **Duck DNS** app, which fetches a Let's Encrypt certificate through DNS (no open ports) into `/ssl/bildschema-fullchain.pem` / `bildschema-privkey.pem`, so files HA itself may use are left alone,
3. starts HTTPS on port **8125** next to plain HTTP on 8124, (the addresses are under *Settings → Screens* → your https page),
4. keeps it working: renewed certificates are loaded without a restart, and if HA's local address changes, DuckDNS is updated.

A checklist shows that the app is running, that the name points at HA, the certificate's expiry, that HTTPS is running and that your browser reaches the address.

- **Nothing is reachable from outside**: no ports are opened. What is public is only that the name exists and that it points at a local address.
- **Only the https pages depend on DuckDNS**: the TV, the Raspberry Pi and everything else keep using plain http. If DuckDNS is down, a local DNS entry in the router (`<name>.duckdns.org → <HA address>`) keeps the https pages working too.
- Some routers block names that point at local addresses ("DNS rebind protection"); add the name as an exception, or add the local DNS entry above.
- Needs Home Assistant OS (or Supervised). On other installations, point *Settings → Web server → HTTPS* at certificate files of your own.

## Screens: TVs and Raspberry Pi

Under *Settings → Screens* you add TVs and Raspberry Pis, which are turned on and given their page any number of minutes before a routine (or while their board or a board by the calendar is shown), and that can be turned off when the routine is done. Which screens show a routine is chosen under the routine (*Routines → Screens*). The default is set under *Settings*, and from the start it is all screens.

- **Smart TVs**: the TV is woken (with Wake-on-LAN too if you fill in the MAC address) and the page opens in the TV's browser. Once it has opened, HA presses OK, so the page goes full screen without the browser's bar (and sound is allowed in the browser).
  - **Before switching**, the TV's input and volume are noted. Optionally the volume is set with a slider for the routine.
  - **When the routine is over**, the browser is closed and input and volume are put back. A TV that was off is turned off (if *Turn off when the routine is over* is ticked); a TV that was already on is left on, showing what it showed before.
  - **LG (webOS)**: HA's *LG webOS TV* integration. Turn on *Quick Start+* and *Turn on via Wi-Fi* on the TV.
  - **Android TV / Google TV / Fire TV** (also Sony, Philips, TCL …): HA's *Android Debug Bridge* integration (recommended: can set the volume and close the browser) or *Android TV Remote*. The TV needs a browser that opens web links, e.g. TV Bro or Chrome (Fire TV has Silk).
  - **Samsung (Tizen)**: HA's *Samsung Smart TV* integration. HA can start the browser but not give it an address, so set the browser's start page on the TV once to the address shown in the panel.
  - **A TV that is also a speaker**: while the page is shown on it, its sounds are played by the page in the TV's browser instead of through HA (otherwise the TV's media player would cover the page).
- **Raspberry Pi**: HA signs in over SSH (with its own key, which you add on the Pi with a command shown in the panel, or with a password) and starts Chromium in kiosk mode. It can also wake the screen and turn the TV on or off with HDMI-CEC (the `cec-utils` package). Works with Raspberry Pi OS with desktop, both Wayland and X11.

When no routine is shown, the page is completely black (can be turned off under *Settings → Appearance*).

## Built to stay on around the clock

The screens' pages work on old smart TVs, phones and a Raspberry Pi in kiosk mode. It reloads itself when HA or the integration has restarted, after a longer outage, every six hours when no routine is shown, and if something went wrong in the page. It only reloads when the server answers, so it never gets stuck on an error page. Example for a Raspberry Pi:

```
chromium-browser --kiosk --noerrdialogs --autoplay-policy=no-user-gesture-required http://<HA address>:8124/
```

## Backup

*Settings → Backup*: **Download** saves routines (timed and untimed), boards (with scores and ticks), settings, uploaded pictures and sound clips in one zip file. With **Include user accounts and logins** (and a password, typed twice) the file is encrypted (AES-256) and also holds the remote control's accounts, the key in the display addresses, the SSH key for Raspberry Pi and, in the standalone version, the calendar logins and paired devices; the password is needed to restore it and can't be recovered. **Restore from file** replaces routines, boards, settings, pictures and sounds; accounts, logins and keys that are already here are kept (same name: the one here wins) and new ones in the file are added. What was there is saved first (the three latest in `config/bildschema_backups/`) so **Undo the last restore** can bring it back exactly. The https certificate and DuckDNS token are not included – they belong to the DuckDNS app.

## Installation

Add the repository `https://github.com/karlandreasa/ha-bildschema` in Home Assistant's marketplace (or copy `custom_components/bildschema` to `config/custom_components/`), restart and add the **Bildschema** integration under *Settings → Devices & services*.

Google Calendar is added with Home Assistant's own *Google Calendar* integration. To add and delete events from the panel it needs read and write access.

**Signed out of Google after a few days?** Then the Google project is in *Testing* mode, where the sign-in expires after 7 days. Open Google Cloud Console → *APIs & Services* → *OAuth consent screen* → *Audience* and choose **Publish app** (no review is needed for your own use). Then sign in once more in HA. Bildschema shows a notification in HA if the calendar stops answering, and the display keeps going with the events it has already fetched (up to 3 days ahead).

## Without Home Assistant (test version)

Bildschema can also run on its own on a Raspberry Pi (Raspberry Pi OS Lite 64-bit, Trixie) or a computer with Debian 13 – no Docker. In a terminal on that computer:

```
curl -fsSL https://raw.githubusercontent.com/karlandreasa/ha-bildschema/main/standalone/install.sh | sudo bash
```

It can be the first thing you run after the first start. The script asks for the first administrator, waits for the clock, updates the whole system, installs what is needed, picks the local time zone (if the computer still has the default one – looked up from the public IP address) and ends by showing the address with a QR code. If the update needs it, the computer restarts a minute later and Bildschema starts by itself. Open it and log in: administrators see the whole panel, users only the remote control. Users and their permission (**User** or **Administrator**) are created under *Settings*, as are the language, the time zone and the keyboard layout (the last two change the computer's own). The display page has the same addresses as in Home Assistant (`http://<computer>:8124/?k=…`). Update with `sudo bildschema update` (only Bildschema, not the rest of the system).

The wake-up light and text-to-speech are only in Home Assistant.

### TVs and speakers without Home Assistant

Under *Settings → Devices*, **Search the home network** finds LG webOS, Samsung and Android TV / Google TV sets, Chromecast and Google speakers, Sonos and AirPlay speakers (HomePod, Apple TV, AirPlay 2 speakers); a TV can also be added by its address. Approve the connection on the TV (LG, Samsung) or enter the code it shows (Android TV); an Apple TV may need *Pair with PIN*. Added TVs are then chosen as screens and speakers for sounds, as in Home Assistant – with the same libraries Home Assistant uses, and AirPlay 1 and 2 through Music Assistant's [cliairplay](https://github.com/music-assistant/airplay-cli) (GPL-3.0, built by them for 64-bit ARM and x86-64; downloaded and checked by the install script). Fill in a TV's MAC address if it doesn't wake by itself.

**Remote access:** *Settings → Remote access (Tailscale)* installs Tailscale and connects the computer to your own Tailscale network (log in with the link or QR code shown). Nothing is opened to the internet. Raspberry Pi screens work over SSH as in Home Assistant.

### Calendars without Home Assistant

Under *Settings → Calendars*, add **Google** or **CalDAV** (iCloud, Fastmail, Nextcloud and other CalDAV servers). Ticked calendars show in the calendar tab and can be chosen to control the screens, as in Home Assistant; events can be added and deleted from the panel.

- **CalDAV:** choose the service, enter the user name and password, and Bildschema finds the calendars. iCloud needs an *app-specific password* (account.apple.com → Sign-In and Security); Fastmail an app password with CalDAV access.
- **Google** needs a Google Cloud project of your own (as in Home Assistant):
  1. In [Google Cloud Console](https://console.cloud.google.com/), create a project and turn on the **Google Calendar API** (APIs & Services → Library).
  2. Under *Google Auth Platform*, fill in the app name (e.g. Bildschema) and your e-mail; under *Audience* choose **External** and then **Publish app** (otherwise the sign-in expires after 7 days; no review is needed for your own use).
  3. Under *Clients*, create a client of the type **TVs and Limited Input devices** and copy its Client ID and Client secret.
  4. In Bildschema: *+ Google*, paste them, *Continue* – then open the address shown on your phone or computer, enter the code and approve. Google may warn that the app isn't verified: choose *Advanced → Go to …* (it is your own project). Backups move between Home Assistant and the standalone version. The program is in `/opt/bildschema`, the data in `/var/lib/bildschema`, and the service `bildschema` runs as its own user (not root), which may only change the time zone and keyboard layout as root.

## Services

- `bildschema.start_routine` – shows a routine right away, starting now (`routine: Morning routine`).
- `bildschema.stop_routine` – cancels a routine started by hand.
- `bildschema.check_item` – ticks off an item in a checklist (`board: When we get home`, `item: Hang up your coat`, `done: true`).
- `bildschema.reset_checklist` – unticks every item.
- `bildschema.add_points` – gives points in a high score list (`board: Reading`, `name: Elsa`, `points: 10`; negative takes away). `bildschema.set_score` sets the score.
- `bildschema.show_board` – shows a board now (`board: Reading`, `place: Kitchen TV` or an address such as `http:full`). `bildschema.stop_board` stops showing it (`place: Kitchen TV`).
- `bildschema.screen_on` / `bildschema.screen_off` – turns a screen on with the page, or puts it back (`screen: Kitchen TV`).

## Good to know

- The port (default 8124) must be reachable from the display. Use the HA computer's address on the local network.
- Plain HTTP (8124) and HTTPS (8125) can be turned on separately under *Settings → Web server*.
- Pictures are shrunk to at most 1024 px on upload and kept in `config/bildschema_images/`.

[SERVAND.se](https://servand.se) · License: Apache 2.0
