"""Sounds for events: an untimed routine (start, all ticked off) and boards (shown, checklist done, homework subject
full / Full pott!) – on the speakers, and for the display pages that show it (live_cues)."""
import asyncio, sys, datetime as dt, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW  # noqa: E402
import bildschema_core.manager as M, bildschema_core.boards as B, bildschema_core.sound as SO  # noqa: E402

NOW[0] = dt.datetime(2026, 12, 5, 6, 59, 58, tzinfo=dt.timezone.utc)
M.time.time = lambda: NOW[0].timestamp()
played = []
SO.LIVE_MARGIN_MS = 0  # (no waiting for display pages here)


class Sounds(SO.SoundScheduler):
    async def _deliver(self, players, cue, volume, values, raise_errors):
        played.append((tuple(players), cue.get("sound") or cue.get("text"), values.get("step", "")))


def snd(**cues):
    return {"players": ["media_player.kok"], "browser": True, "cues": {k: {"mode": "sound", "sound": v} for k, v in cues.items()}}


async def settle():
    for _ in range(5):
        await asyncio.sleep(0)


async def main():
    P = FakePlatform()
    m = M.BildschemaManager(P); await m.async_load()
    b = B.BoardManager(P, m); await b.async_load()
    so = Sounds(P, m)
    P.objects.update(manager=m, boards=b, sounds=so)
    m.settings.update(calendar="calendar.x")
    await m.async_set_routines([{"name": "Städa", "agenda": True, "steps": [{"title": "A"}, {"title": "B"}],
                                 "sound": snd(start="builtin:pling", done="builtin:klart")}])
    ag = m.routines[0]
    start = dt.datetime(2026, 12, 5, 7, 0, tzinfo=dt.timezone.utc)
    P.events = [{"summary": "Städa", "start": start.isoformat(), "end": (start + dt.timedelta(hours=1)).isoformat()}]
    # Start: planned for 07:00.
    await so._plan()
    NOW[0] = start
    for when, action in [t for t in P.timers if t[0] <= NOW[0]]:
        action(NOW[0])
    await settle()
    assert played == [(("media_player.kok",), "builtin:pling", "")], played
    # All ticked off: done (once).
    key = (await m.async_agendas_now())[0]["key"]
    await m.async_agenda_check(key, ag["steps"][0]["id"], True); await settle()
    assert len(played) == 1
    await m.async_agenda_check(key, ag["steps"][1]["id"], True); await settle()
    assert played[-1][1] == "builtin:klart", played
    live = so.live_cues({f"r:{ag['id']}"}, None, lambda s: f"sound/{s}")
    assert [c["url"] for c in live] == ["sound/builtin:pling", "sound/builtin:klart"], live
    assert so.live_cues({"b:x"}, None, lambda s: s) == []
    # Boards.
    played.clear()
    await b.async_set([{"type": "checklist", "title": "Hem", "items": [{"text": "Jacka"}, {"text": "Skor"}], "sound": snd(start="builtin:gong", done="builtin:klart")},
                       {"type": "progress", "title": "Läxor", "rows": [{"name": "Matte", "parts": 1}, {"name": "Svenska", "parts": 1}],
                        "sound": snd(row="builtin:dubbelpling", done="builtin:klart")}], {})
    cl, pg = b.boards
    await settle()
    assert played == [], played  # nothing was shown before
    await b.async_show("screen:tv", cl["id"]); await settle()
    assert played == [(("media_player.kok",), "builtin:gong", "")], played
    await b.async_show("screen:pi", cl["id"]); await settle()
    assert len(played) == 1  # already shown elsewhere
    await b.async_check(cl["id"], cl["items"][0]["id"], True)
    await b.async_check(cl["id"], cl["items"][1]["id"], True); await settle()
    assert played[-1][1] == "builtin:klart"
    played.clear()
    await b.async_progress(pg["id"], pg["rows"][0]["id"], 1); await settle()
    assert played == [(("media_player.kok",), "builtin:dubbelpling", "Matte")], played
    await b.async_progress(pg["id"], pg["rows"][1]["id"], 1); await settle()
    assert [x[1] for x in played] == ["builtin:dubbelpling", "builtin:klart"], played  # (Full pott!: not the row's too)
    print("event sounds ok")


asyncio.run(main())
