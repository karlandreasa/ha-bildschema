"""What the display page shows of a routine (0.0.140): both parts, all steps or only the current step – for timed and
untimed routines; the older "only the list" of untimed routines (and its default under Appearance) is still read."""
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
    assert d({"name": "R", "agenda": True, "list_only": True}) == "list"
    assert d({"name": "R", "agenda": True, "list_only": None}) == "both"
    m.settings["agenda_list_only"] = True
    assert d({"name": "R", "agenda": True}) == "list"
    assert d({"name": "R", "agenda": True, "list_only": False}) == "both"
    assert d({"name": "R"}) == "both"  # timed routines never had "only the list"
    assert d({"name": "R", "agenda": True, "display": "both"}) == "both"
    print("routine_display OK")

asyncio.run(main())
