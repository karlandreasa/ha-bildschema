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
# Full light 3 minutes after the start (offset -3), turned off (fade 1 min) when the routine ends at 8 min.
L={"on":True,"lights":["light.a","light.b"],"duration":2,"offset":-3,"off":True,"fade":1,
   "dim":{"on":True,"lights":["light.a","light.b"],"step":"s3","bri":20,"minutes":0.5}}
r={"id":"r","light":L,"steps":[{"id":"s1","minutes":3},{"id":"s2","minutes":3},{"id":"s3","minutes":2}]}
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
    # "När momentet slutar": the dimming starts when the step ends (step 3 = 6–8 min).
    d=W.dimming({**r, "light": {**L, "dim": {**L["dim"], "when": "end"}}}, T0)
    assert d["at"]==T0+dt.timedelta(minutes=8), d
    assert W.dimming(r, T0)["at"]==T0+dt.timedelta(minutes=6)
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
    # A fresh run: dimmed at step 3, turned off when the routine ends.
    DISK.clear(); calls.clear(); NOW[0]=T0
    for e in states: states[e].set("off")
    wl=W.WakeLight(H(),M()); await wl.async_load()
    await run(wl, 700)
    steps=[c for c in calls if 360<=c[0]<480 and c[1]=="turn_on"]
    dims=[c for c in steps if c[3]==20]
    print("dimmed at step 3 (360 s, in steps over 30 s):", len(steps), "calls, at 20 %:", dims)
    assert len(dims)==2 and all(380<=c[0]<=420 for c in dims) and min(c[0] for c in steps)>=360 and len(steps)>4, steps
    offs=[c for c in calls if c[1]=="turn_off"]
    print("off after the routine (480 s):", offs)
    assert offs and all(c[0]>=480 for c in offs), offs
    # Not ticked "turn off afterwards": the lamps stay on.
    L["off"]=False; L["dim"]["on"]=False; DISK.clear(); calls.clear(); NOW[0]=T0
    for e in states: states[e].set("off")
    wl=W.WakeLight(H(),M()); await wl.async_load()
    await run(wl, 700)
    assert calls and not [c for c in calls if c[1]=="turn_off"], calls
    print("kept on:", states["light.a"].state, states["light.b"].state)
    # Stopped in the middle of the dimming (the task is cancelled): it stays where it is, nothing more is sent.
    calls.clear()
    for e in states: states[e].set("on")
    W.asyncio.sleep=lambda t: orig(0)
    task=asyncio.ensure_future(wl._dim("k", {"at": NOW[0], "lights": ["light.a", "light.b"], "bri": 20, "minutes": 0.5}))
    for _ in range(5):
        NOW[0]+=dt.timedelta(seconds=2)
        for _ in range(3): await orig(0)
    task.cancel()
    for _ in range(5): await orig(0)
    n=len(calls); NOW[0]+=dt.timedelta(seconds=60)
    for _ in range(10): await orig(0)
    W.asyncio.sleep=fsleep
    print("stopped at", calls[n-2:n])
    assert len(calls)==n and calls[n-1][3]>20 and not [c for c in calls if c[3]==20], calls[-4:]
asyncio.run(main())
