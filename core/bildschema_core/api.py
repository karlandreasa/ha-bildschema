"""The panel's commands (the same names in Home Assistant's websocket and the standalone program's).

Each command: a name ("bildschema/…"), a voluptuous schema for its fields, whether only administrators may use
it, and a handler `async (p, caller, msg) -> result`. A result of None means "the whole panel data" (`payload`).
User-facing problems are raised with `errors.error(text)`.
"""

from __future__ import annotations

import base64
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import timedelta
import secrets
import time
from typing import Any

import voluptuous as vol

from . import backup, control
from .const import BOARD_TYPES, CUES, SCREEN_TYPES, THEMES, VERSION, VIEWS
from .errors import BildschemaError, error
from .i18n import tr
from .platform import Platform

# Addresses served by the platform's web server (Home Assistant's: signed links for the panel).
IMAGE_API = "/api/bildschema/image"
STILL_API = "/api/bildschema/still"
PHOTO_API = "/api/bildschema/photo"
SOUND_API = "/api/bildschema/sound"

HM = vol.Match(r"^\d{1,2}:\d{2}$")
# How much of the screen something uses: width and height in percent (100 = all, as before 0.0.111).
SCALE = vol.Any(None, vol.Schema({vol.Required("w"): vol.All(vol.Coerce(int), vol.Range(min=30, max=100)),
                                  vol.Required("h"): vol.All(vol.Coerce(int), vol.Range(min=30, max=100))}))
# The clock and the routine's name with a routine or board (None = as the default under Appearance / the board
# kind's own): shown, where, how large, and on top of what is shown ("overlay") or in a band of its own ("room").
CLOCK_PART = vol.Schema({
    vol.Optional("on", default=True): bool,
    vol.Optional("pos", default="tc"): vol.In(["tc", "tl", "tr", "bl", "br"]),
    vol.Optional("size", default=100): vol.All(vol.Coerce(int), vol.Range(min=50, max=200)),
    vol.Optional("mode", default="room"): vol.In(["room", "overlay"]),
})
CLOCK_VIEW = vol.Any(None, vol.Schema({vol.Optional("clock"): CLOCK_PART, vol.Optional("title"): CLOCK_PART}))
CUE = vol.Schema(
    {
        vol.Optional("mode", default="off"): vol.In(["off", "sound", "tts", "inherit"]),
        vol.Optional("sound"): vol.Any(None, str),
        vol.Optional("text", default=""): vol.All(str, vol.Length(max=300)),
        vol.Optional("seconds"): vol.All(vol.Coerce(int), vol.Range(min=1, max=3600)),
    }
)
# Sounds of an untimed routine or a board: "start" (starts / starts being shown), "done" (all ticked off / Full pott!),
# "row" (homework: a subject full) – played on the speakers and/or the display page, like a routine's.
BOARD_SOUND = vol.Schema(
    {
        vol.Optional("players", default=[]): [str],
        vol.Optional("browser", default=False): bool,
        vol.Optional("volume"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100))),
        vol.Optional("cues", default={}): {vol.In(["start", "done", "row"]): CUE},
    }
)
BOARD = vol.Schema(
    {
        vol.Optional("id"): vol.Any(None, str),
        vol.Required("type"): vol.In(BOARD_TYPES),
        vol.Optional("title", default=""): vol.All(str, vol.Length(max=120)),
        # high score
        vol.Optional("unit"): vol.All(str, vol.Length(max=30)),
        vol.Optional("order"): vol.In(["desc", "asc"]),
        vol.Optional("sep"): vol.In([".", ",", " ", "\u202f", ""]),
        vol.Optional("top"): vol.All(vol.Coerce(int), vol.Range(min=1, max=50)),
        # high score: name + score; progress: name + parts (+ weekday 0 = Monday and time of the reset, or none)
        vol.Optional("rows"): [vol.Schema({vol.Optional("id"): vol.Any(None, str), vol.Required("name"): vol.All(str, vol.Length(max=60)),
                                            vol.Optional("score", default=0): vol.Coerce(float),
                                            vol.Optional("parts"): vol.All(vol.Coerce(int), vol.Range(min=1, max=50)),
                                            vol.Optional("reset_day"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=0, max=6))),
                                            vol.Optional("reset_time"): HM}, extra=vol.REMOVE_EXTRA)],
        # checklist
        vol.Optional("items"): [vol.Schema({vol.Optional("id"): vol.Any(None, str), vol.Required("text"): vol.All(str, vol.Length(max=200)),
                                             vol.Optional("image"): vol.Any(None, str)}, extra=vol.REMOVE_EXTRA)],
        vol.Optional("reset"): vol.In(["daily", "manual"]),
        vol.Optional("reset_time"): HM,
        # photo frame
        vol.Optional("images"): [str],
        vol.Optional("folder"): vol.Any(None, vol.All(str, vol.Length(max=400))),
        vol.Optional("subfolders"): bool,
        vol.Optional("seconds"): vol.All(vol.Coerce(int), vol.Range(min=4, max=3600)),
        vol.Optional("kenburns"): bool,
        vol.Optional("shuffle"): bool,
        # web page
        vol.Optional("url"): vol.Any(None, vol.All(str, vol.Length(max=2000))),
        vol.Optional("zoom"): vol.All(vol.Coerce(int), vol.Range(min=25, max=400)),
        vol.Optional("reload"): vol.All(vol.Coerce(int), vol.Range(min=0, max=1440)),
        vol.Optional("clock"): bool,  # web page before 0.0.160: the clock in the corner (now clock_view)
        vol.Optional("clock_view"): CLOCK_VIEW,
        vol.Optional("touch"): bool,  # checklists: tick off on a touch screen (on unless turned off)
        vol.Optional("sound"): vol.Any(None, BOARD_SOUND),
        # split: what is shown on the left (above) and the right (below): "r:<routine/agenda id>" or "b:<board id>"
        vol.Optional("left"): vol.Any(None, vol.All(str, vol.Length(max=80))),
        vol.Optional("right"): vol.Any(None, vol.All(str, vol.Length(max=80))),
        vol.Optional("ratio"): vol.In([30, 40, 50, 60, 70]),
        vol.Optional("scale"): SCALE,  # on its own
        vol.Optional("scale_split"): SCALE,  # as half of a split screen
        vol.Optional("left_scale"): SCALE,  # split: the sides (None = the thing's own "in a split screen")
        vol.Optional("right_scale"): SCALE,
        vol.Optional("remote_users"): [vol.All(str, vol.Length(max=80))],  # checklists, progress
        # Shown while a calendar event with its name is on, on these screens (None = every screen), like a routine.
        vol.Optional("screens"): vol.Any(None, [str]),
        # aquarium (the fish and the layout are the server's: board_aquarium)
        vol.Optional("feed"): vol.All(vol.Coerce(int), vol.Range(min=0, max=240)),
        vol.Optional("chase"): vol.In(["off", "some", "often"]),
        vol.Optional("pump"): vol.In(["left", "right", "off"]),
        vol.Optional("pump_text"): vol.In(["none", "date", "clock", "custom"]),
        vol.Optional("pump_label"): vol.All(str, vol.Length(max=6)),
        vol.Optional("cap"): bool, vol.Optional("shoe"): bool, vol.Optional("castle"): bool, vol.Optional("xmas"): bool, vol.Optional("bun"): bool, vol.Optional("diver"): bool, vol.Optional("santa_hat"): bool, vol.Optional("corals"): bool, vol.Optional("stones"): bool,
        vol.Optional("plants"): vol.In(["few", "normal", "many"]),
        vol.Optional("water"): vol.All(vol.Coerce(int), vol.Range(min=0, max=359)),
        vol.Optional("lamp"): bool,
        vol.Optional("grow_weeks"): vol.All(vol.Coerce(int), vol.Range(min=0, max=12)),
        vol.Optional("max_visible"): vol.All(vol.Coerce(int), vol.Range(min=1, max=40)),
        vol.Optional("max_fish"): vol.All(vol.Coerce(int), vol.Range(min=1, max=200)),
        vol.Optional("quality"): vol.In(["auto", "low", "high"]),
        vol.Optional("eel_speed"): vol.In(["slow", "normal", "fast"]),
        vol.Optional("catfish_speed"): vol.In(["slow", "normal", "fast"]),
        vol.Optional("algae"): vol.In(["off", "little", "normal", "much"]),
    },
    extra=vol.REMOVE_EXTRA,
)
NIGHT = vol.Schema({vol.Optional("enabled", default=False): bool, vol.Optional("from", default="22:00"): HM, vol.Optional("to", default="06:00"): HM})

