import asyncio, sys, types, datetime as dt, tempfile, os
import pathlib as _pl, shutil as _sh, tempfile as _tf
# Copies the integration's modules into a temporary package "bs" (Home Assistant itself is stubbed below).
_SRC = _pl.Path(__file__).resolve().parents[2] / "custom_components/bildschema"
_TMP = _pl.Path(_tf.mkdtemp()); (_TMP / "bs").mkdir(); (_TMP / "bs/__init__.py").write_text("")
for _f in ['manager.py', 'const.py', 'i18n.py']:
    _sh.copy(_SRC / _f, _TMP / "bs" / _f)
_sh.copytree(_SRC / "core", _TMP / "bs" / "core", ignore=_sh.ignore_patterns("__pycache__", "web", "sounds"))
sys.path.insert(0, str(_TMP))
def mod(name, **kw):
    m=types.ModuleType(name); m.__dict__.update(kw); sys.modules[name]=m; return m
UTC=dt.timezone.utc; NOW=[dt.datetime(2026,12,5,9,0,tzinfo=UTC)]
for n in ["homeassistant","homeassistant.helpers","homeassistant.util","homeassistant.components"]: mod(n)
mod("homeassistant.core", HomeAssistant=object, callback=lambda f:f)
class HAErr(Exception): pass
mod("homeassistant.exceptions", HomeAssistantError=HAErr)
DISK={}
class Store:
    def __init__(s,h,v,k): s.k=k
    async def async_load(s): return DISK.get(s.k)
    async def async_save(s,d): DISK[s.k]=d
    def async_delay_save(s,f,d): DISK[s.k]=f()
mod("homeassistant.helpers.storage", Store=Store)
mod("homeassistant.util.dt", utcnow=lambda: NOW[0], now=lambda: NOW[0], utc_from_timestamp=lambda t: dt.datetime.fromtimestamp(t,UTC), start_of_local_day=lambda: NOW[0], as_utc=lambda d:d, as_local=lambda d:d)
sys.modules["homeassistant.util"].dt=sys.modules["homeassistant.util.dt"]
mod("homeassistant.components.persistent_notification", async_create=lambda *a,**k:None, async_dismiss=lambda *a,**k:None)
sys.modules["homeassistant.components"].persistent_notification=sys.modules["homeassistant.components.persistent_notification"]
import bs.manager as M
M.time.time = lambda: NOW[0].timestamp()  # the test runs on its own clock
tmp=tempfile.mkdtemp()
class Cfg:
    language="sv"; time_zone="Europe/Stockholm"
    def path(s,*p): return os.path.join(tmp,*p)
class Boards:
    n=0
    def notify(s): Boards.n+=1
class H:
    config=Cfg(); data={"bildschema":{"boards":Boards()}}
    async def async_add_executor_job(s,f,*a): return f(*a)
    def async_create_task(s,c): return asyncio.ensure_future(c)
async def main():
    m=M.BildschemaManager(H()); await m.async_load()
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
