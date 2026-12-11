"""Light in a routine (the routine's "Light" section):

* Wake-up light: lamps brighten slowly (red/warm → bright white) during `duration` minutes, so they are fully
  lit `offset` minutes before the routine starts (minus = after). When the routine ends (or is stopped or
  removed) they stay on – or, if "turn off afterwards" is ticked, fade out over `fade` minutes.
* Dimming: chosen lamps that are on are dimmed to `bri` % over `minutes` minutes when a chosen step begins
  (or, with `when` = "end", when it ends).

Worked out from the same schedule as the display and the sound cues, so it runs without any display open.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Any, Callable

from .clock import callback, dt_util
from .platform import Platform

_LOGGER = logging.getLogger(__name__)

PLAN_EVERY = timedelta(seconds=20)
COLOR_MODES = {"hs", "xy", "rgb", "rgbw", "rgbww"}
RED = (255, 0, 0)
DEFAULTS = {"lights": [], "duration": 30, "offset": 0, "bri_from": 0, "bri_to": 100, "k_from": None, "k_to": 3000,
            "color": True, "off": False, "fade": 2}


def cfg(routine: dict[str, Any]) -> dict[str, Any] | None:
    """The routine's wake-up light (with defaults filled in), or None if it isn't ticked / has no lamps."""
    light = routine.get("light") or {}
    if not light.get("on") or not light.get("lights"):
        return None
    out = {**DEFAULTS, **{k: v for k, v in light.items() if (v is not None or k == "k_from") and k != "dim"}}
    out["duration"] = max(0.0, float(out["duration"]))
    out["fade"] = max(0.0, float(out["fade"]))
    return out


def _end(routine: dict[str, Any], start: datetime) -> datetime:
    return start + timedelta(minutes=sum(float(s.get("minutes") or 0) for s in routine.get("steps") or []))


def chains(routine: dict[str, Any], start: datetime) -> list[dict[str, Any]]:
    """The sunrise of one run of a routine (none or one)."""
    c = cfg(routine)
    if not c:
        return []
    full = start - timedelta(minutes=float(c["offset"] or 0))
    return [{"index": 0, "cfg": c, "full": full, "begin": full - timedelta(minutes=c["duration"]), "end": _end(routine, start)}]


def dimming(routine: dict[str, Any], start: datetime) -> dict[str, Any] | None:
    """When and how the routine's lamps are dimmed in one run: {"at", "lights", "bri", "minutes"}, or None."""
    dim = (routine.get("light") or {}).get("dim") or {}
    if not dim.get("on") or not dim.get("lights"):
        return None
    t = start
    for step in routine.get("steps") or []:
        if step.get("id") == dim.get("step"):
            if dim.get("when") == "end":
                t += timedelta(minutes=float(step.get("minutes") or 0))
            return {"at": t, "lights": list(dim["lights"]), "bri": max(0.0, min(100.0, float(dim.get("bri") or 0))),
                    "minutes": max(0.0, float(dim.get("minutes") or 0))}
        t += timedelta(minutes=float(step.get("minutes") or 0))
    return None


def kelvin_to_rgb(k: float) -> tuple[int, int, int]:
    """Approximate colour of a white of k kelvin (Tanner Helland's fit), for colour lamps."""
    import math

    t = max(1000.0, min(40000.0, k)) / 100
    r = 255 if t <= 66 else 329.698727446 * ((t - 60) ** -0.1332047592)
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * ((t - 60) ** -0.0755148492)
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    return tuple(int(max(0, min(255, x))) for x in (r, g, b))  # type: ignore[return-value]


