"""Backend texts in Home Assistant's language (the texts themselves are in the core)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .core import i18n as _core
from .core.i18n import EN  # noqa: F401 – used by the services' translations check


def is_swedish(hass: HomeAssistant) -> bool:
    return _core.is_swedish(hass.config.language)


def tr(hass: HomeAssistant, sv: str, **kwargs: Any) -> str:
    return _core.tr(hass.config.language, sv, **kwargs)
