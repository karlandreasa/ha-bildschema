"""Split screen: two things at once (a routine + an agenda, two agendas, one of them + scheduled boards) – the one that
started first on the left; at most one routine; off per screen. Each half asks with part=…; the "split" board."""
import asyncio, sys, datetime as dt, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW
import bildschema_core.manager as M, bildschema_core.boards as B

NOW[0] = dt.datetime(2026, 12, 5, 7, 5, tzinfo=dt.timezone.utc)
M.time.time = lambda: NOW[0].timestamp()
U = dt.timezone.utc


def ev(name, h, m, minutes):
    s = dt.datetime(2026, 12, 5, h, m, tzinfo=U)
    return {"summary": name, "start": s.isoformat(), "end": (s + dt.timedelta(minutes=minutes)).isoformat()}


async def main():
    P = FakePlatform()
    m = M.BildschemaManager(P); await m.async_load()
    b = B.BoardManager(P, m); await b.async_load()
    P.objects.update(manager=m, boards=b)
    m.settings.update(calendar="calendar.x", screens=[{"id": "tv", "type": "webos", "entity": "media_player.tv"}, {"id": "pi", "type": "pi", "split": False}])
    await m.async_set_routines([
        {"name": "Morgon", "steps": [{"title": "Vakna", "minutes": 30}]},
        {"name": "Kväll", "steps": [{"title": "Bada", "minutes": 30}]},
        {"name": "Städa", "agenda": True, "steps": [{"title": "Rummet"}]},
        {"name": "Handla", "agenda": True, "steps": [{"title": "Mjölk"}]}])
    rid = {r["name"]: r["id"] for r in m.routines}

    async def state(screen=None, part=None, key="http:full"):
        m._events_at = float("-inf")
        st = await m.async_display_state(lambda i: i, screen_id=screen,
                                         routine_only=None if part is None else (part[2:] if part.startswith("r:") else ""))
        await b.async_apply(st, key, lambda i: i, lambda *a: "", part=part, screen_id=screen)
        return st

    # Only one thing: no split.
    P.events = [ev("Morgon", 7, 0, 30)]
    assert "split" not in await state()
    # Routine (07:00) + agenda (07:03): routine on the left.
    P.events = [ev("Morgon", 7, 0, 30), ev("Städa", 7, 3, 60)]
    st = await state("tv")
    assert st["split"] == {"parts": [f"r:{rid['Morgon']}", f"r:{rid['Städa']}"], "ratio": 50} and st["routine"] is None, st.get("split")
    assert "split" not in await state("pi")  # turned off for this screen
    # The halves: each only its own.
    left = await state("tv", f"r:{rid['Morgon']}")
    right = await state("tv", f"r:{rid['Städa']}")
    assert left["routine"]["name"] == "Morgon" and right["routine"]["name"] == "Städa" and "split" not in left
    # Two routines: only one (as before) – no split.
    P.events = [ev("Morgon", 7, 0, 30), ev("Kväll", 7, 2, 30)]
    assert "split" not in await state()
    # Two agendas: the earlier on the left.
    P.events = [ev("Handla", 7, 4, 60), ev("Städa", 6, 50, 60)]
    assert (await state())["split"]["parts"] == [f"r:{rid['Städa']}", f"r:{rid['Handla']}"]
    # An agenda + boards on a schedule (from 07:00): the boards on the left; "when no routine" boards don't split.
    await b.async_set([{"type": "checklist", "title": "Hem", "items": [{"text": "Jacka"}]},
                       {"type": "split", "title": "Delad", "left": f"r:{rid['Städa']}", "right": "b:x", "ratio": 60, "right_size": 2}],
                      {"screen:tv": {"mode": "schedule", "boards": [], "schedule": [{"days": [], "from": "07:00", "to": "09:00"}]}}, {})
    cl, sp = b.boards
    b.places["screen:tv"]["boards"] = [cl["id"]]
    P.events = [ev("Handla", 7, 4, 60)]
    st = await state("tv", key="screen:tv")
    assert st["split"]["parts"] == ["boards", f"r:{rid['Handla']}"], st.get("split")
    half = await state("tv", "boards", key="screen:tv")
    assert half["routine"] is None and half["board"]["list"][0]["title"] == "Hem", half
    b.places["screen:tv"]["mode"] = "idle"
    assert "split" not in await state("tv", key="screen:tv")
    # The split board.
    j = await b._board_json(sp, lambda i: i, lambda *a: "")
    assert j == {"id": sp["id"], "type": "split", "title": "Delad", "parts": [f"r:{rid['Städa']}", "b:x"], "names": ["Städa", ""], "ratio": 60,
                 "scale": None, "scale_split": None, "scales": [None, {"w": 80, "h": 80}]}, j
    one = await state(part=f"b:{cl['id']}")
    assert one["board"]["list"][0]["id"] == cl["id"] and one["routine"] is None
    print("split ok")


asyncio.run(main())
