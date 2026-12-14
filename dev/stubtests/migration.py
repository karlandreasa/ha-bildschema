"""The data from 0.0.148 made into today's form (0.0.149): the full page and the https page become screens, each
screen gets one board, boards by the calendar get screens, the old leftovers go – once."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import DISK, FakePlatform  # noqa: E402
from bildschema_core import migrate  # noqa: E402
from bildschema_core.boards import BoardManager  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402

NAMES = {"page": "Helskärmssidan", "https": "Https-sida"}


def old_data():
    settings = {"http": True, "https": True, "agenda_list_only": True, "lead_minutes": 5, "default_screens": ["tv"],
                "screens": [{"id": "tv", "type": "webos", "name": "Kök-tv", "routines": ["x"]},
                            {"id": "pi", "type": "pi", "name": "Hallen"},
                            {"id": "tv2", "type": "webos", "name": "Sovrum"}]}
    routines = [{"id": "r1", "name": "Morgon", "screens": ["tv"], "keep_light": True, "size": 2,
                 "steps": [{"id": "s", "title": "A", "light": {"x": 1}}]},
                {"id": "r2", "name": "Städa", "agenda": True},
                {"id": "r3", "name": "Läxor", "agenda": True, "list_only": False}]
    data = {"boards": [{"id": "a", "type": "highscore"}, {"id": "b", "type": "checklist", "size": 3},
                       {"id": "c", "type": "photos"}, {"id": "s", "type": "split", "left_size": 2}],
            "places": {"http:full": {"mode": "idle", "boards": ["a", "b"], "night": True},
                       "http:now": {"mode": "calendar", "boards": ["c"]},
                       "https:full": {"mode": "off", "boards": ["a"]},
                       "screen:pi": {"mode": "idle", "boards": ["c"]},
                       "screen:tv": {"mode": "schedule", "boards": ["b"]}},
            "overrides": {"http:timeline": "a", "screen:tv": "c"}, "override_at": {"screen:tv": 5}}
    return settings, routines, data


async def main():
    settings, routines, data = old_data()
    notes = migrate.migrate(None, settings, routines, data, NAMES)
    sc = {s["id"]: s for s in settings["screens"]}
    assert list(sc) == ["tv", "pi", "tv2", "page", "https"], list(sc)
    page, https = sc["page"], sc["https"]
    assert page["type"] == "web" and page["legacy"] == "http" and page["name"] == "Helskärmssidan", page
    assert page["views"] == ["timeline", "now"], page  # the parts of the page that were used become its addresses
    assert https["type"] == "https" and https["views"] == [] and https.get("board") is None, https
    # One board per screen: the full page showed two in turn -> the first (and a note); the TV only had the
    # full page's boards before -> none.
    assert page["board"] == "a" and page["board_night"] is True and notes == ["Helskärmssidan"], (page, notes)
    assert sc["pi"]["board"] == "c" and sc["pi"]["board_night"] is False
    assert sc["tv"].get("board") is None and sc["tv2"].get("board") is None and "routines" not in sc["tv"]
    # Boards by the calendar: on the screens that showed them so.
    bd = {b["id"]: b for b in data["boards"]}
    assert bd["c"]["screens"] == ["page"] and bd["b"]["screens"] == ["tv"] and bd["a"]["screens"] == [], bd
    assert bd["b"]["scale"] == {"w": 60, "h": 60} and "size" not in bd["b"] and bd["s"]["left_scale"] == {"w": 80, "h": 80}
    # "Show now" from the old addresses goes to the page screen.
    assert data["overrides"] == {"screen:page": "a", "screen:tv": "c"} and data["override_at"] == {"screen:tv": 5}, data
    assert "places" not in data and data["night"]["enabled"] is False
    # New screens are added where routines have a list of screens (every page showed every routine before).
    assert settings["default_screens"] == ["tv", "page", "https"] and routines[0]["screens"] == ["tv", "page", "https"]
    r1, r2, r3 = routines
    assert "keep_light" not in r1 and "light" not in r1["steps"][0] and r1["scale"] == {"w": 80, "h": 80} and "size" not in r1
    assert r2["display"] == "list" and "display" not in r3 and "list_only" not in r3
    assert "agenda_list_only" not in settings and "lead_minutes" not in settings and settings["format"] == migrate.FORMAT

    # Without https, and with nothing on the full page: only the page screen, no board.
    settings2 = {"screens": []}
    migrate.migrate(None, settings2, [], {"boards": [], "places": {}}, NAMES)
    assert [s["id"] for s in settings2["screens"]] == ["page"] and settings2["screens"][0].get("board") is None

    # Through the board manager: once, saved, with a notification; the second start changes nothing.
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    settings, routines, data = old_data()
    m.settings.clear(); m.settings.update(settings); m.routines = routines
    DISK["bildschema.boards"] = data  # (what 0.0.148 stored)
    b = BoardManager(P, m); await b.async_load()
    assert [s["id"] for s in m.settings["screens"]][-2:] == ["page", "https"] and b.overrides == {"screen:page": "a", "screen:tv": "c"}
    assert any("Helskärmssidan" in str(n) for n in P.notes), P.notes
    before = [dict(s) for s in m.settings["screens"]]
    b2 = BoardManager(P, m); await b2.async_load()
    assert m.settings["screens"] == before and b2.overrides == b.overrides
    print("migration ok")

asyncio.run(main())
