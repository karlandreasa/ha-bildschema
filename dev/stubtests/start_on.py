"""'Show now on' a screen the routine isn't set for: shown there (and only there), the routine's own screens untouched.
0.0.163: everything through "show" / "stop" (routines and boards: own screens, chosen screens, any, everything)."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import time  # noqa: E402
from fakeplatform import FakePlatform, NOW  # noqa: E402
time.time = lambda: NOW[0].timestamp()  # one clock for everything
from bildschema_core import api  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager  # noqa: E402
import bildschema_core.showing as SH  # noqa: E402


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    class Screens:
        last = {}; seen = {}; public_key = ""
        def doing(self, sid): return None
        async def async_after_stop(self): pass
        def is_showing(self, sc): return True
        def _needed_soon(self, sc): return True
        def _screens(self): return m.settings["screens"]
    P.objects.update(manager=m, boards=b, screens=Screens())
    m.settings["calendar"] = "calendar.x"
    m.settings["screens"] = [{"id": "tv", "type": "web", "name": "Tv"}, {"id": "hall", "type": "web", "name": "Hall"}]
    await m.async_set_routines([{"name": "R", "screens": ["tv"], "steps": [{"title": "A", "minutes": 5}]}])
    admin = api.Caller(admin=True, token="t", sign=lambda path, ttl: path)
    rid = m.routines[0]["id"]

    async def shows(sid):
        st = await SH.of(P).async_state(sid, lambda i: i, lambda a, c: c)
        return (st.get("routine") or {}).get("name")

    await api.run(P, admin, {"type": "bildschema/show", "ref": f"r:{rid}", "screens": ["hall"]})
    assert await shows("hall") == "R" and await shows("tv") is None, (await shows("hall"), await shows("tv"))
    await api.run(P, admin, {"type": "bildschema/show", "ref": f"r:{rid}"})  # its own screens again
    assert await shows("tv") == "R" and await shows("hall") == "R"  # (the hall keeps the earlier start)
    await api.run(P, admin, {"type": "bildschema/stop", "ref": f"r:{rid}"})
    assert await shows("tv") is None and await shows("hall") is None
    # Boards: own (calendar) screens, given screens, stop one board, stop any board on a screen, stop everything.
    await b.async_set([{"type": "highscore", "title": "H", "rows": [], "screens": ["hall"]}, {"type": "checklist", "title": "C", "items": []}], b.night)
    h, c = b.boards[0]["id"], b.boards[1]["id"]
    await api.run(P, admin, {"type": "bildschema/show", "ref": f"b:{h}"})
    assert b.overrides == {"screen:hall": h}, b.overrides
    await api.run(P, admin, {"type": "bildschema/show", "ref": f"b:{c}", "screens": ["tv"]})
    await api.run(P, admin, {"type": "bildschema/stop", "ref": f"b:{h}"})
    assert b.overrides == {"screen:tv": c}, b.overrides
    await api.run(P, admin, {"type": "bildschema/show", "ref": f"b:{h}", "screens": ["hall"]})
    await api.run(P, admin, {"type": "bildschema/stop", "ref": "b:", "screens": ["tv"]})
    assert b.overrides == {"screen:hall": h}, b.overrides
    await api.run(P, admin, {"type": "bildschema/show", "ref": f"r:{rid}"})
    await api.run(P, admin, {"type": "bildschema/stop"})
    assert b.overrides == {} and await shows("tv") is None
    await api.run(P, admin, {"type": "bildschema/show", "ref": f"b:{c}"})  # (no calendar screens = all screens)
    assert set(b.overrides) == {"screen:tv", "screen:hall"}
    print("start on ok")

asyncio.run(main())