STEP_SOUND = vol.Schema(
    {
        vol.Optional("own_targets", default=False): bool,
        vol.Optional("players", default=[]): [str],
        vol.Optional("browser", default=False): bool,
        vol.Optional("volume"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100))),
        vol.Optional("cues", default={}): {vol.In(["start", "warn", "stop"]): CUE},
    }
)
VIEW = vol.Schema(
    {
        vol.Optional("fit", default="contain"): vol.In(["contain", "cover"]),
        vol.Optional("x", default=50): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
        vol.Optional("y", default=50): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
        # (below 1: smaller than the whole picture – the glass fills round it)
        vol.Optional("zoom", default=1): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=4)),
        vol.Optional("lock_x", default=False): bool,  # (no longer used: shift/ctrl while dragging)
    }
)
LIGHT_FIELDS = {
    vol.Optional("on", default=False): bool,
    vol.Optional("lights", default=[]): [vol.All(str, vol.Match(r"^light\.[a-z0-9_]+$"))],
    vol.Optional("duration", default=30): vol.All(vol.Coerce(float), vol.Range(min=0, max=180)),
    vol.Optional("offset", default=0): vol.All(vol.Coerce(float), vol.Range(min=-120, max=120)),
    vol.Optional("bri_from", default=0): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
    vol.Optional("bri_to", default=100): vol.All(vol.Coerce(float), vol.Range(min=1, max=100)),
    vol.Optional("k_from"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1000, max=10000))),
    vol.Optional("k_to", default=3000): vol.All(vol.Coerce(int), vol.Range(min=1000, max=10000)),
    vol.Optional("color", default=True): bool,
    vol.Optional("fade", default=2): vol.All(vol.Coerce(float), vol.Range(min=0, max=60)),
}
LIGHT = vol.Schema(LIGHT_FIELDS, extra=vol.REMOVE_EXTRA)
DIM = vol.Schema(
    {
        vol.Optional("on", default=False): bool,
        vol.Optional("lights", default=[]): [vol.All(str, vol.Match(r"^light\.[a-z0-9_]+$"))],
        vol.Optional("step"): vol.Any(None, str),
        vol.Optional("when", default="start"): vol.In(["start", "end"]),  # when the step begins or ends
        vol.Optional("bri", default=30): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
        vol.Optional("minutes", default=1): vol.All(vol.Coerce(float), vol.Range(min=0, max=60)),
    },
    extra=vol.REMOVE_EXTRA,
)
# The routine's "Light": wake-up light before it starts (+ turn off afterwards, if chosen) and a dimming at a step.
ROUTINE_LIGHT = vol.Schema({**LIGHT_FIELDS, vol.Optional("off", default=False): bool, vol.Optional("dim"): vol.Any(None, DIM)},
                           extra=vol.REMOVE_EXTRA)
