"""Devices in the standalone version (Settings → Devices): found in the home network or added by address,
paired where the device asks for it, and shown to the panel as Home Assistant's media players
("media_player.…", with the integration's name as platform) – so choosing TVs and speakers in the panel
works as in Home Assistant. Stored in .storage/bildschema.devices (with what pairing gave: keys, tokens)."""

from __future__ import annotations

import asyncio
import logging
import re
import secrets
import time
import unicodedata
import uuid
from pathlib import Path
from typing import Any

import voluptuous as vol

from bildschema_core import api
from bildschema_core.errors import BildschemaError, error
from bildschema_core.i18n import tr

from .discovery import Found, async_discover
from .drivers import DRIVERS, HA_PLATFORM, TV_PLATFORMS, AirPlay, Driver

_LOGGER = logging.getLogger(__name__)

STORE_KEY = "bildschema.devices"
VOLUME_SET, VOLUME_MUTE, SELECT_SOURCE, PLAY_MEDIA, TURN_ON, TURN_OFF = 4, 8, 2048, 512, 128, 256
FEATURES = {
    "webos": VOLUME_SET | VOLUME_MUTE | SELECT_SOURCE | PLAY_MEDIA | TURN_ON | TURN_OFF,
    "samsung": SELECT_SOURCE | TURN_ON | TURN_OFF,
    "android": VOLUME_MUTE | PLAY_MEDIA | TURN_ON | TURN_OFF,
    "cast": VOLUME_SET | PLAY_MEDIA,
    "sonos": VOLUME_SET | PLAY_MEDIA,
    "airplay": VOLUME_SET | PLAY_MEDIA,
}
NAMES = {"webos": "LG webOS", "samsung": "Samsung", "android": "Android TV / Google TV", "cast": "Chromecast / Google",
         "sonos": "Sonos", "airplay": "AirPlay"}


def _slug(name: str) -> str:
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_") or "enhet"


