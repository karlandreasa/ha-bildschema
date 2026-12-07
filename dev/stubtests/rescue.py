"""Bildschema OS: the first administrator on the web page and the reserve login in code.txt – every case from
CLAUDE.md, with the real server and a stand-in root helper that writes code.txt."""
import asyncio, json, os, pathlib, socket, sys, tempfile, urllib.error, urllib.request
from http.cookiejar import CookieJar

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "core"), str(ROOT / "standalone")]
for mod, stub in (("aiohttp", "_aiohttp"), ("voluptuous", "_stubs")):
    try:
        __import__(mod)
    except ImportError:
        sys.path.insert(0, str(HERE / stub))

TMP = pathlib.Path(tempfile.mkdtemp())
CODE = TMP / "boot" / "code.txt"; CODE.parent.mkdir()
BIN = TMP / "bin"; BIN.mkdir()
(BIN / "sudo").write_text('#!/bin/sh\n[ "$1" = "-n" ] && shift\nexec "$@"\n'); (BIN / "sudo").chmod(0o755)
(TMP / "helper").write_text(f"#!/bin/sh\n[ \"$1 $2\" = 'codefile reset' ] && printf 'användare=\\r\\nlösenord=\\r\\n' > {CODE}\n")
(TMP / "helper").chmod(0o755)
os.environ.update(PATH=f"{BIN}:{os.environ['PATH']}", BILDSCHEMA_SYSTEM_HELPER=str(TMP / "helper"), BILDSCHEMA_CODE_FILE=str(CODE))

from bildschema_standalone import app as A  # noqa: E402


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


PORT = free_port()


class Client:
    def __init__(self):
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))

    def call(self, path, body=None):
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data=None if body is None else json.dumps(body).encode(),
                                     method="POST" if body is not None else "GET", headers={"Content-Type": "application/json"})
        try:
            with self.op.open(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")


async def main():
    loop = asyncio.get_running_loop()
    run = lambda f, *a: loop.run_in_executor(None, f, *a)  # noqa: E731
    app = A.App(TMP / "data")

    async def start():
        await app.async_start()
        app.p.objects["manager"].settings["port"] = PORT
        await app.p.objects["server"].async_apply()

    def me(c):
        d = c.call("/api/bildschema/me")[1]
        return {k: d.get(k) for k in ("setup", "code", "admins")} | {"user": (d["user"] or {}).get("username"), "temp": (d["user"] or {}).get("temporary")}

    # 1. A new card: no code.txt yet (made at the first start), no administrator -> the form.
    await start()
    c = Client()
    print("1 new:", await run(me, c), repr(CODE.read_bytes()))
    print("1 setup:", await run(c.call, "/api/bildschema/setup", {"username": "andreas", "password": "hemligt"}))
    print("1 after:", await run(me, c), "ws:", (await run(c.call, "/api/bildschema/ws", {"type": "bildschema/users"}))[0])
    print("1 form closed:", (await run(Client().call, "/api/bildschema/setup", {"username": "x", "password": "xxxx"}))[0])

    # 2. code.txt filled in (on another computer), administrators exist: the note, the reserve login works until
    #    an ordinary administrator logs in – then the file is emptied and the reserve login ends.
    CODE.write_bytes("﻿användare= Hjälp \r\nlösenord=räddning\r\n".encode())
    await app.async_restart(); app.p.objects["manager"].settings["port"] = PORT; await app.p.objects["server"].async_apply()
    r = Client()
    print("2 page:", await run(me, r))
    print("2 code login:", (await run(r.call, "/api/bildschema/login", {"username": "hjälp", "password": "räddning"}))[0], await run(me, r),
          "ws:", (await run(r.call, "/api/bildschema/ws", {"type": "bildschema/users"}))[0])
    await run(r.call, "/api/bildschema/logout", {})
    print("2 again after logout:", (await run(r.call, "/api/bildschema/login", {"username": "Hjälp", "password": "räddning"}))[0])
    print("2 wrong:", (await run(Client().call, "/api/bildschema/login", {"username": "hjälp", "password": "x"}))[0])
    a = Client()
    print("2 admin login:", (await run(a.call, "/api/bildschema/login", {"username": "andreas", "password": "hemligt"}))[0], repr(CODE.read_bytes()))
    print("2 code session ended:", (await run(r.call, "/api/bildschema/ws", {"type": "bildschema/users"}))[0], "code now:", (await run(me, Client()))["code"])

    # 3. No administrator but code.txt filled in: no open form, log in with code.txt.
    app.p.objects["users"].users = []
    CODE.write_text("användare=elsa\nlösenord=1234\n")
    await app.async_restart(); app.p.objects["manager"].settings["port"] = PORT; await app.p.objects["server"].async_apply()
    print("3 page:", await run(me, Client()), "form:", (await run(Client().call, "/api/bildschema/setup", {"username": "x", "password": "xxxx"}))[0])
    print("3 code login:", (await run(Client().call, "/api/bildschema/login", {"username": "elsa", "password": "1234"}))[0])

    # 4. No administrator, empty file: the form.
    CODE.write_text("användare=\nlösenord=\n")
    await app.async_restart(); app.p.objects["manager"].settings["port"] = PORT; await app.p.objects["server"].async_apply()
    print("4 page:", await run(me, Client()))
    print("4 setup:", (await run(Client().call, "/api/bildschema/setup", {"username": "andreas", "password": "hemligt"}))[0])

    # 5. code.txt deleted, administrators exist: the form anyway (once), the file is made again; the old account stays.
    CODE.unlink()
    await app.async_restart(); app.p.objects["manager"].settings["port"] = PORT; await app.p.objects["server"].async_apply()
    print("5 page:", await run(me, Client()), CODE.exists())
    await app.async_restart(); app.p.objects["manager"].settings["port"] = PORT; await app.p.objects["server"].async_apply()
    print("5 still after a restart:", (await run(me, Client()))["setup"])
    print("5 setup:", (await run(Client().call, "/api/bildschema/setup", {"username": "ny", "password": "nytt1"}))[0],
          "accounts:", sorted(u["username"] for u in app.p.objects["users"].users), "form:", (await run(me, Client()))["setup"])
    await app.async_stop()

asyncio.run(main())
