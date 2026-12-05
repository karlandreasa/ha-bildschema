import asyncio, sys, types, datetime as dt, tempfile, os
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW, DISK
import bildschema_core.manager as M
NOW[0] = dt.datetime(2026, 12, 5, 9, 0, tzinfo=dt.timezone.utc)
M.time.time = lambda: NOW[0].timestamp()  # the test runs on its own clock
tmp=tempfile.mkdtemp()
class Boards:
    n=0
    def notify(s): Boards.n+=1
P = FakePlatform(folder=tmp); P.objects["boards"] = Boards()
async def main():
    m=M.BildschemaManager(P); await m.async_load()
    await m.async_set_routines([{"name":"Lördag","agenda":True,"steps":[{"title":"Städa","minutes":0},{"title":"Handla","minutes":0}]},{"name":"Morgon","steps":[{"title":"a","minutes":5}]}])
    ag=m.routines[0]
    ev=[{"summary":"Lördag","start":NOW[0]-dt.timedelta(hours=1),"end":NOW[0]+dt.timedelta(hours=3),"all_day":False,"routine":ag["id"]}]
    async def evs(): return ev
    m._async_display_events=evs
    lst=await m.async_agendas_now(); print("now", [(a["key"], a["end"].isoformat(), a["done"]) for a in lst])
    key=lst[0]["key"]
    await m.async_agenda_check(key, ag["steps"][1]["id"], True)
    st=await m.async_display_state(lambda i:i, None, None)
    print("display", st["routine"]["agenda"], [(s["title"],s["done"]) for s in st["routine"]["steps"]], Boards.n)
    await m.async_agenda_check(key, ag["steps"][0]["id"], True)
    await m.async_agenda_close(key)
    st=await m.async_display_state(lambda i:i, None, None); print("after close", st["routine"])
    print("disk", DISK["bildschema.agenda"])
    # manual
    await m.async_start_now(ag["id"]); st=await m.async_display_state(lambda i:i, None, None); print("manual", st["routine"]["name"], st["routine"]["end"]-st["routine"]["start"])
    k2=(await m.async_agendas_now())[0]["key"]; await m.async_agenda_close(k2); print("override after close", m.override)
    # after event end
    NOW[0]+=dt.timedelta(hours=4); m.agenda_closed=[]
    print("after end", await m.async_agendas_now())
asyncio.run(main())