STEP = vol.Schema(
    {
        vol.Optional("id"): vol.Any(None, str),
        vol.Optional("title", default=""): vol.All(str, vol.Length(max=120)),
        vol.Required("minutes"): vol.All(vol.Coerce(float), vol.Range(min=0, max=24 * 60)),
        vol.Optional("image"): vol.Any(None, str),
        vol.Optional("sound"): vol.Any(None, STEP_SOUND),
        vol.Optional("view"): vol.Any(None, {vol.Optional("row"): VIEW, vol.Optional("big"): VIEW}),
        vol.Optional("still"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=0))),
        vol.Optional("light"): vol.Any(None, LIGHT),
    }
)
SOUND = vol.Schema(
    {
        vol.Optional("players", default=[]): [str],
        vol.Optional("browser", default=False): bool,
        vol.Optional("volume"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100))),
        vol.Optional("cues", default={}): {vol.In(CUES): CUE},
    }
)
ROUTINE = vol.Schema(
    {
        vol.Optional("id"): vol.Any(None, str),
        vol.Required("name"): vol.All(str, vol.Length(min=1, max=120)),
        vol.Optional("steps", default=[]): [STEP],
        vol.Optional("sound"): vol.Any(None, SOUND),
        vol.Optional("screens"): vol.Any(None, [str]),
        # Shown on a screen this many minutes before it starts (screen id -> minutes); not listed = not before.
        vol.Optional("show_before"): vol.Any(None, {str: vol.All(vol.Coerce(float), vol.Range(min=0.5, max=120))}),
        vol.Optional("light"): vol.Any(None, ROUTINE_LIGHT),
        vol.Optional("agenda", default=False): bool,
        vol.Optional("display"): vol.Any(None, "both", "list", "now"),  # the display page: both parts / all steps / current step
        vol.Optional("touch"): bool,  # agendas: tick off by tapping the display (off unless chosen)
        vol.Optional("scale"): SCALE,  # how much of the screen it uses, on its own
        vol.Optional("scale_split"): SCALE,  # … and as half of a split screen
        vol.Optional("clock_view"): CLOCK_VIEW,
        # agendas: the accounts that may tick off from the remote control
        vol.Optional("remote_users"): [vol.All(str, vol.Length(max=80))],
    }
)
SOUND_DELAY = vol.All(vol.Coerce(int), vol.Range(min=0, max=5000))
SCREEN = vol.Schema(
    {
        vol.Required("id"): str,
        vol.Optional("name", default=""): str,
        vol.Required("type"): vol.In(SCREEN_TYPES),
        vol.Optional("enabled", default=True): bool,
        # The page's addresses besides the whole page (only the timeline / only the current step).
        vol.Optional("views", default=[]): [vol.In(VIEWS)],
        vol.Optional("no_clock"): [vol.In(("full",) + tuple(VIEWS))],  # addresses of the screen without the clock
        vol.Optional("clear"): bool,  # no background (for showing inside other pages)
        # The board shown when nothing else is (None = none) – a screen that can be turned on is kept on for it.
        vol.Optional("board"): vol.Any(None, str),
        vol.Optional("board_night"): bool,  # … also at night
        vol.Optional("legacy"): vol.Any(None, vol.In(["http", "https"])),  # the full-screen page's old address is this screen
        vol.Optional("minutes_before", default=2): vol.All(vol.Coerce(float), vol.Range(min=0, max=120)),
        vol.Optional("turn_off", default=False): bool,
        vol.Optional("theme"): vol.Any(None, vol.In(THEMES)),  # None = the one under Appearance
        vol.Optional("sound_delay"): SOUND_DELAY,  # how late the page's browser plays a sound (ms; sound sync)
        vol.Optional("split"): bool,  # split the screen when two things are to be shown at once (on unless off)
        vol.Optional("entity", default=""): vol.Any(None, str),
        vol.Optional("mac", default=""): vol.Any(None, str),
        vol.Optional("off_source"): vol.Any(None, str),
        vol.Optional("press_ok", default=True): bool,
        # Volume during the routine, 0–100 (None = leave as it is); put back afterwards.
        vol.Optional("volume"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100))),
        vol.Optional("host", default=""): str,
        vol.Optional("port", default=22): vol.All(vol.Coerce(int), vol.Range(min=1, max=65535)),
        vol.Optional("username", default=""): str,
        vol.Optional("auth", default="key"): vol.In(["key", "password"]),
        vol.Optional("password", default=""): str,
        vol.Optional("cec", default=False): bool,
        vol.Optional("screen_power", default=True): bool,
    }
)
SETTINGS = vol.Schema(
    {
        vol.Optional("calendar"): vol.Any(None, str),
        vol.Optional("tts_engine"): vol.Any(None, str),
        vol.Optional("screens"): [SCREEN],
        vol.Optional("default_screens"): vol.Any(None, [str]),
        vol.Optional("idle_black"): bool,
        vol.Optional("sound_delays"): {str: SOUND_DELAY},  # sound sync: how late each speaker is (ms)
        vol.Optional("port"): vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
        vol.Optional("http"): bool,
        vol.Optional("https"): bool,
        vol.Optional("https_port"): vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
        vol.Optional("cert_file"): str,
        vol.Optional("key_file"): str,
        vol.Optional("require_key"): bool,
        vol.Optional("theme"): vol.In(THEMES),
        vol.Optional("show_seconds"): bool,
        # The remote control: the boards (checklists, homework) that are always there ("b:<id>") – otherwise only
        # what is shown right now. (remote_screens: before 0.0.168, ignored.)
        vol.Optional("remote_screens"): vol.Any(None, [str]),
        vol.Optional("remote_pinned"): vol.Any(None, [str]),
        vol.Optional("remote_admins"): vol.Any(None, [str]),  # HA: users/accounts with the remote control's menu
        vol.Optional("remote_tap_play"): bool,  # the remote control's sounds play when tapped
        vol.Optional("text_size"): vol.All(vol.Coerce(int), vol.Range(min=1, max=4)),
        vol.Optional("text_size_embedded"): vol.All(vol.Coerce(int), vol.Range(min=1, max=4)),
        # Per kind (routine, agenda, highscore, checklist, progress): [on screens, embedded]; missing = as above
        # for routines/agendas, normal for boards.
        vol.Optional("text_sizes"): {vol.In(["routine", "agenda", "highscore", "checklist", "progress"]):
                                     [vol.All(vol.Coerce(int), vol.Range(min=1, max=4))]},
        vol.Optional("show_total"): bool,
        vol.Optional("dim_done"): bool,
        vol.Optional("animate_row"): bool,
        vol.Optional("blur_bg"): bool,
        vol.Optional("clock_view"): CLOCK_VIEW,  # the default for routines and boards
        vol.Optional("linger_minutes"): vol.All(vol.Coerce(float), vol.Range(min=0, max=24 * 60)),
    }
)


def showing_of(p):
    """What every screen shows (`showing.of`; imported here when needed – showing imports this module's neighbours)."""
    from .showing import of  # noqa: PLC0415
    return of(p)


@dataclass
class Caller:
    """Who sends a command: an administrator or not, their login (token), and how to make a signed link
    to one of the addresses above that their browser may open."""

    admin: bool
    token: str | None
    sign: Callable[[str, timedelta], str]
    # Who it is, for the remote control's per-account choice: a Bildschema account's id, or "ha:<id>" in HA.
    user: str | None = None
    # The remote control's menu (show / close / sounds) without being an administrator (set by `run`).
    remote_admin: bool = False


# Commands of the remote control's menu: administrators, and accounts chosen as "remote control admin" (in HA).
REMOTE_ADMIN = {"bildschema/remote_show", "bildschema/remote_screen_on", "bildschema/remote_close_all", "bildschema/remote_sound", "bildschema/remote_record"}


def remote_ok(caller: Caller, item: dict[str, Any] | None) -> bool:
    """May this caller tick off / fill in this agenda or board from the remote control? Administrators always;
    others if their account is chosen."""
    if item is None:
        return False
    return caller.admin or caller.remote_admin or (caller.user is not None and caller.user in (item.get("remote_users") or []))


@dataclass
class Command:
    type: str
    schema: dict
    handler: Callable[[Platform, Caller, dict[str, Any]], Awaitable[Any]]
    admin: bool = True


COMMANDS: dict[str, Command] = {}


def command(type_: str, schema: dict | None = None, admin: bool = True):
    def register(func):
        COMMANDS[type_] = Command(type_, schema or {}, func, admin)
        return func

    return register


def _mgr(p: Platform):
    return p.objects["manager"]


def _boards(p: Platform):
    return p.objects["boards"]


def validate(msg: dict[str, Any]) -> dict[str, Any]:
    """Checks a command's fields against its schema (Home Assistant's websocket does this itself)."""
    cmd = COMMANDS[msg["type"]]
    return vol.Schema({vol.Required("type"): str, **cmd.schema}, extra=vol.REMOVE_EXTRA)(msg)


