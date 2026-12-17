"""A screen's address without the clock (screen["no_clock"]: "full" | "timeline" | "now"): the page's clock is off
there – also with a board or a split screen – and on at the screen's other addresses."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager  # noqa: E402
import bildschema_core.showing as SH  # noqa: E402


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    P.objects.update(manager=m, boards=b)
    m.settings["screens"] = [{"id": "dak", "type": "https", "name": "DAKboard", "views": ["now"], "no_clock": ["now"]}]
    await b.async_set([{"type": "checklist", "title": "Hem", "items": [{"text": "Jacka"}]}], {})
    await b.async_show("screen:dak", b.boards[0]["id"])
    st = lambda view: SH.of(P).async_state("dak", lambda i: i, lambda a, c: c, url_view=view)  # noqa: E731
    assert (await st("now"))["clock_view"]["clock"]["on"] is False
    assert (await st(None))["clock_view"]["clock"]["on"] is True
    # A routine, and nothing at all (the idle page): no clock there either.
    await m.async_set_routines([{"name": "R", "screens": ["dak"], "steps": [{"title": "A", "minutes": 5}]}])
    await m.async_start_now(m.routines[0]["id"])
    assert (await st("now"))["clock_view"]["clock"]["on"] is False
    await m.async_stop_now(None)
    b.overrides.clear()
    idle = await st("now")
    assert idle["clock_view"]["clock"]["on"] is False and not idle.get("routine") and not idle.get("board"), idle
    assert (await st(None))["clock_view"] is None  # (the whole page: as before)
    m.settings["screens"][0]["no_clock"] = ["full"]
    await b.async_show("screen:dak", b.boards[0]["id"])
    assert (await st(None))["clock_view"]["clock"]["on"] is False and (await st("now"))["clock_view"]["clock"]["on"] is True
    print("no clock ok")


asyncio.run(main())
