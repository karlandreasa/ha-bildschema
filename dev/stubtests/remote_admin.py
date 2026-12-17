"""The remote control: users see only what is shown now (+ pinned); administrators also get a menu of everything,
can show a routine/board (boards on the chosen screens) and close everything."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager
import bildschema_core.showing as SH  # noqa: E402
from bildschema_core import api, control  # noqa: E402


class Screens:
    def __init__(self): self.calls = []; self.pi_on = {}
    def doing(self, sid): return None
    def request(self, sc, action): self.calls.append((sc["id"], action))
    def _screens(self): return [{"id": "tv", "name": "Tv"}, {"id": "pi", "name": "Pi"}]
    def is_showing(self, sc): return True
    def _needed_soon(self, sc): return True
    async def async_after_stop(self): self.calls.append("after_stop")


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    sc = Screens()
    P.objects.update(manager=m, boards=b, screens=sc)
    m.settings["screens"] = [{"id": "tv"}, {"id": "pi"}]
    sign = lambda path, ttl: path  # noqa: E731
    user = api.Caller(admin=False, token="t", sign=sign, user="u1")
    admin = api.Caller(admin=True, token="t", sign=sign, user="a")
    await m.async_set_routines([{"name": "Morgon", "steps": [{"title": "A", "minutes": 5}]}, {"name": "Städa", "agenda": True, "steps": [{"title": "B"}]}])
    await api.run(P, admin, {"type": "bildschema/save_boards", "night": {}, "boards": [
        {"type": "checklist", "title": "Hem", "remote_users": ["u1"], "items": [{"text": "Jacka"}]},
        {"type": "progress", "title": "Läxor", "remote_users": ["u1"], "rows": [{"name": "Matte", "parts": 2}]},
        {"type": "split", "title": "Delad", "left": "b:x", "right": "b:y"}]})
    cl, pg, sp = b.boards
    titles = lambda r: sorted(x["title"] for x in r["checklists"] + r["progress"])  # noqa: E731
    # Nothing shown, nothing pinned: nothing for anyone.
    assert titles(await api.run(P, user, {"type": "bildschema/remote"})) == []
    res = await api.run(P, admin, {"type": "bildschema/remote"})
    assert titles(res) == [] and not (await api.run(P, user, {"type": "bildschema/remote"}))["admin"]
    menu = res["menu"]
    assert menu["busy"] is False
    assert [x["name"] for x in menu["routines"]] == ["Morgon"] and [x["name"] for x in menu["agendas"]] == ["Städa"]
    assert [x["name"] for x in menu["boards"]] == ["Hem", "Läxor"] and [x["name"] for x in menu["splits"]] == ["Delad"]
    # Pinned: always there.
    m.settings["remote_pinned"] = [f"b:{pg['id']}"]
    assert titles(await api.run(P, user, {"type": "bildschema/remote"})) == ["Läxor"]
    # The admin shows the checklist (on its own screens) – now users see it too, once.
    cl["screens"] = ["tv"]
    res = await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"b:{cl['id']}"})
    assert b.overrides == {"screen:tv": cl["id"]} and f"b:{cl['id']}" in res["menu"]["on"] and res["menu"]["busy"], b.overrides
    assert titles(await api.run(P, user, {"type": "bildschema/remote"})) == ["Hem", "Läxor"]
    # A split screen showing the checklist counts as showing it.
    await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"b:{sp['id']}"})
    sp["left"] = f"b:{cl['id']}"
    assert cl["id"] in SH.of(P).shown_ids()
    # A routine: started now.
    await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"r:{m.routines[0]['id']}"})
    assert m.manual and m.manual[0]["routine"] == m.routines[0]["id"], m.manual
    # ... which closed what was shown before (the split screen).
    assert b.overrides == {}, b.overrides
    # A tap on what is shown changes nothing; its ✕ (close) closes it; another item closes the one before.
    await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"r:{m.routines[0]['id']}"})
    assert m.manual
    res = await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"r:{m.routines[0]['id']}", "close": True})
    assert m.manual == [] and f"r:{m.routines[0]['id']}" not in res["menu"]["on"], m.manual
    await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"b:{cl['id']}"})
    await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"r:{m.routines[0]['id']}"})
    assert b.overrides == {} and m.manual
    # Close everything.
    await api.run(P, admin, {"type": "bildschema/remote_close_all"})
    assert m.manual == [] and b.overrides == {}, (m.manual, b.overrides)
    assert (await api.run(P, admin, {"type": "bildschema/remote"}))["menu"]["busy"] is False
    # Users can't.
    try:
        await api.run(P, user, {"type": "bildschema/remote_close_all"}); raise AssertionError("users can't")
    except AssertionError:
        raise
    except Exception:  # noqa: BLE001
        pass
    # Sound effects: the speakers that are on, and playing one.
    played = []
    class Sounds:
        async def async_play_now(self, players, cue, pages): played.append((players, cue["sound"]))
        def fire_event(self, *a): pass
    P.objects["sounds"] = Sounds()
    P.speakers = lambda: [{"id": "media_player.kok", "name": "Kök", "on": True}, {"id": "media_player.tv", "name": "Tv", "on": False}]
    menu = (await api.run(P, admin, {"type": "bildschema/remote"}))["menu"]
    assert menu["speakers"] == [{"id": "media_player.kok", "name": "Kök"}] and any(x["id"] == "builtin:pling" for x in menu["sounds"]), menu
    await api.run(P, admin, {"type": "bildschema/remote_sound", "sound": "builtin:gong", "players": ["media_player.kok"]})
    assert played == [(["media_player.kok"], "builtin:gong")], played
    try:
        await api.run(P, user, {"type": "bildschema/remote_sound", "sound": "builtin:gong", "players": ["media_player.kok"]}); raise AssertionError("users can't")
    except AssertionError:
        raise
    except Exception:  # noqa: BLE001
        pass
    # A TV that should show something but was turned off: "turn on again" (in the screen's queue).
    m.settings["screens"] = [{"id": "tv", "name": "Tv", "type": "webos", "entity": "media_player.tv"}, {"id": "pi", "name": "Pi", "type": "pi"}]
    await api.run(P, admin, {"type": "bildschema/remote_show", "ref": f"b:{cl['id']}"})
    menu = (await api.run(P, admin, {"type": "bildschema/remote"}))["menu"]
    assert [x["id"] for x in menu["screens_off"]] == ["tv"], menu["screens_off"]  # (the Pi's power is not known: not listed)
    await api.run(P, admin, {"type": "bildschema/remote_screen_on", "screen": "tv"})
    assert ("tv", "on") in P.objects["screens"].calls
    print("remote admin ok")


asyncio.run(main())
