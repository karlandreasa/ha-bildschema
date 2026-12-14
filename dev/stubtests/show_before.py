"""Showing a routine before it starts: per routine and screen (off unless chosen); the screen wakes early enough."""
import asyncio, sys, datetime as dt, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW
import bildschema_core.showing as SH
import bildschema_core.manager as M, bildschema_core.boards as B, bildschema_core.screens as S, bildschema_core.sound as SO

NOW[0] = dt.datetime(2026, 12, 5, 6, 50, tzinfo=dt.timezone.utc)
M.time.time = lambda: NOW[0].timestamp()
runs, played = [], []


class Screens(S.ScreenControl):
    async def async_run(self, screen, action):
        runs.append((NOW[0].strftime("%H:%M"), screen["id"], action))
        if screen.get("type") in S.TV_TYPES:
            if action == "on":
                self.snap[screen["id"]] = {"was_on": False}
            else:
                self.snap.pop(screen["id"], None)
            self._save_snap()
        return "ok"


class Sounds(SO.SoundScheduler):
    async def _deliver(self, players, cue, volume, values, raise_errors):
        played.append((NOW[0].strftime("%H:%M:%S"), players, cue.get("sound")))


async def fire_due(P):
    """Fires the timers that are due now (like Home Assistant would)."""
    due = [t for t in P.timers if t[0] <= NOW[0]]
    P.timers = [t for t in P.timers if t[0] > NOW[0]]
    for _when, action in due:
        action(NOW[0])
    for _ in range(5):
        await asyncio.sleep(0)


async def main():
    P = FakePlatform()
    m = M.BildschemaManager(P); await m.async_load()
    b = B.BoardManager(P, m); await b.async_load()
    sc = Screens(P, m); await sc.async_load()
    so = Sounds(P, m)
    P.objects.update(manager=m, boards=b, screens=sc, sounds=so)
    m.settings.update(calendar="calendar.x", screens=[
        {"id": "tv", "type": "webos", "name": "Kök-tv", "entity": "media_player.tv", "minutes_before": 2},
        {"id": "pi", "type": "pi", "name": "Hallen", "turn_off": True}])
    await m.async_set_routines([{"name": "Morgon", "steps": [
        {"title": "Vakna", "minutes": 5}, {"title": "Klä på", "minutes": 5}],
        "show_before": {"pi": 5}, "sound": {"players": ["media_player.tv", "media_player.kok"], "cues": {"start": {"mode": "sound", "sound": "builtin:pling"},
                                                                              "done": {"mode": "sound", "sound": "builtin:klart"}}}}])
    start = dt.datetime(2026, 12, 5, 7, 0, tzinfo=dt.timezone.utc)
    P.events = [{"summary": "Morgon", "start": start.isoformat(), "end": (start + dt.timedelta(minutes=10)).isoformat()}]
    shown = {}
    for minute in range(0, 35):
        NOW[0] = dt.datetime(2026, 12, 5, 6, 50, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=minute)
        m._events_at = float("-inf")
        await sc._plan(); await so._plan()
        await fire_due(P)
        for where in ("tv", "pi", None):
            st = await SH.of(P).async_state(where, lambda i: i, lambda b, k: k)
            if st["routine"]:
                shown.setdefault(where, NOW[0].strftime("%H:%M"))
    print("screens:", runs)
    print("shown from:", shown)
    assert shown == {"pi": "06:55", "tv": "07:00", None: "07:00"}, shown
    assert ("06:55", "pi", "on") in runs and ("06:58", "tv", "on") in runs, runs
    # A screen with a theme of its own (the rest follow Appearance).
    m.settings["theme"] = "light"
    next(x for x in m.settings["screens"] if x["id"] == "pi")["theme"] = "texttv"
    themes = [(await SH.of(P).async_state(w, lambda i: i, lambda b, k: k))["theme"] for w in ("pi", "tv", None)]
    assert themes == ["texttv", "light", "light"], themes

asyncio.run(main())
