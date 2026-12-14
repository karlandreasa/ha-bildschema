"""A day on two screens: what the screen's page shows, the panel's preview (asked the same way) shows exactly the
same – also when the TV is off. Board when nothing else, routine on its screens, board by the calendar (split with
a routine), "show now" until a routine begins, night."""
import asyncio, sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW  # noqa: E402
import datetime as dt  # noqa: E402
time.time = lambda: NOW[0].timestamp()  # one clock for everything
from bildschema_core import api  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager  # noqa: E402
import bildschema_core.showing as SH  # noqa: E402

TZ = dt.timezone.utc
DAY = dt.datetime(2026, 12, 7, tzinfo=TZ)


def at(h, mi=0):
    return DAY + dt.timedelta(hours=h, minutes=mi)


def ev(summary, h, mi, minutes):
    return {"summary": summary, "start": at(h, mi).isoformat(), "end": (at(h, mi) + dt.timedelta(minutes=minutes)).isoformat()}


def what(st):
    """What a page shows, in short."""
    if st.get("split"):
        return "split:" + "+".join(st["split"]["parts"])
    if st.get("routine"):
        return "r:" + st["routine"]["name"]
    if st.get("board"):
        return "b:" + ",".join(x.get("title") or x["type"] for x in st["board"]["list"])
    return "night" if st.get("night") else "clock"


async def main():
    NOW[0] = at(6)
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    P.objects.update(manager=m, boards=b)
    await b.async_set([{"type": "checklist", "title": "Hem", "items": [{"text": "Jacka"}]},
                       {"type": "highscore", "title": "Läsning", "rows": []}],
                      {"enabled": True, "from": "22:00", "to": "06:00"})
    hem, las = b.boards
    las["screens"] = ["tv", "hall"]  # by the calendar
    m.settings.update(calendar="calendar.x", screens=[
        {"id": "tv", "type": "webos", "name": "Kök-tv", "entity": "media_player.tv", "board": hem["id"], "views": []},
        {"id": "hall", "type": "web", "name": "Hallen", "views": ["now"]}])
    await m.async_set_routines([{"name": "Morgon", "screens": ["tv"], "steps": [{"title": "Vakna", "minutes": 20}]}])
    P.events = [ev("Morgon", 7, 0, 20), ev("Läsning", 12, 0, 60), ev("Morgon", 12, 30, 20), ev("Morgon", 18, 0, 20)]
    admin = api.Caller(admin=True, token="t", sign=lambda path, ttl: path)
    sh = SH.of(P)

    async def both(sid, view=None):
        m._events_at = float("-inf")
        page = await sh.async_state(sid, lambda i: f"/api/bildschema/image/{i}", lambda a, c: f"/api/bildschema/photo/{a}/{c}",
                                    None, lambda i, f: f"/api/bildschema/still/{i}/{f}", url_view=view)
        prev = await api.run(P, admin, {"type": "bildschema/preview_state", "screen": sid, "view": view})
        for st in (page, prev):
            st.pop("rev", None); st.pop("now", None)
        assert what(page) == what(prev) and page.get("layout") == prev.get("layout"), (sid, page, prev)
        return what(page), page.get("layout")

    seen = []
    for h, mi in [(6, 30), (7, 5), (7, 30), (12, 10), (12, 35), (15, 0), (17, 0), (18, 5), (19, 0), (23, 0)]:
        NOW[0] = at(h, mi)
        if (h, mi) == (15, 0):
            await b.async_show("screen:tv", las["id"])  # "show now" in the afternoon
        await sh.tidy()
        seen.append((f"{h:02}:{mi:02}", await both("tv"), await both("hall"), await both("hall", "now")))
    for row in seen:
        print(row)
    rows = {t: (tv[0], hall[0], now) for t, tv, hall, now in seen}
    assert rows["06:30"][:2] == ("b:Hem", "clock")            # the TV's own board; the hall page has none
    assert rows["07:05"][:2] == ("r:Morgon", "clock")         # the routine only on its screen
    assert rows["07:30"][:2] == ("b:Hem", "clock")
    assert rows["12:10"][:2] == ("b:Läsning", "b:Läsning")    # board by the calendar on its screens
    assert rows["12:35"][0].startswith("split:") and rows["12:35"][1] == "b:Läsning"  # with a routine: split
    assert rows["15:00"][0] == "b:Läsning"                    # show now …
    assert rows["17:00"][0] == "b:Läsning"                    # … also while the evening routine counts down
    assert rows["18:05"][0] == "r:Morgon" and "screen:tv" not in b.overrides  # until it begins
    assert rows["19:00"][0] == "b:Hem" and rows["23:00"][0] == "night"
    assert rows["12:10"][2] == ("b:Läsning", "now")           # the hall's other address: same, its own layout
    print("day scenario ok")

asyncio.run(main())


async def signing():
    """The preview signs picture links (0.0.148 crashed there: two things were called `_signed`)."""
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    P.objects.update(manager=m, boards=b)
    m.settings["screens"] = [{"id": "tv", "type": "web", "name": "Tv"}]
    await m.async_set_routines([{"name": "R", "steps": [{"title": "A", "minutes": 5, "image": "img1"}]}])
    m.image_path = lambda i: "/x.png"
    n = [0]
    def sign(path, ttl):
        n[0] += 1
        return f"{path}?s={n[0]}"
    admin = api.Caller(admin=True, token="t", sign=sign)
    st = await api.run(P, admin, {"type": "bildschema/preview_state", "screen": "tv", "routine": m.routines[0]["id"], "position": 0})
    st2 = await api.run(P, admin, {"type": "bildschema/preview_state", "screen": "tv", "routine": m.routines[0]["id"], "position": 1})
    img = st["routine"]["steps"][0]["image"]
    assert img and "?s=" in img and img == st2["routine"]["steps"][0]["image"], (st["routine"]["steps"][0], st2["routine"]["steps"][0])
    print("signing ok")

asyncio.run(signing())
