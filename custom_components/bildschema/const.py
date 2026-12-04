"""Constants for the Bildschema integration."""

DOMAIN = "bildschema"
VERSION = "0.0.25"

STORAGE_KEY = f"{DOMAIN}.data"
STORAGE_VERSION = 1

# Uploaded pictures are kept here (relative to the HA config folder).
IMAGE_DIR = "bildschema_images"
MAX_IMAGE_BYTES = 4 * 1024 * 1024
IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}

# Uploaded sounds are kept here (not in /media, so they don't show up among your music); built-in sounds ship in the integration's "sounds" folder.
SOUND_DIR = "bildschema_sounds"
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
DEFAULT_CERT = "/ssl/fullchain.pem"
DEFAULT_KEYFILE = "/ssl/privkey.pem"

# How often calendar events are fetched for the display (seconds).
EVENT_CACHE_SECONDS = 60
# The display looks this far back/ahead in the calendar.
DISPLAY_LOOKBACK_HOURS = 12
DISPLAY_LOOKAHEAD_HOURS = 72

DEFAULT_SETTINGS = {
    "calendar": None,
    "tts_engine": None,
    "screens": [],
    "default_screens": None,
    "idle_black": True,
    "port": DEFAULT_PORT,
    "https": False,
    "cert_file": DEFAULT_CERT,
    "key_file": DEFAULT_KEYFILE,
    "require_key": False,
    "key": "",
    "theme": "dark",
    "show_seconds": True,
    "show_total": False,
    "dim_done": True,
    "animate_row": True,
    "blur_bg": True,
    "lead_minutes": 15,
    "linger_minutes": 10,
}
