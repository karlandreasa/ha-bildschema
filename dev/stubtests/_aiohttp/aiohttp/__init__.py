"""A small stand-in for aiohttp (only aiohttp.web), for tests where aiohttp isn't installed. Not for production."""
from . import web  # noqa: F401
