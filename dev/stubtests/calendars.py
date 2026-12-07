"""The standalone version's calendars: iCalendar reading/changing, CalDAV (iCloud-like discovery) and Google
(device sign-in + API) against stand-in servers, and password protected backups with the logins."""
import asyncio, datetime as dt, json, pathlib, sys, tempfile
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "core"), str(ROOT / "standalone"), str(HERE)]
for mod, stub in (("aiohttp", "_aiohttp"), ("voluptuous", "_stubs")):
    try:
        __import__(mod)
    except ImportError:
        sys.path.insert(0, str(HERE / stub))

from bildschema_standalone import ical, dt as dtu  # noqa: E402
from bildschema_standalone.platform import StandalonePlatform  # noqa: E402
from bildschema_standalone.calendars import Calendars  # noqa: E402
from fake_calendars import FakeCalDav, FakeGoogle, WEEKLY  # noqa: E402

STO = ZoneInfo("Europe/Stockholm")
W0, W1 = dt.datetime(2026, 11, 30, tzinfo=STO), dt.datetime(2026, 12, 14, tzinfo=STO)

# ---------------------------------------------------------------- iCalendar
cal = ical.parse(WEEKLY)
occ = ical.occurrences(cal, W0, W1, STO)
print("occurrences:", [(o.start.strftime("%a %d %H:%M"), o.summary) for o in occ])
assert [o.start.day for o in occ] == [30, 7, 9]  # 2nd removed by EXDATE, 7th moved to 07:30
assert occ[1].start.hour == 7 and occ[1].start.minute == 30 and occ[1].summary == "Morgon (sen)"
ical.remove_occurrence(cal, "morgon-1", dt.datetime(2026, 12, 7, 7, tzinfo=STO), STO)
print("after removing the 7th:", [o.start.day for o in ical.occurrences(ical.parse(cal.text()), W0, W1, STO)])
cal = ical.parse(WEEKLY)
print("end before the 9th:", ical.end_before(cal, "morgon-1", dt.datetime(2026, 12, 9, 7, tzinfo=STO), STO),
      [o.start.day for o in ical.occurrences(ical.parse(cal.text()), W0, W1, STO)], cal.children[-2].value("RRULE") if False else "")
print("end before the first:", ical.end_before(ical.parse(WEEKLY), "morgon-1", dt.datetime(2026, 11, 30, 7, tzinfo=STO), STO))
txt = ical.new_event("x1", "Läxor, matte", dt.datetime(2026, 3, 23, 16, tzinfo=STO), dt.datetime(2026, 3, 23, 17, tzinfo=STO), "Europe/Stockholm", "FREQ=WEEKLY;BYDAY=MO")
o2 = ical.occurrences(ical.parse(txt), dt.datetime(2026, 3, 20, tzinfo=STO), dt.datetime(2026, 4, 4, tzinfo=STO), STO)
print("new event over summer time:", [(x.start.strftime("%d %H:%M %Z"), x.summary) for x in o2])
assert all(x.start.astimezone(STO).hour == 16 for x in o2) and o2[0].summary == "Läxor, matte"
vt = next(c for c in ical.parse(txt).children if c.name == "VTIMEZONE")
print("vtimezone:", [(c.name, c.value("DTSTART"), c.value("RRULE"), c.value("TZOFFSETTO")) for c in vt.children])
ad = ical.occurrences(ical.parse(ical.parse(WEEKLY).text().replace("morgon-1", "x")), W0, W1, STO)
print("long lines folded:", all(len(l.encode()) <= 75 for l in ical.new_event("y", "x" * 200, W0, W1, "UTC", None).split("\r\n")))