async def run(p: Platform, caller: Caller, msg: dict[str, Any]) -> Any:
    """Runs a command; returns its result (the panel data when the handler returns None)."""
    cmd = COMMANDS[msg["type"]]
    if not caller.admin and caller.user is not None and caller.user in (_mgr(p).settings.get("remote_admins") or []):
        caller = replace(caller, remote_admin=True)
    if cmd.admin and not caller.admin and not (caller.remote_admin and cmd.type in REMOTE_ADMIN):
        raise error("Admin only")
    result = await cmd.handler(p, caller, msg)
    return payload(p, caller) if result is None else result


def payload(p: Platform, caller: Caller) -> dict[str, Any]:
    mgr = _mgr(p)
    data = mgr.export()
    if boards := p.objects.get("boards"):
        data["boards"] = boards.export()
    for image in data["images"]:
        image["url"] = caller.sign(f"{IMAGE_API}/{image['id']}", timedelta(days=1))
        if int(image.get("frames") or 1) > 1:
            # Moving pictures are shown still in the panel (they move when the pointer is over them).
            image["still_url"] = caller.sign(f"{STILL_API}/{image['id']}/0", timedelta(days=1))
    for sound in data["sounds"]:
        sound["url"] = f"{SOUND_API}/{sound['id']}"
    screens = p.objects["screens"]
    data["screen_status"] = {sid: {**x, "doing": screens.doing(sid)} for sid, x in screens.last.items()}
    for sc in _mgr(p).settings.get("screens") or []:
        if (doing := screens.doing(sc["id"])) and sc["id"] not in data["screen_status"]:
            data["screen_status"][sc["id"]] = {"doing": doing}
    data["screen_seen"] = dict(screens.seen)
    data["ssh_public_key"] = screens.public_key
    data["version"] = VERSION
    # What exists (the panel has only the names): themes, screen types, board types.
    data["lists"] = {"themes": list(THEMES), "screen_types": list(SCREEN_TYPES), "board_types": list(BOARD_TYPES)}
    return data


def _signed_cached(caller: Caller) -> Callable[[str], str]:
    """Signs paths for this caller (the same link for an hour, see `_signed`)."""
    return lambda path: _signed(caller, path)


# ---------------------------------------------------------------- panel data, routines, settings
@command("bildschema/get")
async def get(p, caller, msg):
    return None


@command("bildschema/save_routines", {vol.Required("routines"): [ROUTINE]})
async def save_routines(p, caller, msg):
    await _mgr(p).async_set_routines(msg["routines"])


@command("bildschema/save_settings", {vol.Required("settings"): SETTINGS})
async def save_settings(p, caller, msg):
    mgr = _mgr(p)
    mgr.settings.update(msg["settings"])
    mgr.settings.pop("remote_screens", None)  # (before 0.0.168: the remote control's boards follow their own screens)
    await mgr.async_save()
    await p.objects["server"].async_apply()


ENTITY_ID = vol.All(str, vol.Match(r"^(calendar|media_player|light|tts)\.[a-z0-9_]+$"))


def replace_entities(value: Any, mapping: dict[str, str]) -> Any:
    """`value` with the entities in `mapping` swapped (e.g. after a backup from another computer).
    "" removes it: from a list, or the setting is emptied."""
    if isinstance(value, dict):
        return {k: replace_entities(v, mapping) for k, v in value.items()}
    if isinstance(value, list):
        out: list[Any] = []
        for item in value:
            if isinstance(item, str):
                item = mapping.get(item, item)
                if not item or (item in out and item in mapping.values()):
                    continue  # removed, or already in the list (two old speakers became the same one)
            else:
                item = replace_entities(item, mapping)
            out.append(item)
        return out
    if isinstance(value, str) and value in mapping:
        return mapping[value] or None
    return value


@command("bildschema/replace_entities", {vol.Required("map"): {ENTITY_ID: vol.Any("", ENTITY_ID)}})
async def replace_entities_cmd(p, caller, msg):
    mapping = {old: new for old, new in msg["map"].items() if new == "" or old.split(".")[0] == new.split(".")[0]}
    mgr = _mgr(p)
    mgr.settings = replace_entities(mgr.settings, mapping)
    await mgr.async_set_routines(replace_entities(mgr.routines, mapping))
    await p.objects["server"].async_apply()


@command("bildschema/new_key")
async def new_key(p, caller, msg):
    mgr = _mgr(p)
    mgr.settings["key"] = secrets.token_urlsafe(12)
    await mgr.async_save()


@command("bildschema/upload_image", {vol.Optional("name", default=""): str, vol.Required("data"): str})
async def upload_image(p, caller, msg):
    image = await _mgr(p).async_add_image(msg["name"], msg["data"])
    return {"image": image, **payload(p, caller)}


@command("bildschema/delete_image", {vol.Required("image_id"): str})
async def delete_image(p, caller, msg):
    await _mgr(p).async_delete_image(msg["image_id"])


REF = vol.All(str, vol.Match(r"^[rb]:"))  # "r:<routine id>" / "b:<board id>" ("r:" / "b:" = any)


@command("bildschema/show", {vol.Required("ref"): REF, vol.Optional("screens"): vol.Any(None, [str])})
async def show(p, caller, msg):
    """Show a routine or board now: on its own screens, or on the screens given (see control.async_show)."""
    await control.async_show(p, msg["ref"], msg.get("screens"))


@command("bildschema/stop", {vol.Optional("ref"): vol.Any(None, REF), vol.Optional("screens"): vol.Any(None, [str])})
async def stop(p, caller, msg):
    """Stop showing a routine or board (this time), or everything (see control.async_stop)."""
    await control.async_stop(p, msg.get("ref"), msg.get("screens"))


@command("bildschema/delete_sound", {vol.Required("sound_id"): str})
async def delete_sound(p, caller, msg):
    await _mgr(p).async_delete_sound(msg["sound_id"])


@command("bildschema/sound_sync_test", {
    vol.Required("players"): [str],
    vol.Optional("delays", default={}): {str: SOUND_DELAY},
    vol.Optional("screens", default={}): {str: SOUND_DELAY},
})
async def sound_sync_test(p, caller, msg):
    """Settings → Sound sync: a tick everywhere at once with the delays being tried."""
    try:
        await p.objects["sounds"].async_sync_test(msg["players"], msg["delays"], msg["screens"])
    except BildschemaError:
        raise
    except Exception as err:  # noqa: BLE001
        raise error(str(err)) from err
    return {"ok": True}


@command("bildschema/test_sound", {
    vol.Required("players"): [str],
    vol.Required("cue"): CUE,
    vol.Optional("volume"): vol.Any(None, vol.Coerce(float)),
    vol.Optional("routine", default=""): str,
})
async def test_sound(p, caller, msg):
    try:
        await p.objects["sounds"].async_test(msg["players"], msg["cue"], msg.get("volume"), msg["routine"])
    except BildschemaError:
        raise
    except Exception as err:  # noqa: BLE001 – e.g. a speaker that refuses the URL
        raise error(str(err)) from err
    return {"ok": True}


