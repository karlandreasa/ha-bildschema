""""Show now" wins over a routine (or untimed routine) that was already running at the place – also a split screen
board – and is ended by a routine that begins later."""
import asyncio, sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager  # noqa: E402


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    P.objects.update(manager=m, boards=b)
    await b.async_set([{"type": "checklist", "title": "Hem", "items": [{"text": "A"}]},
                       {"type": "split", "title": "Delad", "left": "b:x", "right": "b:y"}], {}, {})
    cl, sp = b.boards
    now = int(time.time() * 1000)
    running = {"id": "r1", "name": "Lördag", "agenda": True, "start": now - 3600000, "steps": [{"minutes": 1}]}
    key = "screen:tv"
    await b.async_show(key, sp["id"])
    st = {"now": now, "routine": dict(running)}
    await b.async_apply(st, key, lambda i: i, lambda a, c: c, screen_id="tv")
    await asyncio.sleep(0)
    assert st["routine"] is None and st["board"]["list"][0]["type"] == "split" and b.overrides.get(key) == sp["id"], st
    # A routine that begins after "show now" ends it.
    later = {**running, "start": now + 60000}
    st = {"now": now + 61000, "routine": later}
    await b.async_apply(st, key, lambda i: i, lambda a, c: c, screen_id="tv")
    await asyncio.sleep(0)
    assert key not in b.overrides and st["routine"] is later, st
    # Kept across a restart (when it was pressed).
    await b.async_show(key, cl["id"])
    b2 = BoardManager(P, m); await b2.async_load()
    assert b2.override_at.get(key) == b.override_at[key]
    print("ok")

asyncio.run(main())
