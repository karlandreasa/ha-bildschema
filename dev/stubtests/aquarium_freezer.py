"""The aquarium's freezer: more fish than "max_fish" (copies counted) puts the oldest (not "keep") in the freezer –
when one is added, and at "Full pott!" (undoing it takes it out again). Frozen fish keep everything, their age stands
still, and only just frozen ones go to the display pages. Reviving raises the maximum when the tank is full."""
import asyncio, sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager  # noqa: E402
from bildschema_core import api, aquarium  # noqa: E402


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    P.objects.update(manager=m, boards=b)
    admin = api.Caller(admin=True, token="t", sign=lambda p, t: p, user="a")
    run = lambda msg: api.run(P, admin, msg)  # noqa: E731
    await run({"type": "bildschema/save_boards", "night": {}, "boards": [
        {"type": "aquarium", "title": "Akvarium", "max_fish": 8},
        {"type": "progress", "title": "Läxor", "rows": [{"name": "Matte", "parts": 1}]}]})
    aq, pg = b.boards
    assert aquarium.count(aq["fish"]) == 8 and aq["max_fish"] == 8
    for k, f in enumerate(aq["fish"]):
        f["born"] = 1000 + k  # the first is the oldest
    oldest, second = aq["fish"][0]["id"], aq["fish"][1]["id"]
    # A fish too many: the oldest goes into the freezer (a kept one is skipped).
    aq["fish"][0]["keep"] = True
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "add", "fish": {"kind": "guppy", "name": "Ny"}})
    frozen = [f for f in aq["fish"] if f.get("frozen")]
    assert [f["id"] for f in frozen] == [second] and aquarium.count(aq["fish"]) == 8, frozen
    # "keep" survives an update from the panel (and can be turned off).
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "update", "fish": {"id": oldest, "name": "Kvar", "keep": True}})
    assert aq["fish"][0]["keep"] and aq["fish"][0]["name"] == "Kvar"
    # The display page: frozen fish only just after (they swim out of sight).
    ids = [f["id"] for f in aquarium.board_json(aq)["fish"]]
    assert second in ids
    frozen[0]["frozen"] -= aquarium.FROZEN_SHOWN_MS + 1
    assert second not in [f["id"] for f in aquarium.board_json(aq)["fish"]]
    # Reviving: age stood still (born moved on by the time in the freezer); the full tank gets room (max 9).
    born, was = frozen[0]["born"], frozen[0]["frozen"]
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "revive", "fish": {"id": second}})
    f2 = next(f for f in aq["fish"] if f["id"] == second)
    assert "frozen" not in f2 and f2["born"] >= born + (time.time() * 1000 - was) - 50 and f2["arrive"] == "pending"
    assert aq["max_fish"] == 9 and aquarium.count(aq["fish"]) == 9
    # By hand into the freezer, and the settings (max_fish) survive Save; the frozen stay frozen.
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "freeze", "fish": {"id": second}})
    await run({"type": "bildschema/save_boards", "night": {}, "boards": [dict(aq, fish=[]), pg]})
    aq = b.boards[0]
    assert aq["max_fish"] == 9 and next(f for f in aq["fish"] if f["id"] == second).get("frozen")
    # "Full pott!" with a full tank: the new fish comes, the oldest not kept goes into the freezer; undo takes it out.
    await run({"type": "bildschema/board_aquarium", "board": aq["id"], "action": "revive", "fish": {"id": second}})  # 9 of 9
    third = sorted((f for f in aq["fish"] if not f.get("keep") and not f.get("frozen")), key=lambda f: f["born"])[0]["id"]
    await b.async_progress(pg["id"], pg["rows"][0]["id"], 1)
    assert next(f for f in aq["fish"] if f["id"] == third).get("frozen") and aquarium.count(aq["fish"]) == 9
    await b.async_progress_undo(pg["id"])
    assert not next(f for f in aq["fish"] if f["id"] == third).get("frozen") and aquarium.count(aq["fish"]) == 9
    print("aquarium freezer ok")


asyncio.run(main())