@command("bildschema/light_test", {vol.Required("light"): LIGHT})
async def light_test(p, caller, msg):
    """The whole wake-up light in 30 seconds, then the lamps go back as they were (runs on by itself)."""
    p.create_task(p.objects["wakelight"].async_test(msg["light"]))
    return {"ok": True}


@command("bildschema/test_screen", {vol.Required("screen"): SCREEN, vol.Required("action"): vol.In(["on", "off", "test"])})
async def test_screen(p, caller, msg):
    try:
        text = await p.objects["screens"].async_do(msg["screen"], msg["action"])
    except BildschemaError:
        raise
    except Exception as err:  # noqa: BLE001 – shown in the panel
        raise error(str(err)) from err
    return {"text": text}


@command("bildschema/import_media", {vol.Required("media_content_id"): str, vol.Optional("name", default=""): str})
async def import_media(p, caller, msg):
    image = await _mgr(p).async_import_media(msg["media_content_id"], msg["name"], caller.token)
    return {"image": image, **payload(p, caller)}


GLASS_PARAMS = vol.Schema({vol.Required(k): vol.Coerce(float) for k in ("ar", "ex", "ey", "ew", "eh", "x", "y", "z", "b", "w")})


@command("bildschema/glass", {vol.Required("image_id"): str, vol.Optional("frame", default=0): vol.Coerce(int), vol.Required("p"): GLASS_PARAMS})
async def glass(p, caller, msg):
    """The blurred "glass" behind a picture, the same as on the display page (for the panel's previews)."""
    q = {k: float(v) for k, v in GLASS_PARAMS(msg["p"]).items()}
    params = {"ar": min(4.0, max(0.25, q["ar"])), "ex": min(1.5, max(0.0, q["ex"])), "ey": min(1.5, max(0.0, q["ey"])),
              "ew": min(1.5, max(0.01, q["ew"])), "eh": min(1.5, max(0.01, q["eh"])), "x": q["x"], "y": q["y"],
              "z": min(4.0, max(0.5, q["z"])), "b": min(0.5, max(0.0, q["b"])), "w": int(min(240, max(16, q["w"])))}
    data = await _mgr(p).async_glass(msg["image_id"], max(0, int(msg.get("frame") or 0)), params)
    if data is None:
        raise error(tr(p.language, "Bilden finns inte"))
    return {"url": "data:image/png;base64," + base64.b64encode(data).decode()}


@command("bildschema/frame", {vol.Required("image_id"): str, vol.Required("frame"): vol.Coerce(int)})
async def frame(p, caller, msg):
    return {"url": await _mgr(p).async_still_data_url(msg["image_id"], msg["frame"])}


@command("bildschema/preview_state", {
    vol.Optional("screen"): vol.Any(None, str),
    vol.Optional("view"): vol.Any(None, vol.In(VIEWS)),  # one of the screen's other addresses
    vol.Optional("routine"): vol.Any(None, str),  # try a routine (as if started `position` s ago) …
    vol.Optional("position", default=0): vol.Coerce(float),
    vol.Optional("draft"): vol.Any(None, ROUTINE),  # … or the routine as edited in the panel (not saved)
    vol.Optional("step"): vol.Any(None, vol.All(int, vol.Range(min=0, max=500))),  # (untimed: the step shown as current)
    vol.Optional("board"): vol.Any(None, str),  # … or a board – shown here only, the screens don't change
    vol.Optional("board_draft"): vol.Any(None, BOARD),  # (the board as edited in the panel, not saved)
    vol.Optional("board_local"): vol.Any(None, dict),  # (… and its fish, look, trophies: see boards.preview_board)
})
async def preview_state(p, caller, msg):
    """The panel's preview: exactly what the screen's page shows now (asked the same way), or something tried out."""
    signed = _signed_cached(caller)
    if draft := msg.get("draft"):
        draft = {**draft, "id": draft.get("id") or "draft",
                 "steps": [{**s, "id": s.get("id") or f"d{n}"} for n, s in enumerate(draft.get("steps") or [])]}
    preview = ({"routine": (draft or {}).get("id") or msg.get("routine"), "position": msg.get("position") or 0,
                "draft": draft, "step": msg.get("step")} if msg.get("routine") or draft
               else {"board": msg["board"], "board_draft": msg.get("board_draft"), "board_local": msg.get("board_local")} if msg.get("board") else None)
    state = await _preview(p, signed, msg.get("screen"), preview=preview, url_view=msg.get("view"))
    halves = (state.get("split") or {}).get("parts") or next(
        (b.get("parts") for b in (state.get("board") or {}).get("list") or [] if b.get("type") == "split"), None)
    if halves:
        out = [await _preview(p, signed, msg.get("screen"), part=ref) if ref else None for ref in halves]
        if state.get("split"):
            state["split"]["halves"] = out
        else:
            for b in state["board"]["list"]:
                if b.get("type") == "split":
                    b["halves"] = out
    return state


async def _preview(p: Platform, signed, screen: str | None, part: str | None = None, preview=None, url_view=None) -> dict[str, Any]:
    return await showing_of(p).async_state(
        screen, lambda image_id: signed(f"{IMAGE_API}/{image_id}"), lambda board_id, key: signed(f"{PHOTO_API}/{board_id}/{key}"),
        None, lambda image_id, frame: signed(f"{STILL_API}/{image_id}/{frame}"), part=part, preview=preview, url_view=url_view)


@command("bildschema/ssh_key")
async def ssh_key(p, caller, msg):
    try:
        key = await p.objects["screens"].async_public_key()
    except BildschemaError:
        raise
    except Exception as err:  # noqa: BLE001
        raise error(str(err)) from err
    return {"key": key}


# ---------------------------------------------------------------- https (where the platform has it)
def _tls(p: Platform):
    tls = p.objects.get("tls")
    if tls is None:
        raise error("HTTPS setup is not available here")
    return tls


@command("bildschema/tls_status")
async def tls_status(p, caller, msg):
    return await _tls(p).async_status()


@command("bildschema/tls_setup", {vol.Required("name"): str, vol.Required("token"): str, vol.Optional("replace", default=False): bool})
async def tls_setup(p, caller, msg):
    tls = _tls(p)
    tls.async_start_setup(msg["name"], msg["token"], msg["replace"])
    return await tls.async_status()


# ---------------------------------------------------------------- boards
@command("bildschema/save_boards", {vol.Optional("boards"): vol.Any(None, [BOARD]), vol.Required("night"): NIGHT})
async def save_boards(p, caller, msg):
    """The boards and the night; without boards only the night (saved with the settings)."""
    b = _boards(p)
    if msg.get("boards") is None:
        b.night = msg["night"]
        await b.async_save()
    else:
        await b.async_set(msg["boards"], msg["night"])
    return b.export()


