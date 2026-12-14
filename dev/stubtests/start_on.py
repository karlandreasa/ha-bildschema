"""'Show now on' a screen the routine isn't set for: shown there (and only there), the routine's own screens untouched."""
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
        async def async_after_stop(self): pass
    P.objects.update(manager=m, boards=b, screens=Screens())
    m.settings["calendar"] = "calendar.x"
    m.settings["screens"] = [{"id": "tv", "type": "web", "name": "Tv"}, {"id": "hall", "type": "web", "name": "Hall"}]
    await m.async_set_routines([{"name": "R", "screens": ["tv"], "steps": [{"title": "A", "minutes": 5}]}])
    admin = api.Caller(admin=True, token="t", sign=lambda path, ttl: path)
    rid = m.routines[0]["id"]

    async def shows(sid):
        st = await SH.of(P).async_state(sid, lambda i: i, lambda a, c: c)
        return (st.get("routine") or {}).get("name")

    await api.run(P, admin, {"type": "bildschema/start_now", "routine_id": rid, "screens": ["hall"]})
    assert await shows("hall") == "R" and await shows("tv") is None, (await shows("hall"), await shows("tv"))
    await api.run(P, admin, {"type": "bildschema/start_now", "routine_id": rid})  # its own screens again
    assert await shows("tv") == "R" and await shows("hall") == "R"  # (the hall keeps the earlier start)
    await api.run(P, admin, {"type": "bildschema/stop_now", "routine_id": rid})
    assert await shows("tv") is None and await shows("hall") is None
    print("start on ok")

asyncio.run(main())