class Devices:
    def __init__(self, p) -> None:
        self.p = p
        self.devices: list[dict[str, Any]] = []
        self.dacp = ""
        self._store = p.store(STORE_KEY)
        self._drivers: dict[str, Driver] = {}
        self._found: dict[str, Found] = {}
        self._scan: dict[str, Any] = {"running": False, "at": None, "error": None}
        self._flows: dict[str, dict[str, Any]] = {}
        self._states: dict[str, dict[str, Any]] = {}
        self.folder = Path(p.path("bildschema_devices"))

    def _t(self, text: str, **kw: Any) -> str:
        return tr(self.p.language, text, **kw)

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.devices = data.get("devices", [])
        self.dacp = data.get("dacp") or secrets.token_hex(8).upper()

    async def _save(self) -> None:
        await self._store.async_save({"devices": self.devices, "dacp": self.dacp})

    async def async_stop(self) -> None:
        for drv in self._drivers.values():
            await drv.close()
        self._drivers.clear()

    def backup(self) -> dict[str, Any]:
        return {"devices": self.devices, "dacp": self.dacp}

    async def async_restore(self, data: dict[str, Any], merge: bool = True) -> None:
        """From a backup: the devices paired here stay and the file's new ones are added (not `merge`: exactly the file's)."""
        await self.async_stop()
        if merge:
            have = {d.get("entity") for d in self.devices}
            self.devices = self.devices + [d for d in data.get("devices", []) if d.get("entity") not in have]
        else:
            self.devices, self.dacp = data.get("devices", []), data.get("dacp") or self.dacp
        await self._save()

    # ------------------------------------------------------------------ lookups
    def device(self, entity: str) -> dict[str, Any]:
        dev = next((d for d in self.devices if d["entity"] == entity), None)
        if dev is None:
            raise error(self._t("Enheten finns inte"))
        return dev

    def driver(self, entity: str) -> Driver:
        if entity not in self._drivers:
            dev = self.device(entity)
            cls = DRIVERS[dev["platform"]]
            args = (dev, self._save, self.folder, lambda: self.p.language)
            self._drivers[entity] = cls(*args, dacp=self.dacp) if cls is AirPlay else cls(*args)
        return self._drivers[entity]

    async def async_state(self, entity: str) -> dict[str, Any]:
        """The device's state now (and remembered for the panel)."""
        st = await self.driver(entity).state()
        self._states[entity] = st
        return st

    def export(self) -> dict[str, Any]:
        return {"devices": [{"entity": d["entity"], "platform": d["platform"], "type": NAMES[d["platform"]], "name": d["name"], "host": d["host"],
                             "mac": d.get("mac") or "", "paired": self.driver(d["entity"]).paired(), "tv": d["platform"] in TV_PLATFORMS,
                             "pin": d["platform"] == "airplay"} for d in self.devices],
                "found": [f.export() | {"type": NAMES.get(f.platform, f.platform), "added": self._added(f)} for f in self._found.values()],
                "scan": self._scan, "airplay": AirPlay.available()}

    def _added(self, f: Found) -> bool:
        return any(d["platform"] == f.platform and (d.get("uid") == f.uid or d["host"] == f.host) for d in self.devices)

    def states(self) -> dict[str, Any]:
        out = {}
        for d in self.devices:
            st = self._states.get(d["entity"], {})
            attrs = {"friendly_name": d["name"], "supported_features": FEATURES[d["platform"]],
                     "device_class": "tv" if d["platform"] in TV_PLATFORMS else "speaker"}
            if st.get("sources"):
                attrs["source_list"] = st["sources"]
            for key, name in (("source", "source"), ("app_id", "app_id"), ("volume", "volume_level"), ("muted", "is_volume_muted")):
                if st.get(key) is not None:
                    attrs[name] = st[key]
            out[d["entity"]] = {"entity_id": d["entity"], "state": "on" if st.get("on") else "off", "attributes": attrs}
        return out

    def entities(self) -> dict[str, Any]:
        out = {}
        for d in self.devices:
            out[d["entity"]] = {"entity_id": d["entity"], "platform": HA_PLATFORM[d["platform"]], "device_id": d["entity"]}
            if d["platform"] in ("samsung", "android"):
                # Like Home Assistant's remote entity of the same TV: the panel then offers "press OK".
                rid = "remote." + d["entity"].split(".", 1)[1]
                out[rid] = {"entity_id": rid, "platform": HA_PLATFORM[d["platform"]], "device_id": d["entity"]}
        return out

    # ------------------------------------------------------------------ finding and adding
    async def async_scan(self) -> None:
        if self._scan["running"]:
            return
        self._scan = {"running": True, "at": None, "error": None}
        try:
            found = await async_discover(5.0)
            self._found = {f.key: f for f in found}
            self._scan = {"running": False, "at": time.time(), "error": None}
        except Exception as err:  # noqa: BLE001 – shown in the panel
            _LOGGER.exception("Bildschema: device search failed")
            self._scan = {"running": False, "at": time.time(), "error": str(err)}

    def _entity_for(self, name: str) -> str:
        base = "media_player." + _slug(name)
        entity, n = base, 1
        taken = {d["entity"] for d in self.devices}
        while entity in taken:
            n += 1
            entity = f"{base}_{n}"
        return entity

    async def async_add(self, key: str | None, manual: dict[str, Any] | None) -> dict[str, Any]:
        if key:
            f = self._found.get(key)
            if f is None:
                raise error(self._t("Enheten hittades inte – sök igen"))
            if self._added(f):
                raise error(self._t("Enheten är redan tillagd"))
            dev = {"platform": f.platform, "name": f.name, "host": f.host, "port": f.port, "uid": f.uid, "model": f.model,
                   "txt": f.txt, "raop": f.raop, "mac": ""}
            if f.platform == "airplay" and re.fullmatch(r"([0-9a-f]{2}:){5}[0-9a-f]{2}", f.uid or ""):
                dev["mac"] = f.uid
        else:
            m = manual or {}
            if m.get("platform") not in TV_PLATFORMS or not m.get("host"):
                raise error(self._t("Välj typ och fyll i adressen"))
            dev = {"platform": m["platform"], "name": (m.get("name") or NAMES[m["platform"]]).strip(), "host": m["host"].strip(),
                   "port": None, "uid": m["host"].strip(), "model": "", "txt": {}, "raop": {}, "mac": (m.get("mac") or "").strip()}
        dev["entity"] = self._entity_for(dev["name"])
        dev["creds"] = {}
        self.devices.append(dev)
        await self._save()
        drv = self.driver(dev["entity"])
        if not drv.needs_pairing:
            return {"step": "done", **self.export()}
        return await self.async_pair(dev["entity"])

    async def async_pair(self, entity: str) -> dict[str, Any]:
        """Starts pairing in the background; the panel asks for its state (and a code, where one is shown)."""
        drv = self.driver(entity)
        flow = uuid.uuid4().hex[:10]
        state = {"entity": entity, "step": "waiting", "error": None}
        self._flows[flow] = state

        async def run() -> None:
            try:
                res = await drv.pair_start()
                state["step"] = res.get("step", "done")
            except BildschemaError as err:
                state.update(step="error", error=str(err))
            except Exception as err:  # noqa: BLE001 – shown in the panel
                _LOGGER.warning("Bildschema: pairing %s failed", entity, exc_info=True)
                state.update(step="error", error=str(err) or type(err).__name__)

        state["task"] = self.p.create_task(run())
        await asyncio.sleep(0.3)
        return self.flow(flow)

    def flow(self, flow: str) -> dict[str, Any]:
        f = self._flows.get(flow)
        if f is None:
            return {"flow": flow, "step": "error", "error": self._t("Parkopplingen gick ut. Börja om."), **self.export()}
        return {"flow": flow, "entity": f["entity"], "step": f["step"], "error": f["error"], **self.export()}

    async def async_code(self, flow: str, code: str) -> dict[str, Any]:
        f = self._flows.get(flow)
        if f is None or f["step"] != "code":
            raise error(self._t("Parkopplingen gick ut. Börja om."))
        try:
            await self.driver(f["entity"]).pair_finish(code)
            f["step"] = "done"
        except BildschemaError:
            raise
        except Exception as err:  # noqa: BLE001
            raise error(self._t("Fel kod, eller så avbröts parkopplingen: {err}", err=err)) from err
        return self.flow(flow)

    async def async_remove(self, entity: str) -> None:
        self.device(entity)
        drv = self._drivers.pop(entity, None)
        if drv is not None:
            await drv.close()
        self.devices = [d for d in self.devices if d["entity"] != entity]
        self._states.pop(entity, None)
        await self._save()

    async def async_update(self, entity: str, name: str | None, mac: str | None) -> None:
        dev = self.device(entity)
        if name:
            dev["name"] = name.strip()
        if mac is not None:
            mac = mac.strip()
            if mac and not re.fullmatch(r"([0-9A-Fa-f]{2}[:-]?){5}[0-9A-Fa-f]{2}", mac):
                raise error(self._t("Ogiltig MAC-adress"))
            dev["mac"] = mac
        await self._save()


