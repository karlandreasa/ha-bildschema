"""Password protected backups: encrypted file, the calendar logins only in it, wrong password refused, restore
brings the logins back; a backup without password has no logins; the undo copy keeps them."""
import asyncio, json, pathlib, sys, tempfile, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "core"), str(ROOT / "standalone"), str(HERE)]
for mod, stub in (("aiohttp", "_aiohttp"), ("voluptuous", "_stubs")):
    try:
        __import__(mod)
    except ImportError:
        sys.path.insert(0, str(HERE / stub))

from bildschema_core import backup, crypt  # noqa: E402
from bildschema_core.errors import BildschemaError  # noqa: E402
from bildschema_standalone import app as A  # noqa: E402


async def main():
    data = pathlib.Path(tempfile.mkdtemp())
    app = A.App(data)
    await app.async_start()
    p = app.p
    hub = p.objects["calendars"]
    hub.accounts = [{"account": "d_1", "kind": "caldav", "name": "anna", "url": "https://x", "username": "anna", "password": "hemligt-lösen"}]
    hub.calendars = [{"entity": "calendar.hemma", "account": "d_1", "remote": "https://x/home/", "name": "Hemma", "enabled": True, "writable": True}]
    await hub._save()
    out = pathlib.Path(tempfile.mkdtemp())
    plain, enc = out / "plain.zip", out / "enc.zip"
    await backup.async_make_zip(p, plain)
    await backup.async_make_zip(p, enc, password="sommar 2026")
    with zipfile.ZipFile(plain) as zf:
        print("plain backup has calendars:", "calendars" in json.loads(zf.read("bildschema.json")))
    raw = enc.read_bytes()
    print("encrypted:", crypt.is_encrypted(enc), b"hemligt" not in raw, b"bildschema.json" not in raw)
    hub.accounts, hub.calendars = [], []
    await hub._save()
    for pw in (None, "fel"):
        try:
            await backup.async_restore(p, enc, password=pw)
        except BildschemaError as err:
            print("restore with", repr(pw), "->", err)
    await backup.async_restore(p, enc, password="sommar 2026")
    await asyncio.sleep(1.5)  # the restart after a restore
    hub = p.objects["calendars"]
    print("logins back:", [a["password"] for a in hub.accounts], [c["entity"] for c in hub.calendars])
    undo = sorted((data / "bildschema_backups").glob("*.zip"))
    with zipfile.ZipFile(undo[-1]) as zf:
        print("undo copy keeps logins:", "calendars" in json.loads(zf.read("bildschema.json")), oct(undo[-1].stat().st_mode & 0o777))
    # A damaged file is refused.
    bad = out / "bad.zip"
    bad.write_bytes(raw[:-40])
    try:
        await backup.async_restore(p, bad, password="sommar 2026")
    except BildschemaError as err:
        print("cut off file:", err)
    await app.async_stop()

asyncio.run(main())
