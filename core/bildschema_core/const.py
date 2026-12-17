"""Constants for the Bildschema integration."""

DOMAIN = "bildschema"
VERSION = "0.0.175"

STORAGE_KEY = f"{DOMAIN}.data"
STORAGE_VERSION = 1

# Uploaded pictures are kept here (relative to the HA config folder).
IMAGE_DIR = "bildschema_images"
MAX_IMAGE_BYTES = 12 * 1024 * 1024
IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}

# Uploaded sounds are kept here (not in /media, so they don't show up among your music); built-in sounds ship in the integration's "sounds" folder.
SOUND_DIR = "bildschema_sounds"
MAX_UPLOAD = 50 * 1024 * 1024  # a sound clip
MAX_IMAGE_UPLOAD = 30 * 1024 * 1024  # a picture (before it is made smaller)
SOUND_MIME = {"mp3": "audio/mpeg", "wav": "audio/wav", "ogg": "audio/ogg", "m4a": "audio/mp4", "aac": "audio/aac", "flac": "audio/flac"}
# id -> (Swedish name, English name, file)
BUILTIN_SOUNDS = {
    "builtin:pling": ("Pling", "Ding", "pling.wav"),
    "builtin:dubbelpling": ("Dubbelpling", "Double ding", "dubbelpling.wav"),
    "builtin:klart": ("Klart-melodi", "Done tune", "klart.wav"),
    "builtin:gong": ("Gonggong", "Gong", "gong.wav"),
    "builtin:tick": ("Klick", "Click", "tick.wav"),
}
# Sound cues of a routine: when each step starts/ends, a warning before a step ends, the routine is done.
CUES = ["start", "warn", "stop", "done"]

# A calendar that fails this long gives a notification in HA (e.g. an expired Google login).
CALENDAR_ALERT_SECONDS = 15 * 60

PANEL_URL_PATH = "bildschema"
PANEL_TITLE = "Bildschema"
PANEL_ICON = "mdi:view-column"
PANEL_COMPONENT = "bildschema-panel"
STATIC_URL = "/bildschema_static"

# The display page runs on its own small web server (no HA login needed).
DEFAULT_PORT = 8124
# HTTPS (for embedding in https pages such as DAKboard) runs on its own port next to plain HTTP.
DEFAULT_HTTPS_PORT = 8125
# Bildschema's own certificate files from the DuckDNS app (kept apart from fullchain.pem/privkey.pem that HA itself may use).
TLS_CERT = "/ssl/bildschema-fullchain.pem"
TLS_KEY = "/ssl/bildschema-privkey.pem"
DUCKDNS_SLUG = "core_duckdns"
DEFAULT_CERT = "/ssl/fullchain.pem"
DEFAULT_KEYFILE = "/ssl/privkey.pem"

# How often calendar events are fetched for the display (seconds).
EVENT_CACHE_SECONDS = 60
# The display looks this far back/ahead in the calendar.
DISPLAY_LOOKBACK_HOURS = 12
DISPLAY_LOOKAHEAD_HOURS = 72

# The lists everything else uses (the panel has the same ids with their names).
TV_TYPES = ("webos", "android", "samsung")  # TVs, reached through their integration / driver
PI_LIKE = ("pi", "local")  # a Raspberry Pi over SSH, or this computer's own HDMI output
PAGE_TYPES = ("web", "https")  # only a page (any browser; over https for other services, e.g. DAKboard)
SCREEN_TYPES = TV_TYPES + PI_LIKE + PAGE_TYPES
BOARD_TYPES = ("highscore", "checklist", "progress", "photos", "web", "split", "aquarium")  # (in the panel's order)
THEMES = ("dark", "light", "rand", "texttv", "win95", "win98", "pastel", "pasteldark")  # the display page's themes
VIEWS = ("timeline", "now")  # a screen's extra addresses besides the whole page: only the timeline / the current step

DEFAULT_SETTINGS = {
    "calendar": None,
    "tts_engine": None,
    "screens": [],
    "default_screens": None,
    "idle_black": True,
    "port": DEFAULT_PORT,
    "http": True,
    "https": False,
    "https_port": DEFAULT_HTTPS_PORT,
    "tls_domain": None,  # e.g. "andreas.duckdns.org" once set up from the panel
    "tls_managed": False,  # Bildschema set up the DuckDNS app and keeps its address up to date
    "cert_file": DEFAULT_CERT,
    "key_file": DEFAULT_KEYFILE,
    "require_key": False,
    "key": "",
    "theme": "dark",
    "show_seconds": True,
    "text_size": 1,  # 1–4: 100/115/130/150 % (text on the display page; pictures keep their size)
    "text_size_embedded": 1,  # the same for pages embedded in e.g. DAKboard
    "show_total": False,
    "dim_done": True,
    "animate_row": True,
    "blur_bg": True,
    "linger_minutes": 10,
}


# Media players that are speakers (as the panel's list of speakers): never TVs – a sound on a TV that shows the page
# would take the browser out of full screen.
SPEAKER_PLATFORMS = {"sonos", "music_assistant", "mass", "cast", "apple_tv", "squeezebox", "snapcast", "dlna_dmr", "linkplay",
                     "bluesound", "heos", "yamaha_musiccast", "bose", "soundtouch", "openhome", "volumio", "mpd", "forked_daapd",
                     "owntone", "frontier_silicon", "russound_rio", "russound_rnet", "nad", "monoprice", "blackbird", "denonavr",
                     "onkyo", "anthemav", "arcam_fmj", "songpal", "browser_mod", "esphome", "slimproto", "sendspin", "airplay",
                     "wiim", "harman_kardon_avr", "marantz", "pioneer", "yamaha", "lyngdorf"}


def is_speaker(platform: str | None, device_class: str | None) -> bool:
    if device_class == "tv":
        return False
    return (platform or "") in SPEAKER_PLATFORMS or device_class in ("speaker", "receiver")