@command("bildschema/board_check", {vol.Required("board"): str, vol.Required("item"): str, vol.Optional("done"): vol.Any(None, bool)})
async def board_check(p, caller, msg):
    await _boards(p).async_check(msg["board"], msg["item"], msg.get("done"))
    return _boards(p).export()


@command("bildschema/board_reset", {vol.Required("board"): str})
async def board_reset(p, caller, msg):
    await _boards(p).async_reset(msg["board"])
    return _boards(p).export()


@command("bildschema/board_progress", {vol.Required("board"): str, vol.Optional("row"): str,
                                       vol.Required("action"): vol.In(["reset", "trophy_add", "trophy_remove", "pot_add", "pot_remove"])})
async def board_progress(p, caller, msg):
    """A progress row: empty it by hand, or add/remove a trophy; or the board's "Full pott!"."""
    b = _boards(p)
    if msg["action"] in ("pot_add", "pot_remove"):
        await b.async_pot(msg["board"], 1 if msg["action"] == "pot_add" else -1)
    elif msg["action"] == "reset":
        await b.async_progress_reset(msg["board"], msg.get("row", ""))
    else:
        await b.async_trophies(msg["board"], msg.get("row", ""), 1 if msg["action"] == "trophy_add" else -1)
    return b.export()


FISH = vol.Schema({
    vol.Optional("id"): str,
    vol.Optional("kind"): vol.Any(None, vol.In(["tetra", "angel", "guppy", "discus", "sword", "eel", "catfish", "crayfish"])),
    vol.Optional("pattern"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=0, max=7))),
    vol.Optional("c1"): vol.Any(None, str), vol.Optional("c2"): vol.Any(None, str), vol.Optional("c3"): vol.Any(None, str),
    vol.Optional("name"): vol.Any(None, vol.All(str, vol.Length(max=40))),
    vol.Optional("size"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0.6, max=1.4))),
    vol.Optional("count"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1, max=30))),
    vol.Optional("keep"): vol.Any(None, bool),  # never into the freezer by itself
}, extra=vol.REMOVE_EXTRA)


@command("bildschema/board_aquarium", {vol.Required("board"): str, vol.Required("action"): vol.In(["add", "update", "remove", "new_tank", "move", "freeze", "revive"]),
                                       vol.Optional("fish"): vol.Any(None, FISH), vol.Optional("item"): vol.Any(None, vol.In(["castle", "cap", "shoe", "bun"]))})
async def board_aquarium(p, caller, msg):
    """The aquarium: add a fish (random looks for what is not given), change or remove one, or a new layout
    (the fish stay). The panel sends these when Save is pressed."""
    b = _boards(p)
    await b.async_aquarium(msg["board"], msg["action"], msg.get("fish"), msg.get("item"))
    return b.export()


@command("bildschema/board_aquarium_restore", {vol.Required("board"): str, vol.Required("data"): dict})
async def board_aquarium_restore(p, caller, msg):
    """An aquarium from a file (fish, look, plants' age); the panel sends it when Save is pressed."""
    b = _boards(p)
    await b.async_aquarium_restore(msg["board"], msg["data"])
    return b.export()


@command("bildschema/fish_proposal", {vol.Optional("taken", default=list): [dict], vol.Optional("tank", default=False): bool})
async def fish_proposal(p, caller, msg):
    """A new fish with random looks for the panel – or a new tank's fish (`tank`). Nothing is saved: they are added
    with board_aquarium on Save."""
    from . import aquarium  # noqa: PLC0415
    if msg.get("tank"):
        return {"school": aquarium.default_fish()}
    return {"fish": aquarium.new_fish(None, taken=msg.get("taken") or [])}


@command("bildschema/media_folders")
async def media_folders(p, caller, msg):
    return {"folders": await _boards(p).async_media_folders()}


@command("bildschema/boards")
async def boards_get(p, caller, msg):
    return _boards(p).export()


# ---------------------------------------------------------------- backup
@command("bildschema/backup_info")
async def backup_info(p, caller, msg):
    """Whether the last restore can be undone (and when the copy was made)."""
    return {"undo": await backup.async_undo_info(p)}


@command("bildschema/backup_undo")
async def backup_undo(p, caller, msg):
    await backup.async_undo(p)
    return {"ok": True}


# ---------------------------------------------------------------- agendas (open to every user)
_SIGNED: dict[tuple[str | None, str], tuple[str, float]] = {}


def _signed(caller: Caller, path: str) -> str:
    """A signed link (2 h) that stays the same for an hour: the remote control and the panel ask every few
    seconds, and a new link each time made the pictures load again (flicker)."""
    now = time.time()
    key = (caller.token, path)
    hit = _SIGNED.get(key)
    if hit and now - hit[1] < 3600:
        return hit[0]
    if len(_SIGNED) > 2000:
        for k in [k for k, v in _SIGNED.items() if now - v[1] >= 3600]:
            del _SIGNED[k]
    url = caller.sign(path, timedelta(hours=2))
    _SIGNED[key] = (url, now)
    return url


async def _agenda_list(p: Platform, caller: Caller) -> list[dict[str, Any]]:
    mgr = _mgr(p)
    out = []
    for inst in await mgr.async_agendas_now():
        r = inst["routine"]
        if not remote_ok(caller, r):
            continue
        steps = []
        for st in r.get("steps", []):
            img = st.get("image") if st.get("image") and mgr.image_path(st["image"]) else None
            url = None
            if img:
                path = f"{STILL_API}/{img}/{int(st.get('still') or 0)}" if mgr.frames(img) > 1 else f"{IMAGE_API}/{img}"
                url = _signed(caller, path)
            steps.append({"id": st.get("id"), "title": st.get("title", ""), "image": url, "done": st.get("id") in inst["done"]})
        out.append({"key": inst["key"], "id": r["id"], "name": r.get("name", ""), "start": inst["start"].isoformat(),
                    "end": None if inst["manual"] else inst["end"].isoformat(), "manual": inst["manual"], "steps": steps})
    return out


@command("bildschema/agenda", admin=False)
async def agenda(p, caller, msg):
    """The agendas on the screens now, with what has been ticked off."""
    return {"agendas": await _agenda_list(p, caller)}


@command("bildschema/agenda_check", {vol.Required("key"): str, vol.Required("step"): str, vol.Required("done"): bool}, admin=False)
async def agenda_check(p, caller, msg):
    if not remote_ok(caller, _mgr(p).routine(msg["key"].split("|", 1)[0])):
        raise error(tr(p.language, "Inte tillåtet"))
    await _mgr(p).async_agenda_check(msg["key"], msg["step"], msg["done"])
    return {"agendas": await _agenda_list(p, caller)}


