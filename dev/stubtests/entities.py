import asyncio, sys, types, datetime as dt, os, tempfile
from zoneinfo import ZoneInfo
import pathlib as _pl, shutil as _sh, tempfile as _tf
# Copies the integration's modules into a temporary package "bs" (Home Assistant itself is stubbed below).
_SRC = _pl.Path(__file__).resolve().parents[2] / "custom_components/bildschema"
_TMP = _pl.Path(_tf.mkdtemp()); (_TMP / "bs").mkdir(); (_TMP / "bs/__init__.py").write_text("")
for _f in ['control.py', 'entity.py', 'select.py', 'switch.py', 'const.py', 'i18n.py', 'boards.py', 'platform_ha.py']:
    _sh.copy(_SRC / _f, _TMP / "bs" / _f)
_sh.copytree(_SRC / "core", _TMP / "bs" / "core", ignore=_sh.ignore_patterns("__pycache__", "web", "sounds"))
sys.path.insert(0, str(_TMP))
def mod(name, **kw):
    m=types.ModuleType(name); m.__dict__.update(kw); sys.modules[name]=m; return m
TZ=ZoneInfo("Europe/Stockholm"); NOW=[dt.datetime(2026,12,4,16,0,tzinfo=TZ)]
for n in ["homeassistant","homeassistant.helpers","homeassistant.components"]: mod(n)
mod("homeassistant.core", HomeAssistant=object, callback=lambda f:f, ServiceCall=object)
class HAErr(Exception): pass
mod("homeassistant.exceptions", HomeAssistantError=HAErr)
mod("homeassistant.helpers.event", async_track_time_interval=lambda *a: (lambda: None), async_track_point_in_utc_time=lambda *a: (lambda: None))
mod("homeassistant.helpers.network", NoURLAvailableError=Exception, get_url=lambda *a, **k: "http://192.168.1.50:8123")
class Store:
    def __init__(s,*a): s.d=None
    async def async_load(s): return s.d
    async def async_save(s,d): s.d=d
mod("homeassistant.helpers.storage", Store=Store)
mod("homeassistant.util"); mod("homeassistant.util.dt", now=lambda: NOW[0], as_utc=lambda d: d.astimezone(dt.timezone.utc))
sys.modules["homeassistant.util"].dt=sys.modules["homeassistant.util.dt"]
mod("homeassistant.config_entries", ConfigEntry=object)
mod("homeassistant.helpers.device_registry", DeviceInfo=dict)
OLDREG=[types.SimpleNamespace(domain="select", unique_id="bildschema_place_http:full", entity_id="select.tavla_pa_helskarm"),
        types.SimpleNamespace(domain="select", unique_id="bildschema_place_screen:tv", entity_id="select.tavla_pa_kok_tv")]
REMOVED=[]
mod("homeassistant.helpers.entity_registry", async_get=lambda hass: types.SimpleNamespace(async_remove=REMOVED.append),
    async_entries_for_config_entry=lambda reg, eid: OLDREG)
mod("homeassistant.helpers.entity_platform", AddEntitiesCallback=object)
class Entity:
    entity_id="x.y"; writes=0
    def async_on_remove(s,f): pass
    def async_write_ha_state(s): s.writes+=1
mod("homeassistant.helpers.entity", Entity=Entity)
mod("homeassistant.components.select", SelectEntity=object)
mod("homeassistant.components.switch", SwitchEntity=object)
mod("homeassistant.components.persistent_notification", async_create=lambda *a, **k: None, async_dismiss=lambda *a, **k: None)
sys.modules["homeassistant.components"].persistent_notification = sys.modules["homeassistant.components.persistent_notification"]
import bs.boards as B, bs.control as C, bs.select as S, bs.switch as W
tmp=tempfile.mkdtemp()
class Cfg:
    language="sv"; media_dirs={}
    def path(s,*p): return os.path.join(tmp,*p)
tasks=[]
class H:
    config=Cfg(); data={}
    async def async_add_executor_job(s,f,*a): return f(*a)
    def async_create_task(s,c): t=asyncio.ensure_future(c); tasks.append(t); return t
class M:
    routines=[]
    settings={"format":149,"http":True,"https":False,"screens":[{"id":"tv","type":"webos","name":"Kök-tv"},{"id":"pi","type":"pi","name":"Hallen"}]}
    ls=[]
    def async_add_listener(s,l): s.ls.append(l); return lambda: None
    def image_path(s,i): return None
class Scr:
    def __init__(s): s.snap={}; s.pi_on={}; s.log=[]; s.ls=[]
    def _screens(s): return M.settings["screens"]
    def is_showing(s,sc,strict=False):
        if sc["type"]=="pi": k=s.pi_on.get(sc["id"]); return k is True if strict else k is not False
        return sc["id"] in s.snap
    def _needed_soon(s,sc): return False
    async def _safe(s,sc,a):
        s.log.append((sc["id"],a))
        if sc["type"]=="pi": s.pi_on[sc["id"]]= a=="on"
        elif a=="on": s.snap[sc["id"]]={}
        else: s.snap.pop(sc["id"],None)
        for l in s.ls: l()
    def async_add_listener(s,l): s.ls.append(l); return lambda: None
async def main():
    h=H(); m=M(); bm=B.BoardManager(h,m); await bm.async_load(); scr=Scr()
    h.data["bildschema"]={"manager":m,"boards":bm,"screens":scr}
    await bm.async_set([{"id":"h","type":"highscore","title":"Läsning","rows":[]},{"id":"w","type":"web","title":"","url":"https://x.se","zoom":150},{"id":"w2","type":"web","title":""}],{"enabled":False})
    print("places", C.places(h))
    print("find", C.find_place(h,"kök-tv"), C.find_place(h,"pi"), C.find_screen(h,"Hallen")["id"])
    try: C.find_place(h,"nope")
    except HAErr as e: print("err ok", e)
    class E:
        def __init__(s): s.unloads=[]; s.entry_id="e1"
        def async_on_unload(s,f): s.unloads.append(f)
    added=[]
    await S.async_setup_entry(h,E(),lambda es: added.extend(es)); await W.async_setup_entry(h,E(),lambda es: added.extend(es))
    assert REMOVED == ["select.tavla_pa_helskarm"], REMOVED
    sel=[e for e in added if isinstance(e,S.PlaceSelect)]; sw=[e for e in added if isinstance(e,W.ScreenSwitch)]
    print(len(sel),len(sw), [e.name for e in sel], [e.name for e in sw])
    tvsel=next(e for e in sel if e.key=="screen:tv")
    print("options", tvsel.options, tvsel.current_option)
    await tvsel.async_select_option("Webbsida (2)"); await asyncio.gather(*tasks)
    print("after show", bm.overrides, tvsel.current_option, scr.log, sw[0].is_on)
    await tvsel.async_select_option(tvsel.options[0]); await asyncio.gather(*tasks)
    print("after stop", bm.overrides, scr.log, sw[0].is_on)
    pisw=sw[1]; print("pi before", pisw.is_on); await pisw.async_turn_on(); print("pi on", pisw.is_on); await pisw.async_turn_off(); print("pi off", pisw.is_on, scr.log[-2:])
    m.settings["screens"].append({"id":"new","type":"pi","name":"Nytt"}); [l() for l in m.ls]
    print("added later", [e.name for e in added][-3:])
    st=await bm.async_board_state(None, lambda i:i, lambda b,k:k, force=["w"]); print(st["list"][0])
asyncio.run(main())
