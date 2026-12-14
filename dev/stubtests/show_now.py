""""Show now" wins over a routine (or untimed routine) that was already running at the place – also a split screen
board – and is ended by a routine that begins later."""
import asyncio, sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW  # noqa: E402
import datetime as dt  # noqa: E402
time.time = lambda: NOW[0].timestamp()  # one clock for everything
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager  # noqa: E402
import bildschema_core.showing as SH  # noqa: E402


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    P.objects.update(manager=m, boards=b)
    m.settings["screens"] = [{"id": "tv", "type": "webos", "entity": "media_player.tv"}]
    await m.async_set_routines([{"name": "Lördag", "agenda": True, "steps": [{"title": "A"}]},
                                {"name": "Morgon", "steps": [{"title": "Vakna", "minutes": 10}], "show_before": {"tv": 10}}])
    lordag, morgon = m.routines
    await b.async_set([{"type": "checklist", "title": "Hem", "items": [{"text": "A"}]},
                       {"type": "split", "title": "Delad", "left": "b:x", "right": "b:y"}], {})
    cl, sp = b.boards
    sh = SH.of(P)
    state = lambda: sh.async_state("tv", lambda i: i, lambda a, c: c)  # noqa: E731
    await m.async_start_now(lordag["id"])  # already running when "show now" is pressed
    key = "screen:tv"
    b.override_at[key] = 0
    await b.async_show(key, sp["id"])
    st = await state()
    assert st["routine"] is None and st["board"]["list"][0]["type"] == "split" and b.overrides.get(key) == sp["id"], st
    # A routine shown before it starts (countdown) does not end it …
    start = NOW[0] + dt.timedelta(minutes=5)
    P.events = [{"summary": "Morgon", "start": start.isoformat(), "end": (start + dt.timedelta(minutes=10)).isoformat()}]
    m.settings["calendar"] = "calendar.x"; m._events_at = float("-inf")
    st = await state()
    assert st["board"]["list"][0]["type"] == "split" and st["routine"] is None, st
    # … but a routine that begins after the press does (and "tidy" forgets the press).
    NOW[0] += dt.timedelta(seconds=5)
    await m.async_start_now(morgon["id"])
    st = await state()
    assert st["routine"]["name"] == "Morgon" and "board" not in st, st
    await sh.tidy()
    assert key not in b.overrides
    # Kept across a restart (when it was pressed).
    await b.async_show(key, cl["id"])
    b2 = BoardManager(P, m); await b2.async_load()
    assert b2.override_at.get(key) == b.override_at[key]
    print("ok")

asyncio.run(main())