@command("bildschema/agenda_close", {vol.Required("key"): str}, admin=False)
async def agenda_close(p, caller, msg):
    if not remote_ok(caller, _mgr(p).routine(msg["key"].split("|", 1)[0])):
        raise error(tr(p.language, "Inte tillåtet"))
    await _mgr(p).async_agenda_close(msg["key"])
    p.create_task(p.objects["screens"].async_after_stop())
    return {"agendas": await _agenda_list(p, caller)}


# ---------------------------------------------------------------- remote control ("Fjärrkontroll", open to every user)
async def remote_data(p: Platform, caller: Caller) -> dict[str, Any]:
    """What can be ticked off right now: the agendas that are on, and the checklists and homework boards that are
    shown on a screen now or pinned under Settings. Administrators also get everything that can be shown."""
    bm = p.objects.get("boards")
    pinned = {x[2:] for x in (_mgr(p).settings.get("remote_pinned") or []) if x.startswith("b:")}
    near = showing_of(p).shown_ids() | pinned
    checklists = []
    for b in (bm.boards if bm else []):
        if b.get("type") != "checklist" or not remote_ok(caller, b) or b["id"] not in near:
            continue
        mgr = _mgr(p)
        items = [{"id": it["id"], "text": it.get("text", ""), "done": bool(it.get("done")),
                  "image": _signed(caller, f"{IMAGE_API}/{it['image']}") if it.get("image") and mgr.image_path(it["image"]) else None}
                 for it in b.get("items", [])]
        checklists.append({"id": b["id"], "title": b.get("title", ""), "items": items})
    # done = every row full ("Full pott!"): no +/− until there is new homework, only "Undo" for a while (until, ms).
    progress = [{"id": b["id"], "title": b.get("title", ""), "pot": int(b.get("pot") or 0),
                 "done": _boards(p)._all_full(b), "undo": _boards(p).pot_undo_until(b),  # noqa: SLF001
                 "rows": [{"id": r["id"], "name": r.get("name", ""), "parts": max(1, int(r.get("parts") or 1)), "filled": int(r.get("filled") or 0),
                           "trophies": int(r.get("trophies") or 0)} for r in b.get("rows") or []]}
                for b in (p.objects["boards"].boards if p.objects.get("boards") else []) if b.get("type") == "progress" and remote_ok(caller, b) and b["id"] in near]
    out = {"agendas": await _agenda_list(p, caller), "checklists": checklists, "progress": progress, "admin": caller.admin or caller.remote_admin}
    if out["admin"]:
        mgr = _mgr(p)
        screen_entities = {s.get("entity") for s in mgr.settings.get("screens") or [] if s.get("entity")}
        out["menu"] = {
            "routines": [{"ref": f"r:{r['id']}", "name": r.get("name", "")} for r in mgr.routines if not r.get("agenda")],
            "agendas": [{"ref": f"r:{r['id']}", "name": r.get("name", "")} for r in mgr.routines if r.get("agenda")],
            "boards": [{"ref": f"b:{b['id']}", "name": b.get("title") or "", "type": b["type"]} for b in (bm.boards if bm else []) if b["type"] != "split"],
            "splits": [{"ref": f"b:{b['id']}", "name": b.get("title") or "", "type": "split"} for b in (bm.boards if bm else []) if b["type"] == "split"],
            "on": sorted(await _remote_on(p)),
            # Screens that should show something now but are off (someone turned the TV off): turned on again by hand.
            "screens_off": _screens_off(p),
            # Settings → Remote control: a tap on a sound plays it at once (no play button).
            "tap_play": bool(mgr.settings.get("remote_tap_play")),
            # Something on a screen now (a routine or agenda running, a board shown): "Close everything" is offered.
            "busy": bool(mgr.manual or showing_of(p).shown_ids() or await mgr.async_running()),
            # Sound effects to play now, and the TVs/speakers that are on.
            "sounds": [{"id": s["id"], "name": s["name"]} for s in mgr.sound_list()],
            # (never TVs or the screens' own media players: a sound there would take the page out of full screen;
            # "browser" = the display pages, which play it themselves)
            "speakers": sorted(([{"id": x["id"], "name": x["name"]} for x in (getattr(p, "speakers", None) or (lambda: []))()
                                 if x.get("on") and x.get("speaker", True) and x["id"] not in screen_entities]), key=lambda x: x["name"].lower()),
        }
    return out


def _screens_off(p: Platform) -> list[dict[str, str]]:
    from .const import PAGE_TYPES, TV_TYPES  # noqa: PLC0415
    scr, sh = p.objects.get("screens"), showing_of(p)
    if not scr or not sh:
        return []
    power = {x["id"]: x.get("on") for x in (getattr(p, "speakers", None) or (lambda: []))()}
    out = []
    for sc in _mgr(p).settings.get("screens") or []:
        if sc.get("enabled", True) is False or sc.get("type") in PAGE_TYPES or scr.doing(sc["id"]) or not sh.needed(sc, timedelta(0)):
            continue
        off = power.get(sc.get("entity")) is False if sc.get("type") in TV_TYPES else scr.pi_on.get(sc["id"]) is False
        if off:
            out.append({"id": sc["id"], "name": sc.get("name") or sc["id"]})
    return out


@command("bildschema/remote_screen_on", {vol.Required("screen"): str})
async def remote_screen_on(p, caller, msg):
    """The remote control (administrators): turn a screen that was turned off on again, with what it shows now."""
    sc = next((s for s in _mgr(p).settings.get("screens") or [] if s["id"] == msg["screen"]), None)
    if not sc:
        raise error(tr(p.language, "Skärmen finns inte: {name}", name=msg["screen"]))
    p.objects["screens"].request(sc, "on")
    return await remote_data(p, caller)


async def _remote_on(p: Platform) -> set[str]:
    """What the remote control's menu marks as shown now: running routines/agendas (by hand or the calendar) and boards
    shown now."""
    bm, mgr = p.objects.get("boards"), _mgr(p)
    return ({f"r:{m['routine']}" for m in mgr.manual} | {f"r:{i['routine']['id']}" for i in await mgr.async_running()}
            | {f"b:{v}" for v in (bm.overrides.values() if bm else [])})


@command("bildschema/remote_show", {vol.Required("ref"): REF, vol.Optional("close", default=False): bool})
async def remote_show(p, caller, msg):
    """The remote control (administrators): `close` (its ✕) closes what is shown. Anything else is shown – a routine
    or agenda on its screens, a board (also a split screen) on its screens (all if it has none chosen), as the panel's
    "Show now" – and then everything else shown now is closed (also a routine running by the calendar, this time).
    Answers with the remote's data."""
    ref = msg["ref"]
    if msg.get("close") or ref in await _remote_on(p):  # (shown already: tapping it again changes nothing)
        if msg.get("close"):
            await control.async_stop(p, ref)
        return await remote_data(p, caller)
    # The new one first, then the rest closed: a screen the new one is shown on is needed, so it is not put back
    # (turned off) in between.
    before = await _remote_on(p)
    await control.async_show(p, ref, None)
    for old in sorted(before - {ref}):
        await control.async_stop(p, old)
    return await remote_data(p, caller)


