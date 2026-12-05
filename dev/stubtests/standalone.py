"""The standalone program for real (its web server on a free port, a temporary data folder): login, the panel's
commands with roles, files in Home Assistant's storage format, a restart, the helper for time zone/keyboard."""
import asyncio, json, os, pathlib, socket, stat, sys, tempfile, urllib.request, urllib.error
from http.cookiejar import CookieJar

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "core"), str(ROOT / "standalone")]
for mod, stub in (("aiohttp", "_aiohttp"), ("voluptuous", "_stubs")):
    try:
        __import__(mod)
    except ImportError:
        sys.path.insert(0, str(HERE / stub))

DATA = pathlib.Path(tempfile.mkdtemp())
HELPER = DATA / "helper.sh"
HELPER.write_text('#!/bin/sh\necho "$@" >> "$(dirname "$0")/helper.log"\n')
HELPER.chmod(0o755)
os.environ["BILDSCHEMA_SYSTEM_HELPER"] = str(HELPER)
os.environ["BILDSCHEMA_KEYBOARD_FILE"] = str(DATA / "keyboard")
(DATA / "keyboard").write_text('XKBMODEL="pc105"\nXKBLAYOUT="se"\n')
BIN = DATA / "bin"; BIN.mkdir()
(BIN / "sudo").write_text('#!/bin/sh\n[ "$1" = "-n" ] && shift\nexec "$@"\n'); (BIN / "sudo").chmod(0o755)
os.environ["PATH"] = f"{BIN}:{os.environ['PATH']}"

from bildschema_standalone import __main__ as cli, app as A, store  # noqa: E402


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


PORT = free_port()


class Client:
    def __init__(self):
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))

    def call(self, path, body=None, method=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data=data, method=method or ("POST" if body is not None else "GET"),
                                     headers={"Content-Type": "application/json"})
        try:
            with self.op.open(req, timeout=10) as r:
                raw = r.read(); return r.status, (json.loads(raw) if r.headers.get("Content-Type", "").startswith("application/json") else raw)
        except urllib.error.HTTPError as e:
            raw = e.read(); return e.code, (json.loads(raw) if raw[:1] == b"{" else raw)

    def ws(self, **msg):
        return self.call("/api/bildschema/ws", msg)


# The install script: language, and the first administrator over standard input.
sys.argv = ["x", "setup", "--data", str(DATA), "--language", "sv"]; assert cli.main() == 0
import io  # noqa: E402
sys.stdin = io.StringIO("Admin\nhemligt\n"); sys.argv = ["x", "adduser", "--admin", "--data", str(DATA)]; assert cli.main() == 0


async def main():
    f = json.loads((DATA / ".storage/bildschema.users").read_text())
    print("store format:", f["key"], f["version"], list(f["data"]), oct(stat.S_IMODE((DATA / ".storage/bildschema.users").stat().st_mode)))

    app = A.App(DATA)
    await app.async_start()
    app.p.objects["manager"].settings["port"] = PORT
    await app.p.objects["server"].async_apply()
    loop = asyncio.get_running_loop()
    run = lambda f, *a: loop.run_in_executor(None, f, *a)  # noqa: E731

    c = Client()
    st, html = await run(c.call, "/"); print("start page:", st, b"bildschema-panel" in html)
    print("me before:", (await run(c.call, "/api/bildschema/me"))[1])
    print("ws before login:", (await run(lambda: c.ws(type="bildschema/get")))[0])
    print("wrong password:", await run(c.call, "/api/bildschema/login", {"username": "admin", "password": "x"}))
    st, me = await run(c.call, "/api/bildschema/login", {"username": "ADMIN", "password": "hemligt"}); print("login:", st, me)
    st, data = await run(lambda: c.ws(type="bildschema/get")); print("get:", st, sorted(data)[:6], data["settings"]["port"])
    st, r = await run(lambda: c.ws(type="bildschema/user_save", name="Elsa", username="elsa", role="user", password="elsa1")); print("user_save:", st, [u["role"] for u in r["users"]])
    st, sy = await run(lambda: c.ws(type="bildschema/system")); print("system:", st, sy["language"], sy["keyboard"], len(sy["time_zones"]) > 300, "se" in sy["keyboards"])
    st, sy = await run(lambda: c.ws(type="bildschema/system_set", time_zone="Asia/Tokyo", keyboard="no")); print("system_set:", st, sy["time_zone"], (DATA / "helper.log").read_text().split("\n")[:2])
    st, js = await run(c.call, "/bildschema_static/bildschema-panel.js"); print("panel js:", st, b"class" in js)
    print("bad static name:", (await run(c.call, "/bildschema_static/..%2Fapi.py"))[0])
    st, z = await run(c.call, "/api/bildschema/backup"); print("backup:", st, z[:2])

    u = Client()
    await run(u.call, "/api/bildschema/login", {"username": "elsa", "password": "elsa1"})
    print("user me:", (await run(u.call, "/api/bildschema/me"))[1]["user"])
    print("user get:", (await run(lambda: u.ws(type="bildschema/get")))[0], "user remote:", (await run(lambda: u.ws(type="bildschema/remote")))[0])
    print("user backup:", (await run(u.call, "/api/bildschema/backup"))[0])
    print("remote page:", (await run(u.call, "/fjarrkontroll"))[0])
    key = app.p.objects["manager"].settings["key"]
    st, page = await run(c.call, f"/?k={key}"); print("display page:", st, b"bildschema-panel" not in page)

    # A restore restarts everything in the same process; the login stays.
    await app.async_restart()
    app.p.objects["manager"].settings["port"] = PORT
    await app.p.objects["server"].async_apply()
    print("after restart:", (await run(lambda: c.ws(type="bildschema/users")))[0])
    await run(c.call, "/api/bildschema/logout", {}); print("after logout:", (await run(lambda: c.ws(type="bildschema/get")))[0])
    await app.async_stop()

asyncio.run(main())
