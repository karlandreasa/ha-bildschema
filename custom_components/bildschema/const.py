"""Constants for the Bildschema integration."""

DOMAIN = "bildschema"
VERSION = "0.1.0"

STORAGE_KEY = f"{DOMAIN}.data"
STORAGE_VERSION = 1

# Uploaded pictures are kept here (relative to the HA config folder).
IMAGE_DIR = "bildschema_images"
MAX_IMAGE_BYTES = 4 * 1024 * 1024
IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}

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

SUPPORT_EMAIL = "support@servand.se"

DEFAULT_SETTINGS = {
    "calendar": None,
    "port": DEFAULT_PORT,
    "https": False,
    "cert_file": DEFAULT_CERT,
    "key_file": DEFAULT_KEYFILE,
    "require_key": False,
    "key": "",
    "theme": "dark",
    "show_seconds": True,
    "lead_minutes": 15,
    "linger_minutes": 10,
}