class WakeLight:
    """Each sunrise (one run of a routine, one chain of ticked steps) has a record that is kept on disk:
    which lamps it has turned on, which someone turned off by hand, whether it has reached full light and
    whether its lamps are still on. So a restart of Home Assistant neither lights a lamp again that was
    turned off, nor starts a sunrise that has already been, nor forgets to turn the lamps off afterwards."""

    def __init__(self, platform: Platform, manager) -> None:
        self.p = platform
        self.manager = manager
        self._unsub: list[Callable[[], None]] = []
        self._tasks: dict[str, asyncio.Task] = {}
        self._store = platform.store("bildschema.wakelight", 1)
        self._rec: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        self._rec = (await self._store.async_load() or {}).get("sunrises", {})

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"sunrises": self._rec}, 2)

    @callback
    def start(self) -> None:
        self._unsub.append(self.p.every(PLAN_EVERY, self._plan))
        self._unsub.append(self.manager.async_add_listener(lambda: self.p.create_task(self._plan())))
        self.p.create_task(self._plan())

    @callback
    def stop(self) -> None:
        for unsub in self._unsub:
            unsub()
        self._unsub.clear()
        for task in self._tasks.values():
            task.cancel()
        self._tasks.clear()

    async def _plan(self, _now: datetime | None = None) -> None:
        try:
            events = await self.manager._async_display_events()  # noqa: SLF001 – shared cache
        except Exception:  # noqa: BLE001
            return
        now = dt_util.utcnow()
        for key, rec in list(self._rec.items()):
            if not rec.get("lit") and time.time() - rec.get("at", 0) > 2 * 86400:
                del self._rec[key]
        wanted: dict[str, dict[str, Any]] = {}
        for inst in self.manager._instances(events):  # noqa: SLF001
            routine = inst["routine"]
            if routine.get("agenda"):
                continue  # agendas have no times: no sounds, no wake-up light
            dim = dimming(routine, inst["start"])
            if dim:
                key = f"{routine['id']}|{inst['start'].timestamp():.0f}|dim"
                wanted[key] = dim
                if key not in self._tasks and key not in self._rec and dim["at"] - PLAN_EVERY <= now < dim["at"] + timedelta(minutes=max(1.0, dim["minutes"])):
                    self._run(key, self._dim(key, dim))
            for ch in chains(routine, inst["start"]):
                key = f"{routine['id']}|{inst['start'].timestamp():.0f}|{ch['index']}"
                ch["keep"] = not ch["cfg"]["off"]
                ch["key"] = key
                wanted[key] = ch
                if key in self._tasks:
                    continue
                rec = self._rec.get(key)
                if rec is not None and rec.get("finished"):
                    continue  # already at full light (or over): leave the lamps as they are
                # Also when the routine was started by hand with the light due already: straight to full.
                # A record that isn't finished: Home Assistant restarted in the middle – carry on.
                if ch["begin"] - PLAN_EVERY <= now < ch["end"]:
                    self._run(key, self._sunrise(ch))
        # A dimming still to come whose routine was stopped / changed / removed: not done.
        for key, task in list(self._tasks.items()):
            if key.endswith("|dim") and key not in wanted and not task.done():
                task.cancel()
        # Sunrises that are over, or whose routine was stopped / changed / removed: fade down (if chosen).
        for key, rec in list(self._rec.items()):
            if not rec.get("lit"):
                continue
            cur = wanted.get(key)
            if cur is not None and now < cur["end"]:
                continue
            if key in self._tasks and not self._tasks[key].done():
                if cur is not None:
                    continue  # still brightening
                self._tasks[key].cancel()
            rec["lit"] = False
            self._save()
            if not rec.get("keep"):
                lamps = [x for x in rec.get("started", []) if x not in rec.get("dropped", [])]
                self._run(f"{key}|fade", self._fade(lamps, float(rec.get("fade") or 0)))

    def _run(self, key: str, coro) -> None:
        task = self.p.create_task(coro)
        self._tasks[key] = task

        def _gone(_t) -> None:
            if self._tasks.get(key) is task:
                self._tasks.pop(key, None)

        task.add_done_callback(_gone)

    # ---------------------------------------------------------------- the light itself
    # The lamps themselves – provided by the platform:
    def _light(self, entity: str) -> dict[str, Any] | None:
        """{"state": "on"/"off"/…, "attributes": {…}, "changed": epoch seconds of the last on/off change}"""
        raise NotImplementedError

    async def _light_on(self, entity: str, data: dict[str, Any], transition: float) -> None:
        raise NotImplementedError

    async def _light_off(self, entities: str | list[str], transition: float) -> None:
        raise NotImplementedError

    async def _light_snapshot(self, lights: list[str]) -> Any:
        """Remembers how the lamps are (for "try it"); None if it can't."""
        return None

    async def _light_restore(self, snapshot: Any, transition: float) -> None:
        raise NotImplementedError

    def _caps(self, entity: str) -> dict[str, Any]:
        st = self._light(entity)
        a = st["attributes"] if st else {}
        modes = set(a.get("supported_color_modes") or [])
        return {
            "color": bool(modes & COLOR_MODES),
            "ct": "color_temp" in modes,
            "kmin": int(a.get("min_color_temp_kelvin") or 2000),
            "kmax": int(a.get("max_color_temp_kelvin") or 6500),
        }

    def _values(self, c: dict[str, Any], caps: dict[str, Any], p: float) -> dict[str, Any]:
        bri = float(c["bri_from"]) + (float(c["bri_to"]) - float(c["bri_from"])) * p
        data: dict[str, Any] = {"brightness_pct": max(1, min(100, round(bri)))}
        k_to = max(caps["kmin"], min(caps["kmax"], int(c["k_to"] or 3000)))
        k_from = max(caps["kmin"], min(caps["kmax"], int(c["k_from"] or caps["kmin"])))
        if caps["color"] and c.get("color", True) and not (p >= 1 and caps["ct"]):
            end = kelvin_to_rgb(k_to)
            data["rgb_color"] = [round(a + (b - a) * p) for a, b in zip(RED, end)]
        elif caps["ct"] or caps["color"]:
            data["color_temp_kelvin"] = round(k_from + (k_to - k_from) * p)
        return data

    async def _set(self, entity: str, data: dict[str, Any], transition: float) -> None:
        try:
            await self._light_on(entity, data, transition)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Bildschema: wake-up light %s failed: %s", entity, err)

    def _turned_off(self, entity: str, rec: dict[str, Any]) -> bool:
        """Off – and it went off after Bildschema turned it on (a lamp that is slow to report "on"
        isn't mistaken for one that someone turned off)."""
        st = self._light(entity)
        if st is None or st["state"] != "off":
            return False
        sent = (rec.get("sent") or {}).get(entity)
        changed = st.get("changed")
        return sent is None or changed is None or changed > sent + 1

    def _is_on(self, entity: str) -> bool:
        st = self._light(entity)
        return bool(st and st["state"] == "on")

    async def _sunrise(self, ch: dict[str, Any], rec: dict[str, Any] | None = None) -> None:
        """From now (or where the sunrise should be by now) to full light at ch["full"]."""
        c = ch["cfg"]
        if rec is None:
            key = ch.get("key")
            rec = self._rec.get(key) if key else None
            if rec is None:
                rec = {"started": [], "dropped": [], "finished": False, "lit": True}
                if key:
                    self._rec[key] = rec
            rec.update({"at": time.time(), "lit": True, "keep": bool(ch.get("keep")), "fade": c["fade"]})
            save = self._save if key else (lambda: None)
        else:
            save = lambda: None  # noqa: E731 – the panel's "try it"
        lights = [x for x in c["lights"] if x not in rec["dropped"]]
        total = max(1.0, (ch["full"] - ch["begin"]).total_seconds())
        tick = max(3.0, min(20.0, total / 150))
        save()
        while True:
            now = dt_util.utcnow()
            p = max(0.0, min(1.0, (now - ch["begin"]).total_seconds() / total))
            nxt = min(1.0, p + tick / total)
            for entity in list(lights):
                started = entity in rec["started"]
                if started and self._turned_off(entity, rec):
                    # Someone turned the lamp off: leave it off (also after a restart).
                    lights.remove(entity)
                    rec["dropped"].append(entity)
                    save()
                    continue
                await self._set(entity, self._values(c, self._caps(entity), nxt if started else p), tick if started else 0)
                if not started:
                    rec["started"].append(entity)
                    rec.setdefault("sent", {})[entity] = time.time()
                    save()
            if not lights or p >= 1:
                break
            try:
                await asyncio.sleep(max(0.5, min(tick, (ch["full"] - now).total_seconds())))
            except asyncio.CancelledError:
                # The routine was stopped: stay where the sunrise is now (the lamp's own transition ends at once).
                p = max(0.0, min(1.0, (dt_util.utcnow() - ch["begin"]).total_seconds() / total))
                for entity in lights:
                    if entity in rec["started"] and self._is_on(entity):
                        await asyncio.shield(self._set(entity, self._values(c, self._caps(entity), p), 0.5))
                raise
        rec["finished"] = True
        save()

    def _bri_pct(self, entity: str) -> float:
        st = self._light(entity)
        b = (st or {}).get("attributes", {}).get("brightness")
        return 100.0 if b is None else max(1.0, min(100.0, float(b) / 2.55))

    async def _dim(self, key: str, dim: dict[str, Any]) -> None:
        """At the chosen step: lamps that are on go down to the chosen brightness (off ones are left off).
        In short steps (not one long transition in the lamp), so stopping the routine stops the dimming."""
        wait = (dim["at"] - dt_util.utcnow()).total_seconds()
        if wait > 0:
            await asyncio.sleep(wait)
        self._rec[key] = {"at": time.time(), "finished": True}
        self._save()
        lamps = {e: self._bri_pct(e) for e in dim["lights"] if self._is_on(e)}
        if not lamps:
            return
        target = max(0.0, float(dim["bri"]))
        total = max(1.0, float(dim["minutes"]) * 60)
        tick = max(2.0, min(10.0, total / 150))
        begin = dt_util.utcnow()

        def level(frm: float, p: float) -> int:
            return max(1, round(frm + (max(1.0, target) - frm) * p))

        try:
            while True:
                p = min(1.0, (dt_util.utcnow() - begin).total_seconds() / total)
                nxt = min(1.0, p + tick / total)
                for entity, frm in list(lamps.items()):
                    if not self._is_on(entity):
                        lamps.pop(entity)  # someone turned it off: leave it
                        continue
                    await self._set(entity, {"brightness_pct": level(frm, nxt)}, tick if nxt > p else 0)
                if not lamps or nxt >= 1:
                    break  # the last step's own transition takes it the rest of the way
                await asyncio.sleep(max(0.5, min(tick, total - (dt_util.utcnow() - begin).total_seconds())))
        except asyncio.CancelledError:
            # The routine was stopped: stay where the dimming is now (the lamp's own transition ends at once).
            p = min(1.0, (dt_util.utcnow() - begin).total_seconds() / total)
            for entity, frm in lamps.items():
                if self._is_on(entity):
                    await asyncio.shield(self._set(entity, {"brightness_pct": level(frm, p)}, 0.5))
            raise
        if target <= 0:
            await self._fade(list(lamps), 0)

    async def _fade(self, lamps: list[str], minutes: float) -> None:
        """Down to off over the fade time (lamps someone has turned off are left alone)."""
        secs = max(1.0, minutes * 60)
        for entity in lamps:
            if not self._is_on(entity):
                continue
            try:
                await self._light_off(entity, secs)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Bildschema: wake-up light %s failed: %s", entity, err)

    # ---------------------------------------------------------------- "Try it" in the panel
    async def async_test(self, light: dict[str, Any], seconds: float = 30) -> None:
        """The whole sunrise in `seconds`, five seconds at full light, then the lamps go back as they were."""
        c = {**DEFAULTS, **{k: v for k, v in light.items() if v is not None or k == "k_from"}}
        lights = list(c.get("lights") or [])
        if not lights:
            return
        try:
            snapshot = await self._light_snapshot(lights)
        except Exception:  # noqa: BLE001 – can't remember them: they are turned off afterwards
            snapshot = None
        now = dt_util.utcnow()
        ch = {"cfg": c, "begin": now, "full": now + timedelta(seconds=seconds)}
        await self._sunrise(ch, {"started": [], "dropped": [], "finished": False})
        await asyncio.sleep(5)
        if snapshot is not None:
            await self._light_restore(snapshot, 2)
        else:
            await self._light_off(lights, 2)
