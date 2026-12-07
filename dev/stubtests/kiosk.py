"""The computer's own screen (standalone): the screen is added once when the kiosk is on, /kiosk sends the browser
to the display page with the login QR code, after that time it is turned off if nothing is to be shown (outputs off
via wlr-randr + HDMI-CEC standby), on/off from the panel, Settings → The computer turns the kiosk off and on –
with stand-ins for systemctl, wlr-randr, cec-client and the root helper."""
import asyncio, http.client, os, pathlib, socket, sys, tempfile, textwrap

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "core"), str(ROOT / "standalone")]
for mod, stub in (("aiohttp", "_aiohttp"), ("voluptuous", "_stubs")):
    try:
        __import__(mod)
    except ImportError:
        sys.path.insert(0, str(HERE / stub))

TMP = pathlib.Path(tempfile.mkdtemp())
BIN = TMP / "bin"; BIN.mkdir()
LOG = TMP / "log"
ENABLED = TMP / "enabled"
RUNTIME = TMP / "kiosk-run"; RUNTIME.mkdir()
RUN = TMP / "run"; RUN.mkdir()
UNIT = TMP / "bildschema-kiosk.service"; UNIT.write_text("[Unit]\n")
ENABLED.write_text("enabled")
# cage's Wayland socket
sock = socket.socket(socket.AF_UNIX); sock.bind(str(RUNTIME / "wayland-0")); (RUNTIME / "wayland-0.lock").write_text("")


def tool(name, body):
    (BIN / name).write_text("#!/bin/sh\n" + textwrap.dedent(body)); (BIN / name).chmod(0o755)


tool("sudo", '[ "$1" = "-n" ] && shift\nexec "$@"\n')
tool("systemctl", f"""\
    case "$1" in
      is-enabled) cat {ENABLED} ;;
      is-active) [ "$(cat {ENABLED})" = enabled ] ;;
    esac
    """)
tool("wlr-randr", f"""\
    if [ $# = 0 ]; then printf 'HDMI-A-1 "Samsung (HDMI-A-1)"\\n  Enabled: yes\\n'; exit 0; fi
    echo "wlr-randr $* [$WAYLAND_DISPLAY $XDG_RUNTIME_DIR]" >> {LOG}
    """)
tool("cec-client", f'echo "cec $(cat)" >> {LOG}\n')
tool("ffmpeg", f'echo "ffmpeg $*" | sed "s|-i [^ ]*/|-i .../|" >> {LOG}\n')
CARDS = TMP / "cards"
CARDS.write_text(" 0 [vc4hdmi        ]: vc4-hdmi - vc4-hdmi\n                      vc4-hdmi\n 1 [Headphones     ]: bcm2835_headpho - bcm2835 Headphones\n")
tool("helper", f"""\
    echo "helper $*" >> {LOG}
    [ "$1 $2" = "kiosk on" ] && echo enabled > {ENABLED}
    [ "$1 $2" = "kiosk off" ] && echo disabled > {ENABLED}
    exit 0
    """)
os.environ.update(PATH=f"{BIN}:{os.environ['PATH']}", BILDSCHEMA_SYSTEM_HELPER=str(BIN / "helper"), BILDSCHEMA_KIOSK_UNIT=str(UNIT),
                  BILDSCHEMA_KIOSK_RUNTIME=str(RUNTIME), BILDSCHEMA_RUN_DIR=str(RUN), BILDSCHEMA_ASOUND_CARDS=str(CARDS))

from bildschema_core import api  # noqa: E402
from bildschema_standalone import app as A, kiosk  # noqa: E402

kiosk.QR_SECONDS = 1  # (two minutes for real)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


def get(port, path):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request("GET", path)
    r = c.getresponse()
    return r.status, r.getheader("Location"), r.read().decode()


def log():
    lines = LOG.read_text().splitlines() if LOG.exists() else []
    LOG.write_text("")
    return lines


async def main():
    port = free_port()
    app = A.App(TMP / "data")
    app.p.objects  # noqa: B018
    await app.async_start()
    p = app.p
    mgr = p.objects["manager"]
    mgr.settings["port"] = port
    await p.objects["server"].async_apply()
    local = [s for s in mgr.settings["screens"] if s["type"] == "local"]
    print("screen added:", len(local), local[0]["name"], local[0]["turn_off"])
    print("port file:", (RUN / "port").read_text().strip() == str(port))
    loop = asyncio.get_running_loop()
    st, loc, _ = await loop.run_in_executor(None, get, port, "/kiosk")
    print("kiosk:", st, loc.startswith(f"http://127.0.0.1:{port}/?"), f"screen={local[0]['id']}" in loc, "qr=" in loc, "k=" in loc)
    st, _, url = await loop.run_in_executor(None, get, port, "/api/bildschema/login_url")
    print("login url:", st, url.startswith("http://"), url.endswith(f":{port}/"))
    # Nothing to show: off after the QR code's time, both ways.
    await asyncio.sleep(kiosk.QR_SECONDS + 5.5)
    print("after QR:", log(), p.objects["screens"].pi_on.get(local[0]["id"]))
    admin = api.Caller(admin=True, token="t", sign=lambda path, ttl: path)
    r = await api.run(p, admin, {"type": "bildschema/test_screen", "screen": local[0], "action": "on"})
    print("on:", r, log())
    # The page's sounds: not in the kiosk browser, straight to HDMI or the 3.5 mm socket while the screen is on.
    sounds = p.objects["sounds"]
    item = {"browser": True, "players": []}
    print("extra players:", sounds._extra_players(item), sounds._extra_players({"browser": False}))
    cue = {"mode": "sound", "sound": "builtin:pling"}
    await sounds._deliver([kiosk.LOCAL_AUDIO], cue, 50, {}, False); await asyncio.sleep(0.5)
    print("hdmi:", log())
    await api.run(p, admin, {"type": "bildschema/system_set", "audio_output": "analog"})
    await sounds._deliver([kiosk.LOCAL_AUDIO], cue, None, {}, False); await asyncio.sleep(0.5)
    print("3.5 mm:", log())
    p.objects["screens"].pi_on[local[0]["id"]] = False
    await sounds._deliver([kiosk.LOCAL_AUDIO], cue, None, {}, False); await asyncio.sleep(0.5)
    print("screen off:", log())
    p.objects["screens"].pi_on[local[0]["id"]] = True
    sy = await api.run(p, admin, {"type": "bildschema/system"})
    print("system kiosk:", sy["kiosk"], sy["audio_output"])
    sy = await api.run(p, admin, {"type": "bildschema/system_set", "kiosk": "off"})
    print("kiosk off:", sy["kiosk"], log())
    try:
        await api.run(p, admin, {"type": "bildschema/test_screen", "screen": local[0], "action": "on"})
    except Exception as err:  # noqa: BLE001
        print("on when off:", err)
    # Removed from Screens: it isn't added again (also not when the kiosk is turned on again).
    mgr.settings["screens"] = []
    await mgr.async_save()
    sy = await api.run(p, admin, {"type": "bildschema/system_set", "kiosk": "on"})
    await app.async_restart()
    print("kiosk on again:", sy["kiosk"], log(), "screens:", p.objects["manager"].settings["screens"])
    await app.async_stop()

asyncio.run(main())