@command("bildschema/remote_sound", {vol.Required("sound"): str, vol.Required("players"): [str]})
async def remote_sound(p, caller, msg):
    """The remote control (administrators): play a sound effect now on the chosen TVs/speakers."""
    mgr = _mgr(p)
    if not mgr.sound_path(msg["sound"]):
        raise error(tr(p.language, "Ljudet finns inte"))
    players = [x for x in msg["players"] if x != "browser"]
    if not msg["players"]:
        raise error(tr(p.language, "Välj minst en högtalare"))
    try:
        # ("browser" = the display pages: all that are open, each plays it once)
        await p.objects["sounds"].async_play_now(players, {"mode": "sound", "sound": msg["sound"]}, "browser" in msg["players"])
    except BildschemaError:
        raise
    except Exception as err:  # noqa: BLE001 – e.g. a speaker that refuses the URL
        raise error(str(err)) from err
    return {"ok": True}


MAX_RECORDING_MB = 2.5  # base64 in one message: Home Assistant's websocket takes at most 4 MB


@command("bildschema/remote_record", {
    vol.Required("data"): str,  # the recording, base64
    vol.Optional("ext", default=""): str,
    vol.Optional("name", default=""): str,
    vol.Optional("save", default=False): bool,
    vol.Optional("players", default=list): [str],
})
async def remote_record(p, caller, msg):
    """The remote control (administrators): a recording from the microphone – saved as a sound effect
    (named, or "Recording N") and/or played now on the chosen receivers. Played only: kept an hour, not listed."""
    try:
        raw = base64.b64decode(msg["data"], validate=False)
    except ValueError as err:
        raise error(tr(p.language, "Inspelningen kunde inte läsas")) from err
    if not raw:
        raise error(tr(p.language, "Inspelningen är tom"))
    if len(raw) > MAX_RECORDING_MB * 1048576:
        raise error(tr(p.language, "Inspelningen är för lång (max {mb} MB)", mb=MAX_RECORDING_MB))
    if not msg.get("save") and not msg.get("players"):
        raise error(tr(p.language, "Välj minst en högtalare"))
    mgr = _mgr(p)
    ext = "".join(c for c in (msg.get("ext") or "").lower() if c.isalnum())[:5] or "webm"
    tmp = mgr.sound_dir / f"upload-{secrets.token_hex(6)}.{ext}"
    await p.run(tmp.write_bytes, raw)
    try:
        if msg.get("save"):
            sound = await mgr.async_import_sound(tmp, (msg.get("name") or "").strip() or mgr.recording_name())
            sound_id = sound["id"]
        else:
            sound, sound_id = None, await mgr.async_temp_sound(tmp)
    finally:
        await p.run(lambda: tmp.unlink(missing_ok=True))
    if msg.get("players"):
        await remote_sound(p, caller, {"sound": sound_id, "players": msg["players"]})
    out = await remote_data(p, caller)
    out["recorded"] = sound["id"] if sound else None
    return out


@command("bildschema/remote_close_all")
async def remote_close_all(p, caller, msg):
    """The remote control (administrators): stop everything shown now – routines, agendas, boards."""
    await control.async_stop(p, None)
    return await remote_data(p, caller)


@command("bildschema/remote", admin=False)
async def remote(p, caller, msg):
    return await remote_data(p, caller)


@command("bildschema/remote_progress", {vol.Required("board"): str, vol.Required("row"): str, vol.Required("delta"): vol.In([-1, 1])},
         admin=False)
async def remote_progress(p, caller, msg):
    """One part more or less on a progress row (e.g. a homework subject)."""
    if not remote_ok(caller, next((b for b in _boards(p).boards if b["id"] == msg["board"]), None)):
        raise error(tr(p.language, "Inte tillåtet"))
    await _boards(p).async_progress(msg["board"], msg["row"], msg["delta"])
    return await remote_data(p, caller)


@command("bildschema/remote_progress_undo", {vol.Required("board"): str}, admin=False)
async def remote_progress_undo(p, caller, msg):
    """Undo the part that gave "Full pott!" (for two minutes): its trophy, the "Full pott!" and the new fish."""
    if not remote_ok(caller, next((b for b in _boards(p).boards if b["id"] == msg["board"]), None)):
        raise error(tr(p.language, "Inte tillåtet"))
    await _boards(p).async_progress_undo(msg["board"])
    return await remote_data(p, caller)


@command("bildschema/remote_check", {vol.Required("board"): str, vol.Required("item"): str, vol.Required("done"): bool}, admin=False)
async def remote_check(p, caller, msg):
    """Tick (or untick) an item of a checklist board."""
    if not remote_ok(caller, next((b for b in _boards(p).boards if b["id"] == msg["board"]), None)):
        raise error(tr(p.language, "Inte tillåtet"))
    await _boards(p).async_check(msg["board"], msg["item"], msg["done"])
    return await remote_data(p, caller)


@command("bildschema/remote_accounts")
async def remote_accounts(p, caller, msg):
    return {"accounts": await accounts(p)}


async def accounts(p: Platform) -> list[dict[str, Any]]:
    """Who can be chosen per agenda/board for the remote control: the remote web page's accounts (not
    administrators, who may always) and, in Home Assistant, its users who aren't administrators."""
    users = p.objects.get("users")
    own = [{"id": u["id"], "name": u.get("name") or u.get("username") or "", "kind": "bildschema"}
           for u in (users.export() if users else []) if u.get("role") != "admin"]
    other = getattr(p, "async_other_users", None)
    return own + (await other() if other else [])


# ---------------------------------------------------------------- users of the remote control web page
def _users(p: Platform):
    return p.objects["users"]


@command("bildschema/users")
async def users_list(p, caller, msg):
    return {"users": _users(p).export()}


# Not "id": Home Assistant's websocket uses that for the message number.
@command("bildschema/user_save", {
    vol.Optional("user"): vol.Any(None, str),
    vol.Optional("name", default=""): vol.All(str, vol.Length(max=60)),
    vol.Required("username"): vol.All(str, vol.Length(min=1, max=60)),
    vol.Optional("role", default="user"): vol.In(["admin", "user"]),
    vol.Optional("password", default=""): vol.All(str, vol.Length(max=200)),
})
async def user_save(p, caller, msg):
    await _users(p).async_save_user({**msg, "id": msg.get("user")})
    return {"users": _users(p).export()}


@command("bildschema/user_delete", {vol.Required("user"): str})
async def user_delete(p, caller, msg):
    await _users(p).async_delete_user(msg["user"])
    return {"users": _users(p).export()}
