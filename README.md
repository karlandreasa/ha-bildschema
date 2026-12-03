# Bildschema – routines as a picture timeline for Home Assistant

🇬🇧 English · 🇸🇪 [Svenska](README.sv.md)

Turns the events in a calendar (e.g. Google Calendar) into a picture timeline shown full screen on a tablet, phone or TV.

## How it works

1. **Routines** (the *Visual schedule* tab in the sidebar): make a routine, e.g. *Morning routine*, and add steps with a title, length in minutes and a picture. Pictures are uploaded right in the panel and kept in a picture library.
2. **Calendar**: choose the calendar in control (e.g. Google Calendar, synced through Home Assistant). The tab shows a week calendar where each routine is drawn with **the end time it will actually get**. An event **with the same name as a routine** shows that routine. The routine starts when the event begins, and the steps' lengths decide when it ends. Choose a routine and click in the calendar: you see right away when it ends and can add it once or repeating: every day, every weekday, every week, every other week, every month or custom (every N days/weeks/months, chosen weekdays, an end date or a number of times). Click an event to delete it.
3. **Display**: the full-screen page has its **own small web server** (default `http://<HA address>:8124/`) and needs no Home Assistant login. HTTPS and an access key are optional.

## The full-screen page

- Large digital clock at the top.
- One box per step, its width in proportion to the time (20 min = 4 × the width of 5 min), with a faded picture as background and the total time at the bottom.
- Under each box: the title in bold, a bar filling from left to right, and the time passed. Finished bars stay full, so the row becomes one long time bar.
- At the bottom, centred and larger: the current step with its bar and the time left.
- Before the start the routine is shown with a countdown, after the end with ✓ Done (times set under *Display*). Otherwise the clock and the next routine are shown.
- Everything scales to the window – from a phone in landscape to a 720p/1080p TV. Tap once for full screen.

## Installation

Add the repository `https://github.com/karlandreasa/ha-bildschema` in Home Assistant's marketplace (or copy `custom_components/bildschema` to `config/custom_components/`), restart and add the **Bildschema** integration under *Settings → Devices & services*.

Google Calendar is added with Home Assistant's own *Google Calendar* integration. To add and delete events from the panel it needs read and write access.

## Services

- `bildschema.start_routine` – shows a routine right away, starting now (`routine: Morning routine`).
- `bildschema.stop_routine` – cancels a routine started by hand.

## Good to know

- The port (default 8124) must be reachable from the display. Use the HA computer's address on the local network.
- HTTPS uses `/ssl/fullchain.pem` and `/ssl/privkey.pem` by default.
- Pictures are shrunk to at most 1024 px on upload and kept in `config/bildschema_images/`.

[SERVAND.se](https://servand.se) · License: Apache 2.0
