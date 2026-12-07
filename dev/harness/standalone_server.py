"""The standalone program with a fresh data folder, for testing in a browser (aiohttp/voluptuous stand-ins if
they aren't installed). Accounts: admin/admin1 (administrator), elsa/hemlig (user).
Usage: python3 dev/harness/standalone_server.py <port> [data folder]"""
import asyncio, io, os, pathlib, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core"), str(ROOT / "standalone")]
for mod, stub in (("aiohttp", "_aiohttp"), ("voluptuous", "_stubs")):
    try:
        __import__(mod)
    except ImportError:
        sys.path.insert(0, str(ROOT / "dev/stubtests" / stub))
port = int(sys.argv[1])
data = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp())
os.environ.setdefault("BILDSCHEMA_KEYBOARD_FILE", str(data / "keyboard"))
from bildschema_standalone import __main__ as cli, app as A  # noqa: E402

if not (data / ".storage/bildschema.users").exists():
    sys.argv = ["x", "setup", "--data", str(data), "--language", "sv"]; cli.main()
    for line, admin in (("admin\nadmin1\n", True), ("elsa\nhemlig\n", False)):
        sys.stdin = io.StringIO(line); sys.argv = ["x", "adduser", "--data", str(data)] + (["--admin"] if admin else []); cli.main()


if os.environ.get("FAKE_DEV"):
    sys.path.insert(0, str(ROOT / "dev/stubtests"))
    import fake_devices  # noqa: E402
    fake_devices.install()


async def main():
    app = A.App(data)
    await app.async_start()
    if os.environ.get("FAKE_CAL"):
        # Stand-in calendar servers: CalDAV at https://caldav.example.com (anna/secret), Google approves at once.
        sys.path.insert(0, str(ROOT / "dev/stubtests"))
        from fake_calendars import FakeCalDav, FakeGoogle  # noqa: PLC0415
        dav, goo = FakeCalDav(), FakeGoogle()
        goo.approve()

        async def route(method, url, **kw):
            return await (goo if "google" in url else dav).request(method, url, **kw)

        def patch():
            app.p.objects["calendars"].http.request = route
        patch()
        old = app.async_start

        async def start_again():
            await old()
            patch()
        app.async_start = start_again
    app.p.objects["manager"].settings["port"] = port
    await app.p.objects["server"].async_apply()
    await asyncio.Event().wait()

asyncio.run(main())
