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
    m.settings["screens"][0]["no_clock"] = ["full"]
    assert (await st(None))["clock_view"]["clock"]["on"] is False and (await st("now"))["clock_view"]["clock"]["on"] is True
    print("no clock ok")


asyncio.run(main())
