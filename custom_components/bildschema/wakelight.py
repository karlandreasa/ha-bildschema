"""Wake-up light: the core's sunrise planning, with Home Assistant's lamps."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .core.wakelight import *  # noqa: F401,F403
from .core.wakelight import WakeLight as _CoreWakeLight
from .platform_ha import HaPlatform


class WakeLight(_CoreWakeLight):
    def __init__(self, hass: HomeAssistant, manager) -> None:
        super().__init__(HaPlatform.of(hass), manager)
        self.hass = hass

    def _light(self, entity: str) -> dict[str, Any] | None:
        st = self.hass.states.get(entity)
        if st is None:
            return None
        changed = getattr(st, "last_changed", None)
        return {"state": st.state, "attributes": dict(st.attributes), "changed": changed.timestamp() if changed else None}

    async def _light_on(self, entity: str, data: dict[str, Any], transition: float) -> None:
        await self.hass.services.async_call("light", "turn_on", {"entity_id": entity, **data, "transition": round(transition, 1)}, blocking=True)

    async def _light_off(self, entities: str | list[str], transition: float) -> None:
        await self.hass.services.async_call("light", "turn_off", {"entity_id": entities, "transition": round(transition, 1)}, blocking=True)

    async def _light_snapshot(self, lights: list[str]) -> Any:
        await self.hass.services.async_call("scene", "create", {"scene_id": "bildschema_light_test", "snapshot_entities": lights}, blocking=True)
        return "scene.bildschema_light_test"

    async def _light_restore(self, snapshot: Any, transition: float) -> None:
        await self.hass.services.async_call("scene", "turn_on", {"entity_id": snapshot, "transition": transition}, blocking=True)
