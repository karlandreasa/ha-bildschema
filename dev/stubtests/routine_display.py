"""What the display page shows of a routine (0.0.140): both parts, all steps or only the current step – for timed and
untimed routines (older "only the list" settings are moved to display "list" by the migration, see migration.py)."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    d = m.routine_display
    assert d({"name": "R"}) == "both"
    assert d({"name": "R", "display": "now"}) == "now"
    assert d({"name": "R", "agenda": True, "display": "list"}) == "list"
    assert d({"name": "R", "display": "odd"}) == "both"
    assert d({"name": "R", "agenda": True, "display": "both"}) == "both"
    # 0.0.159: the panel's editor previews the routine as edited (not saved), with a step pointed at.
    img = lambda i: f"/img/{i}"
    draft = {"id": "x", "name": "Utkast", "display": "now", "steps": [{"id": "a", "title": "A", "minutes": 5}, {"id": "b", "title": "B", "minutes": 3}]}
    st = await m.async_display_state(img, preview={"routine": "x", "position": 301, "draft": draft})
    assert st["routine"]["name"] == "Utkast" and [s["title"] for s in st["routine"]["steps"]] == ["A", "B"], st["routine"]
    assert st["routine"]["display"] == "now" and "focus" not in st["routine"]
    ag = {**draft, "agenda": True}
    st = await m.async_display_state(img, preview={"routine": "x", "position": 0, "draft": ag, "step": 1})
    assert st["routine"]["agenda"] and st["routine"]["focus"] == 1
    assert not m.routine("x")  # nothing saved
    print("routine_display OK")

asyncio.run(main())
