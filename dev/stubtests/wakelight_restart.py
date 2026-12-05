import asyncio, sys, types, datetime as dt, time as _t
import pathlib as _pl, shutil as _sh, tempfile as _tf
# Copies the integration's modules into a temporary package "bs" (Home Assistant itself is stubbed below).
_SRC = _pl.Path(__file__).resolve().parents[2] / "custom_components/bildschema"
_TMP = _pl.Path(_tf.mkdtemp()); (_TMP / "bs").mkdir(); (_TMP / "bs/__init__.py").write_text("")
for _f in ['wakelight.py', 'platform_ha.py', 'i18n.py', 'const.py']:
    _sh.copy(_SRC / _f, _TMP / "bs" / _f)
_sh.copytree(_SRC / "core", _TMP / "bs" / "core", ignore=_sh.ignore_patterns("__pycache__", "web", "sounds"))
sys.path.insert(0, str(_TMP))
def mod(name, **kw):
    m=types.ModuleType(name); m.__dict__.update(kw); sys.modules[name]=m; return m
UTC=dt.timezone.utc; T0=dt.datetime(2026,12,5,6,0,tzinfo=UTC); NOW=[T0]
for n in ["homeassistant","homeassistant.helpers","homeassistant.util","homeassistant.components"]: mod(n)
class HAErr(Exception): pass
mod("homeassistant.exceptions", HomeAssistantError=HAErr)
mod("homeassistant.components.persistent_notification")
sys.modules["homeassistant.components"].persistent_notification = sys.modules["homeassistant.components.persistent_notification"]
mod("homeassistant.helpers.network", NoURLAvailableError=Exception, get_url=lambda *a, **k: "http://192.168.1.50:8123")
mod("homeassistant.core", HomeAssistant=object, callback=lambda f:f)
mod("homeassistant.helpers.event", async_track_time_interval=lambda *a: (lambda: None), async_track_point_in_utc_time=lambda *a: (lambda: None))
DISK={}
class Store:
    def __init__(s,h,v,k): s.k=k
    async def async_load(s): return DISK.get(s.k)
    def async_delay_save(s,f,d): DISK[s.k]=__import__("copy").deepcopy(f())
mod("homeassistant.helpers.storage", Store=Store)
mod("homeassistant.util.dt", utcnow=lambda: NOW[0]); sys.modules["homeassistant.util"].dt=sys.modules["homeassistant.util.dt"]
import bs.wakelight as W
W.time.time=lambda: NOW[0].timestamp()
calls=[]
class St:
    def __init__(s,state): s.state=state; s.attributes={"supported_color_modes":["color_temp"]}; s.last_changed=NOW[0]
    def set(s,v): 
        if v!=s.state: s.state=v; s.last_changed=NOW[0]
states={e:St("off") for e in ["light.a","light.b"]}
class Svc:
    async def async_call(s,d,sv,data,blocking=False):
        calls.append((round((NOW[0]-T0).total_seconds()),sv,data["entity_id"],data.get("brightness_pct")))
        states[data["entity_id"]].set("on" if sv=="turn_on" else "off")
class H:
    data={}; config=types.SimpleNamespace(language="sv", path=lambda *p: "/tmp/" + "/".join(p))
    states=type("S",(),{"get":lambda s,e: states.get(e)})(); services=Svc()
    def async_create_task(s,c): return asyncio.ensure_future(c)
L={"on":True,"lights":["light.a","light.b"],"duration":2,"offset":0,"fade":1}
r={"id":"r","steps":[{"minutes":3},{"minutes":3,"light":L},{"minutes":2}]}
class M:
    async def _async_display_events(s): return []
    def _instances(s,e): return [{"routine":r,"start":T0}]
    def async_add_listener(s,l): return lambda: None
orig=asyncio.sleep
async def fsleep(t): NOW[0]+=dt.timedelta(seconds=t); await orig(0)
W.asyncio.sleep=fsleep
async def run(wl, until):
    while (NOW[0]-T0).total_seconds() < until:
        await wl._plan()
        for _ in range(20): await orig(0)
        NOW[0]+=dt.timedelta(seconds=20)
async def main():
    wl=W.WakeLight(H(),M()); await wl.async_load()
    await run(wl, 120)                       # sunrise begins at 60s (full at 180s)
    states["light.b"].set("off"); print("b turned off by hand at", round((NOW[0]-T0).total_seconds()))
    for t in wl._tasks.values(): t.cancel()  # "restart"
    await orig(0)
    NOW[0]+=dt.timedelta(seconds=30)
    for e in states: states[e].last_changed=NOW[0]   # HA restart: states get new last_changed
    n=len(calls)
    wl=W.WakeLight(H(),M()); await wl.async_load()
    await run(wl, 240)
    print("after restart, calls to b:", [c for c in calls[n:] if c[2]=="light.b"])
    print("a reached", [c for c in calls if c[2]=="light.a"][-1])
    # restart in held phase
    for t in wl._tasks.values(): t.cancel()
    await orig(0); states["light.a"].set("off"); n=len(calls)
    wl=W.WakeLight(H(),M()); await wl.async_load()
    await run(wl, 400)
    print("after 2nd restart (held, a off by hand):", calls[n:])
    print("record", DISK["bildschema.wakelight"]["sunrises"])
asyncio.run(main())
