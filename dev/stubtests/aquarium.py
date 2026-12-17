"""The aquarium board: a new board gets the default fish; the fish and layout survive save_boards; board_aquarium
adds/changes/removes fish and gives a new layout; "Full pott!" gives at most one fish a week, waiting until the
aquarium is shown (then dropped in 20 s later)."""
import asyncio, sys, pathlib
from datetime import datetime, timedelta, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager  # noqa: E402
from bildschema_core import api, aquarium, boards as boards_mod  # noqa: E402
from bildschema_core.errors import BildschemaError  # noqa: E402


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    P.objects.update(manager=m, boards=b)
    admin = api.Caller(admin=True, token="t", sign=lambda p, t: p, user="a")
    run = lambda msg: api.run(P, admin, msg)  # noqa: E731
    await run({"type": "bildschema/save_boards", "places": {}, "night": {}, "boards": [
        {"type": "aquarium", "title": "Akvarium", "feed": 10, "lamp": False},
        {"type": "progress", "title": "Läxor", "rows": [{"name": "Matte", "parts": 1}]}]})
    aq, pg = b.boards
    kinds = sorted(f["kind"] for f in aq["fish"])
    assert kinds == sorted(["tetra"] * 4 + ["angel", "guppy", "eel", "catfish"]), kinds
    assert aq["feed"] == 10 and aq["lamp"] is False and aq["cap"] is True and aq["castle"] is True and aq["seed"]
    # Saving again (the panel doesn't send the fish) keeps them, and the layout.
    seed, n = aq["seed"], len(aq["fish"])
    res = await run({"type": "bildschema/save_boards", "places": {}, "night": {}, "boards": [
        {"id": aq["id"], "type": "aquarium", "title": "Akvarium", "fish": [], "seed": 1}, {"id": pg["id"], "type": "progress", "title": "Läxor", "rows": pg["rows"]}]})
    aq, pg = b.boards
    assert len(aq["fish"]) == n and aq["seed"] == seed and aq["feed"] == 20  # (settings: what was sent, else defaults)
    # Add (random, or made to taste), change, remove, new layout.
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "add"})
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "add", "fish": {"kind": "discus", "pattern": 4, "c1": "#ff0000", "name": "Röd"}})
    red = aq["fish"][-1]
    assert red["kind"] == "discus" and red["pattern"] == 4 and red["c1"] == "#ff0000" and red["name"] == "Röd" and len(aq["fish"]) == n + 2
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "update", "fish": {"id": red["id"], "c2": "#00ff00", "size": 1.3, "name": "Grön"}})
    red = next(f for f in aq["fish"] if f["id"] == red["id"])
    assert red["c2"] == "#00ff00" and red["size"] == 1.3 and red["name"] == "Grön" and red["c1"] == "#ff0000"
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "update", "fish": {"id": red["id"], "count": 5}})
    red = next(f for f in aq["fish"] if f["id"] == red["id"])
    assert red["count"] == 5 and aquarium.board_json(aq)["fish"][-1]["count"] == 5
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "remove", "fish": {"id": red["id"]}})
    assert all(f["id"] != red["id"] for f in aq["fish"])
    # A new place for one thing (0.0.146): counted per thing, kept when the panel saves, gone with a new tank.
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "move", "item": "bun"})
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "move", "item": "bun"})
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "move", "item": "castle"})
    aq = next(x for x in b.boards if x["id"] == aq["id"])
    assert aq["moves"] == {"bun": 2, "castle": 1} and aquarium.board_json(aq)["moves"] == {"bun": 2, "castle": 1}
    await b.async_set([{**x, "moves": None} if x["id"] == aq["id"] else x for x in b.boards], {})
    aq = next(x for x in b.boards if x["id"] == aq["id"])
    assert aq["moves"] == {"bun": 2, "castle": 1}, aq.get("moves")
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "new_tank"})
    assert aq["seed"] != seed and len(aq["fish"]) == n + 1 and aq["moves"] == {}
    try:
        await run({"type": "bildschema/board_aquarium", "board": pg["id"], "action": "add"}); raise AssertionError
    except BildschemaError:
        pass
    # Full pott! (not shown): a fish waits; a second Full pott the same week gives none.
    n = len(aq["fish"])
    await b.async_progress(pg["id"], pg["rows"][0]["id"], 1)
    assert pg["pot"] == 1 and len(aq["fish"]) == n + 1 and aq["fish"][-1]["arrive"] == "pending", (pg["pot"], len(aq["fish"]), n, aq["fish"][-1]["arrive"], aq.get("last_week"))
    await b.async_progress_reset(pg["id"], pg["rows"][0]["id"])
    await b.async_progress(pg["id"], pg["rows"][0]["id"], 1)
    assert pg["pot"] == 2 and len(aq["fish"]) == n + 1
    # The aquarium starts being shown: the waiting fish is dropped in 20 s later.
    b.overrides["screen:tv"] = aq["id"]
    b._check_shown()
    await asyncio.sleep(0)
    arr = aq["fish"][-1]["arrive"]
    assert isinstance(arr, int), arr
    # Closed again before the 20 s: it waits for the next time (dropped in from above then).
    del b.overrides["screen:tv"]
    b._check_shown()
    assert aq["fish"][-1]["arrive"] == "pending"
    b.overrides["screen:tv"] = aq["id"]
    b._check_shown()
    await asyncio.sleep(0)
    arr = aq["fish"][-1]["arrive"]
    assert isinstance(arr, int), arr
    # The display gets the fish with born/arrive (no ages that change by themselves).
    js = await b._board_json(aq, lambda i: i, lambda a, c: c)
    assert js["type"] == "aquarium" and len(js["fish"]) == n + 1 and js["fish"][-1]["arrive"] == arr and "name" not in js["fish"][0]
    # Next week, shown: dropped in right away (20 s later).
    aq["last_week"] = "2000-W01"
    await b.async_progress_reset(pg["id"], pg["rows"][0]["id"])
    await b.async_progress(pg["id"], pg["rows"][0]["id"], 1)
    assert len(aq["fish"]) == n + 2 and isinstance(aq["fish"][-1]["arrive"], int)
    # Undo (the remote control, within two minutes): the fish goes again and the week's fish is free.
    await b.async_progress_undo(pg["id"])
    assert len(aq["fish"]) == n + 1 and aq["last_week"] == "2000-W01" and pg["pot"] == 2
    await b.async_progress(pg["id"], pg["rows"][0]["id"], 1)
    assert len(aq["fish"]) == n + 2
    # The week key.
    assert aquarium.week_key(datetime(2026, 12, 11, tzinfo=timezone.utc)) == "2026-W50"
    # The fish keep their kinds/patterns valid whatever is sent.
    # From a file (Download in the panel): the fish with their age, the look and the things' places.
    aq = b.boards[0]
    saved = {"fish": [{**aq["fish"][0], "born": 123}, {**aq["fish"][0], "born": 456}], "seed": 777, "moves": {"cap": 2, "bad": 1}, "planted": 999}
    await run({"type": "bildschema/board_aquarium_restore", "board": aq["id"], "data": saved})
    aq = b.boards[0]
    assert [f["born"] for f in aq["fish"]] == [123, 456] and len({f["id"] for f in aq["fish"]}) == 2, aq["fish"]
    assert aq["seed"] == 777 and aq["moves"] == {"cap": 2} and aq["planted"] == 999
    f = aquarium.clean_fish({"kind": "shark", "pattern": 99, "c1": "red", "size": 9})
    assert f["kind"] == "tetra" and f["pattern"] == 7 and f["c1"] == "#d08030" and f["size"] == 1.4
    print("ok")

asyncio.run(main())