async def main():
    data = pathlib.Path(tempfile.mkdtemp())
    p = StandalonePlatform(data)
    dtu.set_default_time_zone("Europe/Stockholm")
    hub = Calendars(p)
    await hub.async_load()
    p.objects["calendars"] = hub

    # ------------------------------------------------------------ CalDAV
    dav = FakeCalDav()
    hub.http.request = dav.request
    try:
        await hub.async_caldav_add("https://caldav.example.com/", "anna", "fel")
    except Exception as err:  # noqa: BLE001
        print("wrong password:", err)
    res = await hub.async_caldav_add("https://caldav.example.com/", "anna", "secret")
    print("caldav calendars:", [(c["entity"], c["name"], c["writable"]) for c in res["calendars"]])
    ent = "calendar.hemma"
    evs = await hub.async_events(ent, W0, W1)
    print("caldav events:", [(e["summary"], e["start"].get("dateTime") or e["start"].get("date"), bool(e["recurrence_id"])) for e in evs])
    pe = await hub.async_platform_events(ent, W0, W1)
    print("for the display:", pe[0])
    await hub.async_create(ent, {"summary": "Simning", "dtstart": "2026-12-10T17:00:00+01:00", "dtend": "2026-12-10T18:00:00+01:00", "rrule": "FREQ=WEEKLY;BYDAY=TH"})
    print("after create:", sorted(e["summary"] for e in await hub.async_events(ent, W0, W1)))
    morning = next(e for e in await hub.async_events(ent, W0, W1) if e["summary"].startswith("Morgon") and "12-09" in e["start"]["dateTime"])
    await hub.async_delete(ent, morning["uid"], morning["recurrence_id"], None)
    print("delete one:", [e["start"]["dateTime"][5:16] for e in await hub.async_events(ent, W0, W1) if e["summary"].startswith("Morgon")])
    first = next(e for e in await hub.async_events(ent, W0, W1) if e["summary"].startswith("Morgon"))
    await hub.async_delete(ent, first["uid"], first["recurrence_id"], "THISANDFUTURE")
    print("delete this and future from the first:", [e["summary"] for e in await hub.async_events(ent, W0, W1)], len(dav.objects))
    lov = next(e for e in await hub.async_events(ent, W0, W1) if e["summary"] == "Lov")
    await hub.async_delete(ent, lov["uid"], None, None)
    print("delete single:", sorted(e["summary"] for e in await hub.async_events(ent, W0, W1)))
    try:
        await hub.async_create("calendar.fodelsedagar", {"summary": "x", "dtstart": "2026-12-10T17:00:00+01:00", "dtend": "2026-12-10T18:00:00+01:00"})
    except Exception as err:  # noqa: BLE001
        print("read only:", err)

    # ------------------------------------------------------------ Google
    g = FakeGoogle()
    hub.http.request = g.request
    start = await hub.async_google_start("cid", "csecret")
    print("google code:", start["user_code"], start["verification_url"], hub.google_status(start["flow"])["status"])
    await asyncio.sleep(1.3)
    g.approve()
    for _ in range(30):
        await asyncio.sleep(0.2)
        if hub.google_status(start["flow"])["status"] != "pending":
            break
    print("google status:", hub.google_status(start["flow"]), [a["name"] for a in hub.accounts])
    print("states:", sorted(hub.states()))
    gent = next(c["entity"] for c in hub.calendars if c["name"] == "anna@gmail.com")
    gev = await hub.async_events(gent, W0, W1)
    print("google events:", [(e["summary"], e["start"]["dateTime"][5:16], e["uid"], e["recurrence_id"], e["rrule"]) for e in gev])
    await hub.async_create(gent, {"summary": "Simning", "dtstart": "2026-12-10T17:00:00+01:00", "dtend": "2026-12-10T18:00:00+01:00", "rrule": "FREQ=WEEKLY;BYDAY=TH"})
    print("google create body:", json.loads([x for x in g.log if x[0] == "POST" and "/events" in x[1]][-1][2]))
    await hub.async_delete(gent, "rep", "rep_20261208T060000Z", "THISANDFUTURE")
    print("google this and future:", g.events["rep"]["recurrence"])
    await hub.async_delete(gent, "rep", "rep_20261207T060000Z", None)
    print("google one:", [x[1].rsplit("/", 1)[-1] for x in g.log if x[0] == "DELETE"])
    hub._tokens.clear()
    await hub.async_events(gent, W0, W1)
    print("refreshed token:", [x for x in g.log if "refresh_token" in (x[2] or "")][-1][2][:60])

    # ------------------------------------------------------------ toggles, removal, store
    await hub.async_toggle("calendar.fodelsedagar", False)
    print("after toggle:", sorted(hub.states()))
    f = json.loads((data / ".storage/bildschema.calendars").read_text())
    print("stored:", [a["kind"] for a in f["data"]["accounts"]], "refresh token kept:", f["data"]["accounts"][1]["refresh_token"])
    await hub.async_remove_account(hub.accounts[0]["account"])
    print("after remove:", [c["entity"] for c in hub.calendars])
    await hub.async_stop()

asyncio.run(main())
