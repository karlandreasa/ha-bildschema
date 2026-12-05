"""A stand-in platform for testing the core without Home Assistant (in-memory storage, a clock you set)."""

from __future__ import annotations

import asyncio
import datetime as dt
import os
import pathlib
import sys
import tempfile
from zoneinfo import ZoneInfo

CORE = pathlib.Path(__file__).resolve().parents[2] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))
try:
    import voluptuous  # noqa: F401
except ImportError:  # not installed here: a stand-in that only builds schemas
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "_stubs"))

from bildschema_core import clock  # noqa: E402

TZ = ZoneInfo("Europe/Stockholm")
UTC = dt.timezone.utc
NOW = [dt.datetime(2026, 12, 4, 16, 0, tzinfo=TZ)]  # tests change NOW[0]


class FakeDt:
    """The functions of homeassistant.util.dt the core uses."""

    @staticmethod
    def now(tz=None):
        return NOW[0].astimezone(tz or TZ)

    @staticmethod
    def utcnow():
        return NOW[0].astimezone(UTC)

    @staticmethod
    def as_utc(d):
        return d.astimezone(UTC)

    @staticmethod
    def as_local(d):
        return d.astimezone(TZ)

    @staticmethod
    def utc_from_timestamp(t):
        return dt.datetime.fromtimestamp(t, UTC)

    @staticmethod
    def get_default_time_zone():
        return TZ

    @staticmethod
    def start_of_local_day(d=None):
        d = (d or NOW[0]).astimezone(TZ) if isinstance(d, dt.datetime) or d is None else dt.datetime.combine(d, dt.time(), TZ)
        return d.replace(hour=0, minute=0, second=0, microsecond=0)

    @staticmethod
    def parse_datetime(s):
        try:
            return dt.datetime.fromisoformat(s)
        except (TypeError, ValueError):
            return None


clock.use(FakeDt)

DISK: dict = {}


class FakeStore:
    def __init__(self, key):
        self.key = key

    async def async_load(self):
        return DISK.get(self.key)

    async def async_save(self, data):
        import json
        DISK[self.key] = json.loads(json.dumps(data))

    def async_delay_save(self, f, delay=0):
        import json
        DISK[self.key] = json.loads(json.dumps(f()))


class FakePlatform:
    def __init__(self, language="sv", media_dirs=None, folder=None):
        self.language = language
        self.time_zone = "Europe/Stockholm"
        self.folder = folder or tempfile.mkdtemp()
        self.media_dirs = media_dirs or {}
        self.objects: dict = {}
        self.notes: list = []
        self.events: list = []  # calendar events returned by calendar_events
        self.reloaded = 0
        self.timers: list = []

    def path(self, *parts):
        return os.path.join(self.folder, *parts)

    async def run(self, func, *args):
        return func(*args)

    def create_task(self, coro):
        return asyncio.ensure_future(coro)

    def store(self, key, version=1):
        return FakeStore(key)

    def every(self, interval, action):
        return lambda: None

    def at(self, when, action):
        self.timers.append((when, action))
        return lambda: None

    def local_host(self):
        return "192.168.1.50"

    def notify(self, message, title, notification_id):
        self.notes.append((notification_id, message))

    def dismiss(self, notification_id):
        self.notes = [n for n in self.notes if n[0] != notification_id]

    async def calendar_events(self, calendar, start, end):
        return list(self.events)

    async def fetch_media(self, media_id, refresh_token_id):
        raise RuntimeError("no media in tests")

    def find_ffmpeg(self):
        return None

    async def reload(self):
        self.reloaded += 1
