"""The boards live in the core; here they are given Home Assistant as their platform."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from .core.boards import *  # noqa: F401,F403
from .core.boards import BoardManager as _CoreBoards
from .platform_ha import HaPlatform


class BoardManager(_CoreBoards):
    def __init__(self, hass: HomeAssistant, manager) -> None:
        super().__init__(HaPlatform.of(hass), manager)
        self.hass = hass
