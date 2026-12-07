"""Remote access with Tailscale: install through the root helper, connect (login link), connected, disconnect –
with a stand-in `tailscale` command and helper."""
import asyncio, json, os, pathlib, sys, tempfile, textwrap

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "core"), str(ROOT / "standalone"), str(HERE)]
for mod, stub in (("aiohttp", "_aiohttp"), ("voluptuous", "_stubs")):
    try:
        __import__(mod)
    except ImportError:
        sys.path.insert(0, str(HERE / stub))

TMP = pathlib.Path(tempfile.mkdtemp())
BIN = TMP / "bin"; BIN.mkdir()
STATE = TMP / "ts.json"
FAKE_TS = textwrap.dedent(f"""\
    #!{sys.executable}
    import json, sys
    p = {str(STATE)!r}
    st = json.load(open(p))
    cmd = sys.argv[1]
    if cmd == "status":
        print(json.dumps(st))
    elif cmd == "up":
        if st["BackendState"] != "Running":
            st.update(BackendState="NeedsLogin", AuthURL="https://login.tailscale.com/a/abc123")
            json.dump(st, open(p, "w")); print("To authenticate, visit: https://login.tailscale.com/a/abc123"); sys.exit(1)
    elif cmd == "down":
        st.update(BackendState="Stopped"); json.dump(st, open(p, "w"))
    """)
(TMP / "helper.sh").write_text(f"#!/bin/sh\n[ \"$1\" = tailscale-install ] || exit 2\ncat > {BIN}/tailscale <<'PY'\n{FAKE_TS}PY\nchmod +x {BIN}/tailscale\necho '{{\"BackendState\": \"NoState\"}}' > {STATE}\n")
(TMP / "helper.sh").chmod(0o755)
(BIN / "sudo").write_text('#!/bin/sh\n[ "$1" = "-n" ] && shift\nexec "$@"\n'); (BIN / "sudo").chmod(0o755)
os.environ["PATH"] = f"{BIN}:{os.environ['PATH']}"
os.environ["BILDSCHEMA_SYSTEM_HELPER"] = str(TMP / "helper.sh")

from bildschema_core import api  # noqa: E402
from bildschema_standalone import app as A  # noqa: E402


async def main():
    app = A.App(TMP / "data")
    await app.async_start()
    p = app.p
    admin = api.Caller(admin=True, token="t", sign=lambda path, ttl: path)
    run = lambda t: api.run(p, admin, {"type": f"bildschema/{t}"})  # noqa: E731
    print("before:", await run("ts_status"))
    await run("ts_install")
    for _ in range(50):
        await asyncio.sleep(0.1)
        st = await run("ts_status")
        if st["installed"] and not st.get("installing"):
            break
    print("installed:", st["installed"], st.get("state"))
    st = await run("ts_up")
    print("login:", st["state"], st["auth_url"])
    STATE.write_text(json.dumps({"BackendState": "Running", "Self": {"HostName": "raspberrypi", "DNSName": "raspberrypi.tail1234.ts.net.", "TailscaleIPs": ["100.64.0.5", "fd7a::5"]},
                                 "TailscaleIPs": ["100.64.0.5", "fd7a::5"]}))
    st = await run("ts_status")
    print("running:", st["state"], st["address"])
    assert st["address"] == "http://raspberrypi.tail1234.ts.net:8124/"
    st = await run("ts_down")
    print("after down:", st["state"])
    await app.async_stop()

asyncio.run(main())
