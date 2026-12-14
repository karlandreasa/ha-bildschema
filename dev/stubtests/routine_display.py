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
    print("routine_display OK")

asyncio.run(main())
