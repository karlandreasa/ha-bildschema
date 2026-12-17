"""Progress board (homework): parts filled from the remote control, weekly reset on the row's weekday – a full
row earns a trophy (x2, x3 …), a manual reset never does; changing the reset day starts afresh."""
import asyncio, datetime as dt, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager as Boards  # noqa: E402
from bildschema_core import api  # noqa: E402


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = Boards(P, m); await b.async_load()
    P.objects.update(manager=m, boards=b)
    user = api.Caller(admin=False, token="t2", sign=lambda path, ttl: path, user="u1")
    admin = api.Caller(admin=True, token="t1", sign=lambda path, ttl: path)
    run = lambda c, msg: api.run(P, c, msg)  # noqa: E731
    # Thursday 2026-12-10, 12:00 (UTC); maths resets on Fridays at 03:00, Swedish has no weekday.
    NOW[0] = dt.datetime(2026, 12, 10, 12, 0, tzinfo=dt.timezone.utc)
    await run(admin, {"type": "bildschema/save_boards", "night": {}, "boards": [{"type": "progress", "title": "Läxor", "remote_users": ["u1"], "rows": [
        {"name": "Matte", "parts": 3, "reset_day": 4, "reset_time": "03:00"}, {"name": "Svenska", "parts": 2, "reset_day": None}]}]})
    bd = b.boards[0]; ma, sv = bd["rows"]
    m.settings["remote_pinned"] = [f"b:{bd['id']}"]
    await b._tick()
    assert ma["last_reset"] and ma["filled"] == 0
    for _ in range(4):  # the fourth is past full
        res = await run(user, {"type": "bildschema/remote_progress", "board": bd["id"], "row": ma["id"], "delta": 1})
    assert ma["filled"] == 3 and res["progress"][0]["rows"][0]["filled"] == 3, res
    assert ma["trophies"] == 1  # a trophy as soon as the row is full (not again past full)
    await run(user, {"type": "bildschema/remote_progress", "board": bd["id"], "row": sv["id"], "delta": 1})
    try:
        await run(user, {"type": "bildschema/board_progress", "board": bd["id"], "row": sv["id"], "action": "reset"})
        raise AssertionError("users can't reset")
    except Exception as err:  # noqa: BLE001
        assert "AssertionError" not in type(err).__name__
    # Saving the board from the panel keeps what was filled in.
    await run(admin, {"type": "bildschema/save_boards", "places": {}, "night": {}, "boards": [{**bd, "rows": [dict(r, filled=0) for r in bd["rows"]]}]})
    bd = b.boards[0]; ma, sv = bd["rows"]
    assert ma["filled"] == 3 and sv["filled"] == 1, bd
    # Friday 03:01: maths emptied (the trophy came when it became full). Swedish (no weekday) untouched.
    NOW[0] = dt.datetime(2026, 12, 11, 3, 1, tzinfo=dt.timezone.utc)
    await b._tick()
    assert (ma["filled"], ma["trophies"], sv["filled"], sv.get("trophies", 0)) == (0, 1, 1, 0), bd
    # Next week, not full: emptied. Then full again: x2 at once, and the reset doesn't add one.
    await b.async_progress(bd["id"], ma["id"], 1)
    NOW[0] = dt.datetime(2026, 12, 18, 3, 5, tzinfo=dt.timezone.utc)
    await b._tick()
    assert (ma["filled"], ma["trophies"]) == (0, 1)
    for _ in range(3):
        await b.async_progress(bd["id"], ma["id"], 1)
    assert ma["trophies"] == 2
    NOW[0] = dt.datetime(2026, 12, 25, 3, 0, tzinfo=dt.timezone.utc)
    await b._tick()
    assert (ma["filled"], ma["trophies"]) == (0, 2)
    # By hand: emptied, no trophy; trophies can be added and removed in the settings.
    for _ in range(3):
        await b.async_progress(bd["id"], ma["id"], 1)
    await run(admin, {"type": "bildschema/board_progress", "board": bd["id"], "row": ma["id"], "action": "reset"})
    await run(admin, {"type": "bildschema/board_progress", "board": bd["id"], "row": sv["id"], "action": "trophy_add"})
    assert (ma["filled"], ma["trophies"], sv["trophies"]) == (0, 3, 1)
    # Another weekday: nothing happens right away.
    for _ in range(3):
        await b.async_progress(bd["id"], ma["id"], 1)
    await run(admin, {"type": "bildschema/save_boards", "places": {}, "night": {}, "boards": [
        {**bd, "rows": [dict(r, reset_day=2) if r["name"] == "Matte" else r for r in bd["rows"]]}]})
    bd = b.boards[0]; ma = bd["rows"][0]
    await b._tick()
    assert (ma["filled"], ma["trophies"]) == (3, 4), ma
    st = await b._board_json(bd, lambda i: i, lambda *a: "")
    assert st["rows"][0] == {"id": ma["id"], "name": "Matte", "parts": 3, "filled": 3, "trophies": 4}, st
    # "Full pott!": every row (also those without a weekday) full at once -> at once. Then the board is done:
    # no +/− until new homework, only "Undo" for two minutes.
    assert bd.get("pot", 0) == 0 and sv["filled"] == 1
    t0 = sv["trophies"]
    await b.async_progress(bd["id"], ma["id"], -1)  # a "−" on a full row takes its trophy back …
    assert ma["trophies"] == 3 and ma["filled"] == 2
    await b.async_progress(bd["id"], ma["id"], 1)  # … and full again gives it again
    assert ma["trophies"] == 4
    await b.async_progress(bd["id"], sv["id"], 1)  # Svenska 2/2, Matte 3/3
    assert bd["pot"] == 1 and sv["trophies"] == t0 + 1 and bd["pot_undo"]["row"] == sv["id"], bd
    res = await run(user, {"type": "bildschema/remote"})
    assert res["progress"][0]["done"] and res["progress"][0]["undo"] > 0, res
    await b.async_progress(bd["id"], ma["id"], -1)  # done: nothing
    assert ma["filled"] == 3 and bd["pot"] == 1
    # Undo: the last part, its trophy and the "Full pott!" back; +/− again, no undo.
    res = await run(user, {"type": "bildschema/remote_progress_undo", "board": bd["id"]})
    assert (sv["filled"], sv["trophies"], bd["pot"]) == (1, t0, 0) and not res["progress"][0]["done"] and "pot_undo" not in bd, bd
    await b.async_progress(bd["id"], sv["id"], 1)
    assert bd["pot"] == 1
    # Too late after two minutes.
    bd["pot_undo"]["at"] -= 121000
    assert (await run(user, {"type": "bildschema/remote"}))["progress"][0]["undo"] == 0
    try:
        await run(user, {"type": "bildschema/remote_progress_undo", "board": bd["id"]}); raise AssertionError("too late")
    except AssertionError:
        raise
    except Exception:  # noqa: BLE001
        pass
    assert bd["pot"] == 1
    await b.async_pot(bd["id"], 1)  # (as before this test's next part)
    await run(admin, {"type": "bildschema/board_progress", "board": bd["id"], "row": sv["id"], "action": "reset"})
    for _ in range(2):
        await b.async_progress(bd["id"], sv["id"], 1)
    assert bd["pot"] == 3
    await run(admin, {"type": "bildschema/board_progress", "board": bd["id"], "action": "pot_remove"})
    res = await run(user, {"type": "bildschema/remote", })
    assert bd["pot"] == 2 and res["progress"][0]["pot"] == 2, res
    await run(admin, {"type": "bildschema/save_boards", "places": {}, "night": {}, "boards": [dict(bd, pot=0, pot_ready=False)]})
    bd = b.boards[0]
    assert bd["pot"] == 2 and "pot_ready" not in bd
    st = await b._board_json(bd, lambda i: i, lambda *a: "")
    print("progress board ok:", [(r["name"], r["filled"], r["trophies"]) for r in st["rows"]])


asyncio.run(main())
