"""Stopping a routine that runs from the calendar: this time only – sounds, display and screens stop."""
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
        "sound": {"players": ["media_player.tv", "media_player.kok"], "cues": {"start": {"mode": "sound", "sound": "builtin:pling"},
                                                                              "done": {"mode": "sound", "sound": "builtin:klart"}}}}])
    start = dt.datetime(2026, 12, 5, 7, 0, tzinfo=dt.timezone.utc)
    P.events = [{"summary": "Morgon", "start": start.isoformat(), "end": (start + dt.timedelta(minutes=10)).isoformat()}]
    tomorrow = start + dt.timedelta(days=1)
    P.events.append({"summary": "Morgon", "start": tomorrow.isoformat(), "end": (tomorrow + dt.timedelta(minutes=10)).isoformat()})
    rid = m.routines[0]["id"]
    for minute in range(0, 35):
        NOW[0] = dt.datetime(2026, 12, 5, 6, 50, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=minute)
        m._events_at = float("-inf")
        if minute == 13:  # 07:03
            await m._async_display_events()
            assert [r["manual"] for r in m.export()["runs"]][:1] == [False], m.export()["runs"]
            await m.async_stop_now(rid)
            await sc.async_after_stop()
            st = await SH.of(P).async_state(None, lambda i: i, lambda b, k: k)
            assert st["routine"] is None, st["routine"]
            assert m.skipped and len(m.export()["runs"]) == 1  # tomorrow's run is still there
        await sc._plan(); await so._plan()
        await fire_due(P)
    print("screens:", runs)
    print("sounds:", played)
    assert all(t < "07:03" for t, *_ in played), played
    assert ("07:03", "tv", "end") in runs, runs
    assert m.export()["runs"][0]["start"] == int(tomorrow.timestamp() * 1000)

asyncio.run(main())
