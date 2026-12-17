"""The screens' queue: one thing at a time per screen, in order; a newer wish replaces one still waiting, the same
wish is not done twice, and different screens work at the same time."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform  # noqa: E402
import bildschema_core.manager as M, bildschema_core.screens as S  # noqa: E402

log = []
gate = {}


class Screens(S.ScreenControl):
    async def async_run(self, screen, action):
        sid = screen["id"]
        log.append(("start", sid, action))
        assert not any(x for x in log[:-1] if x[0] == "start" and x[1] == sid and ("end", sid, x[2]) not in log[log.index(x):-1]), "overlap"
        await gate.setdefault((sid, action), asyncio.Event()).wait()
        gate.pop((sid, action))
        log.append(("end", sid, action))
        if action == "off":
            raise RuntimeError("no answer")
        return f"{action} done"


async def settle():
    for _ in range(10):
        await asyncio.sleep(0)


def release(sid, action):
    gate.setdefault((sid, action), asyncio.Event()).set()


async def main():
    P = FakePlatform()
    m = M.BildschemaManager(P); await m.async_load()
    s = Screens(P, m)
    tv, hall = {"id": "tv", "type": "webos"}, {"id": "hall", "type": "webos"}
    on1 = s.request(tv, "on"); await settle()
    assert s.doing("tv") == "on" and log == [("start", "tv", "on")]
    on2 = s.request(tv, "on")            # the same as being done: not again
    end1 = s.request(tv, "end")          # waits
    on3 = s.request(tv, "on")            # replaces the waiting "end"
    hall_on = s.request(hall, "on"); await settle()
    assert ("start", "hall", "on") in log  # another screen: at the same time
    assert end1.done() and end1.result()[0] is True and "Ersatt" in end1.result()[1]
    release("tv", "on"); await settle()
    assert on1.result() == (True, "on done") and on2.result() == (True, "on done")
    assert log.count(("start", "tv", "on")) == 2  # on3 waited, then ran (the page may have closed meanwhile)
    release("tv", "on"); await settle()
    assert on3.result() == (True, "on done") and s.doing("tv") is None
    # Errors: in the future and in `last`; async_do raises them.
    off = asyncio.ensure_future(s.async_do(tv, "off")); await settle()
    release("tv", "off"); await settle()
    assert isinstance(off.exception(), Exception) and s.last["tv"]["ok"] is False and "no answer" in s.last["tv"]["text"]
    release("hall", "on"); await settle()
    assert hall_on.result()[0] and s.doing("hall") is None
    print("screen queue ok")


asyncio.run(main())