# ---------------------------------------------------------------------- the panel's commands
def _hub(p) -> Devices:
    return p.objects["devices"]


@api.command("bildschema/devices")
async def devices_list(p, caller, msg):
    return _hub(p).export()


@api.command("bildschema/dev_states")
async def dev_states(p, caller, msg):
    return {"states": _hub(p).states(), "entities": _hub(p).entities()}


@api.command("bildschema/dev_scan")
async def dev_scan(p, caller, msg):
    hub = _hub(p)
    p.create_task(hub.async_scan())
    await asyncio.sleep(0.1)
    return hub.export()


@api.command("bildschema/dev_add", {vol.Optional("key"): vol.Any(None, str), vol.Optional("platform"): str, vol.Optional("host"): str,
                                    vol.Optional("name"): str, vol.Optional("mac"): str})
async def dev_add(p, caller, msg):
    manual = None if msg.get("key") else {k: msg.get(k) for k in ("platform", "host", "name", "mac")}
    return await _hub(p).async_add(msg.get("key"), manual)


@api.command("bildschema/dev_pair", {vol.Required("entity_id"): str})
async def dev_pair(p, caller, msg):
    return await _hub(p).async_pair(msg["entity_id"])


@api.command("bildschema/dev_flow", {vol.Required("flow"): str})
async def dev_flow(p, caller, msg):
    return _hub(p).flow(msg["flow"])


@api.command("bildschema/dev_code", {vol.Required("flow"): str, vol.Required("code"): str})
async def dev_code(p, caller, msg):
    return await _hub(p).async_code(msg["flow"], msg["code"])


@api.command("bildschema/dev_remove", {vol.Required("entity_id"): str})
async def dev_remove(p, caller, msg):
    await _hub(p).async_remove(msg["entity_id"])
    return _hub(p).export()


@api.command("bildschema/dev_update", {vol.Required("entity_id"): str, vol.Optional("name"): str, vol.Optional("mac"): str})
async def dev_update(p, caller, msg):
    await _hub(p).async_update(msg["entity_id"], msg.get("name"), msg.get("mac"))
    return _hub(p).export()


@api.command("bildschema/dev_test", {vol.Required("entity_id"): str})
async def dev_test(p, caller, msg):
    hub = _hub(p)
    st = await hub.async_state(msg["entity_id"])
    return {"state": {k: v for k, v in st.items() if k != "sources"}, **hub.export()}
