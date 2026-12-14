import asyncio, sys, types, json, zipfile, pathlib as _pl, tempfile as _tf
sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform
import bildschema_core.backup as B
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
    boards=[{"id":"h","type":"highscore","rows":[{"name":"A","score":5}]}]; night={"enabled":False}; overrides={"screen:tv":"h"}
    _store=St()
P = FakePlatform(folder=str(cfg)); P.objects.update(manager=Mgr(), boards=Bd())
async def main():
    h=P; z=_pl.Path(_tf.mkdtemp())/"b.zip"
    await B.async_make_zip(h, z)
    with zipfile.ZipFile(z) as zf:
        # Without a password: no secrets (address key, SSH key, accounts).
        names = sorted(zf.namelist()); d=json.loads(zf.read("bildschema.json")); print(names, d["format"], d["boards"]["overrides"])
        assert "key" not in d["main"]["settings"] and not any(n.startswith("ssh/") for n in names) and "users" not in d, (names, d)
    await B.async_make_zip(h, z, secrets=True)  # (as the undo copies: everything)
    with zipfile.ZipFile(z) as zf:
        assert json.loads(zf.read("bildschema.json"))["main"]["settings"]["key"] == "SECRET" and "ssh/bildschema_ssh_key" in zf.namelist()
    # change things, then restore
    (cfg/"bildschema_images/a.png").unlink(); (cfg/"bildschema_images/new.png").write_bytes(b"NEW"); (cfg/".storage/bildschema_ssh_key").write_text("OTHER")
    Mgr.routines=[]
    await B.async_restore(h, z); await asyncio.sleep(0)
    print("images", sorted(p.name for p in (cfg/"bildschema_images").iterdir()), "key", (cfg/".storage/bildschema_ssh_key").read_text(), oct((cfg/".storage/bildschema_ssh_key").stat().st_mode & 0o777))
    assert (cfg/".storage/bildschema_ssh_key").read_text() == "OTHER"  # the key here stays (a restore adds, never replaces secrets)
    print("stored", Mgr._store.saved["routines"], Bd._store.saved["boards"][0]["rows"], Mgr._agenda_store.saved, "reload", P.reloaded)
    print("undo", await B.async_undo_info(h))
    with zipfile.ZipFile(sorted((cfg/"bildschema_backups").iterdir())[-1]) as zf: print("undo copy has", sorted(zf.namelist()))
    await B.async_undo(h); await asyncio.sleep(0)
    print("after undo images", sorted(p.name for p in (cfg/"bildschema_images").iterdir()), "files", sorted(p.name for p in (cfg/"bildschema_backups").iterdir()))
    bad=_pl.Path(_tf.mkdtemp())/"x.zip"
    with zipfile.ZipFile(bad,"w") as zf: zf.writestr("bildschema.json", json.dumps({"format":"bildschema-backup","format_version":1})); zf.writestr("../evil","x")
    try: await B.async_restore(h, bad)
    except B.error('').__class__ as e: print("rejected:", e)
    notzip=_pl.Path(_tf.mkdtemp())/"n.zip"; notzip.write_text("hello")
    try: await B.async_restore(h, notzip)
    except B.error('').__class__ as e: print("rejected:", e)
asyncio.run(main())
