"""The manager lives in the core; here it is given Home Assistant as its platform."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from .core.manager import *  # noqa: F401,F403
from .core.manager import BildschemaManager as _CoreManager, _norm  # noqa: F401
from .platform_ha import HaPlatform


class BildschemaManager(_CoreManager):
    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(HaPlatform.of(hass))
        self.hass = hass  # for the parts not yet in the core (screens, sounds, TLS, websocket)
