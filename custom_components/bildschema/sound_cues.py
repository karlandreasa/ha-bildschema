"""When sound cues happen in a run of a routine (shared by HA speakers and the display page)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

START_AFTER_STOP = timedelta(seconds=3)


def fill(text: str, values: dict[str, Any]) -> str:
    """{moment}/{step}, {nasta}/{next}, {sekunder}/{seconds}, {rutin}/{routine}."""
    aliases = {"moment": "step", "nasta": "next", "nästa": "next", "sekunder": "seconds", "rutin": "routine"}
    for sv, en in aliases.items():
        values.setdefault(sv, values.get(en, ""))
    out = text or ""
    for key, value in values.items():
        out = out.replace("{" + key + "}", str(value))
    return out


ACTIVE = ("sound", "tts")


def step_cue(routine: dict[str, Any], step: dict[str, Any], kind: str) -> dict[str, Any]:
    """A step's own setting for a cue, or the routine's when the step says "as the routine"."""
    own = ((step.get("sound") or {}).get("cues") or {}).get(kind)
    if own and own.get("mode", "inherit") != "inherit":
        return own
    return ((routine.get("sound") or {}).get("cues") or {}).get(kind) or {}


def step_targets(routine: dict[str, Any], step: dict[str, Any] | None) -> dict[str, Any]:
    """Where a step's sounds play: its own choice, or the routine's."""
    own = (step or {}).get("sound") or {}
    if own.get("own_targets"):
        return own
    return routine.get("sound") or {}


def cue_times(routine: dict[str, Any], start: datetime) -> list[dict[str, Any]]:
    """Every enabled cue of one run of a routine, with what to play and where."""
    steps = [s for s in routine.get("steps", []) if float(s.get("minutes") or 0) > 0]
    out: list[dict[str, Any]] = []
    t = start
    prev_stop = False
    for i, step in enumerate(steps):
        length = timedelta(minutes=float(step["minutes"]))
        end = t + length
        last = i == len(steps) - 1
        targets = step_targets(routine, step)
        values = {
            "step": step.get("title", ""),
            "next": steps[i + 1].get("title", "") if not last else "",
            "routine": routine.get("name", ""),
        }

        def add(at: datetime, kind: str, cue: dict[str, Any], vals: dict[str, Any], tg: dict[str, Any] = targets) -> None:
            out.append({
                "at": at, "kind": kind, "index": i, "values": vals, "cue": cue,
                "players": list(tg.get("players") or []), "browser": bool(tg.get("browser")), "volume": tg.get("volume"),
            })

        start_cue = step_cue(routine, step, "start")
        if start_cue.get("mode") in ACTIVE:
            # When the previous step's end is also announced, this start waits a moment.
            add(t + (START_AFTER_STOP if prev_stop else timedelta()), "start", start_cue, values)
        warn = step_cue(routine, step, "warn")
        if warn.get("mode") in ACTIVE:
            secs = max(1, int(warn.get("seconds") or 10))
            if length.total_seconds() > secs:
                add(end - timedelta(seconds=secs), "warn", warn, {**values, "seconds": secs})
        stop = step_cue(routine, step, "stop")
        done = ((routine.get("sound") or {}).get("cues") or {}).get("done") or {}
        prev_stop = False
        if last and done.get("mode") in ACTIVE:
            add(end, "done", done, values, routine.get("sound") or {})
        elif stop.get("mode") in ACTIVE:
            add(end, "stop", stop, values)
            prev_stop = True
        t = end
    return out
