import asyncio, sys, types, json, zipfile, pathlib as _pl, shutil as _sh, tempfile as _tf
_SRC = _pl.Path(__file__).resolve().parents[2] / "custom_components/bildschema"
_TMP = _pl.Path(_tf.mkdtemp()); (_TMP / "bs").mkdir(); (_TMP / "bs/__init__.py").write_text("")
for _f in ["backup.py", "const.py", "i18n.py"]:
    _sh.copy(_SRC / _f, _TMP / "bs" / _f)
_sh.copytree(_SRC / "core", _TMP / "bs" / "core", ignore=_sh.ignore_patterns("__pycache__", "web", "sounds"))
sys.path.insert(0, str(_TMP))
def mod(name, **kw):
    m=types.ModuleType(name); m.__dict__.update(kw); sys.modules[name]=m; return m
for n in ["homeassistant","homeassistant.components","aiohttp"]: mod(n)
mod("aiohttp.web"); sys.modules["aiohttp"].web=sys.modules["aiohttp.web"]
mod("homeassistant.components.http", KEY_HASS="hass", HomeAssistantView=object)
mod("homeassistant.core", HomeAssistant=object)
class HAErr(Exception): pass
mod("homeassistant.exceptions", HomeAssistantError=HAErr)
import bs.backup as B

cfg = _pl.Path(_tf.mkdtemp())
(cfg/".storage").mkdir(); (cfg/"bildschema_images").mkdir(); (cfg/"bildschema_sounds").mkdir()
(cfg/"bildschema_images/a.png").write_bytes(b"PNG-A"); (cfg/"bildschema_sounds/s.mp3").write_bytes(b"MP3")
(cfg/".storage/bildschema_ssh_key").write_text("PRIVATE"); (cfg/".storage/bildschema_ssh_key.pub").write_text("PUBLIC")
class St:
    def __init__(s): s.saved=None
    async def async_save(s,d): s.saved=json.loads(json.dumps(d))
class Mgr:
    routines=[{"id":"r1","name":"Morgon"}]; images=[{"id":"a"}]; sounds=[{"id":"s"}]; settings={"key":"SECRET","port":8124}
    agenda_done={"x|1":["s1"]}; agenda_closed=[]
    _store=St(); _agenda_store=St()
class Bd:
    boards=[{"id":"h","type":"highscore","rows":[{"name":"A","score":5}]}]; places={"http:full":{"mode":"idle"}}; night={"enabled":False}; overrides={"http:full":"h"}
    _store=St()
reloaded=[]
class CE:
    def async_entries(s,d): return [types.SimpleNamespace(entry_id="e1")]
    async def async_reload(s,i): reloaded.append(i)
class H:
    data={"bildschema":{"manager":Mgr(),"boards":Bd()}}
    config=types.SimpleNamespace(path=lambda *p: str(cfg.joinpath(*p)), language="sv")
    config_entries=CE()
    async def async_add_executor_job(s,f,*a): return f(*a)
    def async_create_task(s,c): return asyncio.ensure_future(c)
async def main():
    h=H(); z=_pl.Path(_tf.mkdtemp())/"b.zip"
    await B.async_make_zip(h, z)
    with zipfile.ZipFile(z) as zf:
        print(sorted(zf.namelist())); d=json.loads(zf.read("bildschema.json")); print(d["format"], d["main"]["settings"]["key"], d["boards"]["overrides"])
    # change things, then restore
    (cfg/"bildschema_images/a.png").unlink(); (cfg/"bildschema_images/new.png").write_bytes(b"NEW"); (cfg/".storage/bildschema_ssh_key").write_text("OTHER")
    Mgr.routines=[]
    await B.async_restore(h, z); await asyncio.sleep(0)
    print("images", sorted(p.name for p in (cfg/"bildschema_images").iterdir()), "key", (cfg/".storage/bildschema_ssh_key").read_text(), oct((cfg/".storage/bildschema_ssh_key").stat().st_mode & 0o777))
    print("stored", Mgr._store.saved["routines"], Bd._store.saved["boards"][0]["rows"], Mgr._agenda_store.saved, "reload", reloaded)
    print("undo", await B.async_undo_info(h))
    with zipfile.ZipFile(sorted((cfg/"bildschema_backups").iterdir())[-1]) as zf: print("undo copy has", sorted(zf.namelist()))
    await B.async_undo(h); await asyncio.sleep(0)
    print("after undo images", sorted(p.name for p in (cfg/"bildschema_images").iterdir()), "files", sorted(p.name for p in (cfg/"bildschema_backups").iterdir()))
    bad=_pl.Path(_tf.mkdtemp())/"x.zip"
    with zipfile.ZipFile(bad,"w") as zf: zf.writestr("bildschema.json", json.dumps({"format":"bildschema-backup","format_version":1})); zf.writestr("../evil","x")
    try: await B.async_restore(h, bad)
    except HAErr as e: print("rejected:", e)
    notzip=_pl.Path(_tf.mkdtemp())/"n.zip"; notzip.write_text("hello")
    try: await B.async_restore(h, notzip)
    except HAErr as e: print("rejected:", e)
asyncio.run(main())
