"""The display page's web server lives in the core; here it is given Home Assistant as its platform."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from .core.server import *  # noqa: F401,F403
from .core.server import DisplayServer as _CoreServer
from .platform_ha import HaPlatform


class DisplayServer(_CoreServer):
    def __init__(self, hass: HomeAssistant, manager) -> None:
        super().__init__(HaPlatform.of(hass), manager)
        self.hass = hass
