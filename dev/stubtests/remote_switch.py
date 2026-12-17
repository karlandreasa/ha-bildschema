"""The remote control's Visa: switching from one board to another on a TV keeps the TV on (the new one is shown
first, then the old one closed – the screen is needed, so it is not put back in between)."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW  # noqa: E402
import bildschema_core.manager as M  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager  # noqa: E402
from bildschema_core.screens import ScreenControl  # noqa: E402
from bildschema_core import api  # noqa: E402

asked = []
M.time.time = lambda: NOW[0].timestamp()  # (routines started by hand: the same clock as the test's)


class Screens(ScreenControl):
    def request(self, screen, action):
        asked.append((screen["id"], action))
        fut = asyncio.get_running_loop().create_future()
        fut.set_result((True, ""))
        if action == "on":
            self.snap[screen["id"]] = {"was_on": False}
        else:
            self.snap.pop(screen["id"], None)
        return fut


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    s = Screens(P, m)
    P.objects.update(manager=m, boards=b, screens=s)
    m.settings["screens"] = [{"id": "tv", "name": "Tv", "type": "webos", "entity": "media_player.tv"}]
    await b.async_set([{"type": "checklist", "title": "Hem", "items": [{"text": "Jacka"}]},
                       {"type": "highscore", "title": "Poäng", "rows": [{"name": "A", "score": 1}]}], {})
    one, two = b.boards
    admin = api.Caller(admin=True, token="t", sign=lambda p, t: p, user="a")
    await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"b:{one['id']}"})
    await asyncio.sleep(0)
    assert asked == [("tv", "on")], asked
    await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"b:{two['id']}"})
    for _ in range(5):
        await asyncio.sleep(0)
    assert ("tv", "end") not in asked and b.overrides == {"screen:tv": two["id"]}, (asked, b.overrides)
    # Its ✕: now the TV is put back.
    await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"b:{two['id']}", "close": True})
    for _ in range(5):
        await asyncio.sleep(0)
    assert asked[-1] == ("tv", "end") and b.overrides == {}, asked
    # Routines too: board -> routine -> another routine -> board, the TV stays on all the way.
    m.settings["calendar"] = "calendar.x"
    await m.async_set_routines([{"name": "R1", "screens": ["tv"], "steps": [{"title": "A", "minutes": 5}]},
                                {"name": "R2", "screens": ["tv"], "steps": [{"title": "B", "minutes": 5}]}])
    r1, r2 = m.routines
    asked.clear()
    for ref in (f"b:{one['id']}", f"r:{r1['id']}", f"r:{r2['id']}", f"b:{two['id']}"):
        await api.run(P, admin, {"type": "bildschema/remote_show", "ref": ref})
        for _ in range(5):
            await asyncio.sleep(0)
        await asyncio.sleep(1.1)  # (after_stop waits a second)
    assert ("tv", "end") not in asked, asked
    assert b.overrides == {"screen:tv": two["id"]} and m.manual == [], (b.overrides, m.manual)
    print("remote switch ok")


asyncio.run(main())
