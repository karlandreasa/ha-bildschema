"""The standalone version's devices: discovery parsing, adding/pairing (with stand-in drivers), the TV steps
(wake, note, open, put back), sound on speakers, and AirPlay through a stand-in cliairplay."""
import asyncio, json, os, pathlib, stat, sys, tempfile, textwrap

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "core"), str(ROOT / "standalone"), str(HERE)]
for mod, stub in (("aiohttp", "_aiohttp"), ("voluptuous", "_stubs")):
    try:
        __import__(mod)
    except ImportError:
        sys.path.insert(0, str(HERE / stub))

from bildschema_standalone.devices import discovery as D, drivers as DR  # noqa: E402
from bildschema_standalone import app as A, control as C  # noqa: E402
from bildschema_core import api  # noqa: E402
from bildschema_core.errors import BildschemaError  # noqa: E402

# ---------------------------------------------------------------- discovery parsing
cast = D.from_mdns("cast", "Google-Nest-Mini-abc._googlecast._tcp.local.", "192.168.1.20", 8009, {b"fn": b"K\xc3\xb6ket", b"md": b"Google Nest Mini", b"id": b"0123456789abcdef0123456789abcdef"})
ap = D.from_mdns("airplay", "Vardagsrum._airplay._tcp.local.", "192.168.1.30", 7000, {b"deviceid": b"AA:BB:CC:DD:EE:FF", b"model": b"AudioAccessory5,1", b"features": b"0x4A7FDFD5,0xBC177FDE"})
raop = D.from_mdns("raop", "AABBCCDDEEFF@Vardagsrum._raop._tcp.local.", "192.168.1.30", 7000, {b"am": b"AudioAccessory5,1", b"cn": b"0,1,2,3", b"et": b"0,3,5"})
merged = D.merge_airplay([cast, ap, raop])
print("found:", [(f.platform, f.name, f.uid, bool(f.raop)) for f in merged])
assert len(merged) == 2 and merged[1].raop["port"] == 7000
lg = D.from_ssdp(D.parse_ssdp(b"HTTP/1.1 200 OK\r\nST: urn:lge-com:service:webos-second-screen:1\r\nLOCATION: http://192.168.1.40:1105/\r\nUSN: uuid:1234::urn:lge\r\n\r\n"),
                 '<root xmlns="urn:schemas-upnp-org:device-1-0"><device><friendlyName>[LG] webOS TV OLED55</friendlyName><modelName>OLED55C1</modelName><UDN>uuid:abcd</UDN></device></root>')
print("ssdp:", lg.platform, lg.name, lg.host, lg.uid, lg.model)


# ---------------------------------------------------------------- stand-in drivers
class FakeTv(DR.Driver):
    needs_pairing = True
    log = []
    on = False

    async def pair_start(self):
        return {"step": "code"}

    async def pair_finish(self, code):
        if code != "1234":
            raise ValueError("wrong")
        self.dev["creds"]["ok"] = True
        await self.save()

    async def state(self):
        return {"on": FakeTv.on, "source": "HDMI 2" if FakeTv.on and not FakeTv.browser else ("Webbläsare" if FakeTv.on else None),
                "app_id": "com.webos.app.browser" if FakeTv.browser else "hdmi2", "volume": 0.3, "muted": False, "sources": ["HDMI 1", "HDMI 2", "Webbläsare"]}

    browser = False

    async def turn_on(self):
        FakeTv.log.append("turn_on"); FakeTv.on = True

    async def turn_off(self):
        FakeTv.log.append("turn_off"); FakeTv.on = False

    async def set_volume(self, level):
        FakeTv.log.append(f"volume {level}")

    async def select_source(self, source):
        FakeTv.log.append(f"source {source}")

    async def open_url(self, url):
        FakeTv.log.append("open " + url.split("?")[0]); FakeTv.browser = True

    async def press_ok(self):
        FakeTv.log.append("ok")

    async def close_browser(self, snap):
        FakeTv.log.append("close"); FakeTv.browser = False


class FakeSpeaker(DR.Driver):
    kind = "speaker"
    played = []

    async def play(self, url, path, volume):
        FakeSpeaker.played.append((self.dev["name"], url.rsplit("/", 2)[-2], volume))

    async def state(self):
        return {"on": True}


DR.DRIVERS["webos"] = FakeTv
DR.DRIVERS["sonos"] = FakeSpeaker
import bildschema_standalone.devices as DEV  # noqa: E402
DEV.DRIVERS["webos"] = FakeTv
DEV.DRIVERS["sonos"] = FakeSpeaker
C.TV_WAIT_SECONDS = 4
_sleep = asyncio.sleep


async def fast_sleep(s):
    await _sleep(min(s, 0.01))
C.asyncio.sleep = fast_sleep


async def main():
    data = pathlib.Path(tempfile.mkdtemp())
    app = A.App(data)
    await app.async_start()
    p = app.p
    hub = p.objects["devices"]
    admin = api.Caller(admin=True, token="t", sign=lambda path, ttl: path)
    hub._found = {f.key: f for f in [lg, D.Found("sonos", "Kök", "192.168.1.60", 1400, uid="RINCON_1")]}
    res = await api.run(p, admin, {"type": "bildschema/dev_add", "key": lg.key})
    print("add LG:", res["step"], res["entity"])
    flow = res["flow"]
    res = await api.run(p, admin, {"type": "bildschema/dev_flow", "flow": flow})
    print("flow:", res["step"])
    try:
        await api.run(p, admin, {"type": "bildschema/dev_code", "flow": flow, "code": "0000"})
    except BildschemaError as err:
        print("wrong code:", err)
    res = await api.run(p, admin, {"type": "bildschema/dev_code", "flow": flow, "code": "1234"})
    print("paired:", res["step"], [d["paired"] for d in res["devices"]])
    res = await api.run(p, admin, {"type": "bildschema/dev_add", "key": "sonos:RINCON_1"})
    print("add sonos:", res["step"], [d["entity"] for d in res["devices"]], "found left:", [f["added"] for f in res["found"]])
    try:
        await api.run(p, admin, {"type": "bildschema/dev_add", "platform": "webos", "host": ""})
    except BildschemaError as err:
        print("manual without host:", err)
    await api.run(p, admin, {"type": "bildschema/dev_update", "entity_id": "media_player.lg_webos_tv_oled55", "mac": "aa:bb:cc:dd:ee:ff"})
    st = await api.run(p, admin, {"type": "bildschema/dev_states"})
    print("states:", {k: (v["state"], v["attributes"]["device_class"], v["attributes"]["supported_features"]) for k, v in st["states"].items()})
    print("entities:", {k: v["platform"] for k, v in st["entities"].items()})

    # A screen on the LG TV: on (wake, note, volume, open, OK), end (close, input back, volume back, off).
    mgr = p.objects["manager"]
    mgr.settings["screens"] = [{"id": "s1", "type": "webos", "entity": "media_player.lg_webos_tv_oled55", "volume": 20, "turn_off": True, "press_ok": True}]
    screens = p.objects["screens"]
    print("on:", await screens.async_run(mgr.settings["screens"][0], "on"))
    await _sleep(0.05)
    print("snap:", screens.snap["s1"])
    print("end:", await screens.async_run(mgr.settings["screens"][0], "end"))
    print("tv log:", FakeTv.log)

    # Sound on the speaker.
    snd = mgr.sound_dir / "abc.mp3"
    mgr.sound_dir.mkdir(parents=True, exist_ok=True)
    snd.write_bytes(b"x")
    mgr.sound_path = lambda sid: snd if sid == "abc" else None
    await p.objects["sounds"]._deliver(["media_player.kok"], {"mode": "sound", "sound": "abc"}, 40, {}, True)
    print("played:", FakeSpeaker.played)
    try:
        await p.objects["sounds"]._deliver(["media_player.kok"], {"mode": "tts", "text": "hej"}, None, {}, True)
    except BildschemaError as err:
        print("tts:", err)
    await api.run(p, admin, {"type": "bildschema/dev_remove", "entity_id": "media_player.kok"})
    print("after remove:", [d["entity"] for d in hub.devices])
    f = json.loads((data / ".storage/bildschema.devices").read_text())
    print("stored:", [(d["platform"], d.get("mac"), d["creds"]) for d in f["data"]["devices"]], "dacp:", len(f["data"]["dacp"]))
    await app.async_stop()

    # ------------------------------------------------------------ AirPlay through a stand-in cliairplay
    tmp = pathlib.Path(tempfile.mkdtemp())
    fake = tmp / "cliairplay"
    fake.write_text(textwrap.dedent(f'''\
        #!{sys.executable}
        import sys, os, time, json
        args = sys.argv[1:]
        json.dump(args, open({str(tmp / "args.json")!r}, "w"))
        pipe = args[args.index("--cmdpipe") + 1]
        pcm = sys.stdin.buffer.read()
        cmd = open(pipe)
        print("[STATUS] connected", file=sys.stderr, flush=True)
        print(f"[STATUS] audio buffered_ms=500 bytes={{len(pcm)}}", file=sys.stderr, flush=True)
        log = []
        for line in cmd:
            log.append(line.strip())
            if line.strip() == "ACTION=START":
                print(f"[STATUS] started requested_unix_ms=0 at_unix_ms={{int(time.time()*1000)+50}}", file=sys.stderr, flush=True)
            if line.strip() == "ACTION=STOP":
                json.dump(log, open({str(tmp / "cmds.json")!r}, "w"))
                print("[STATUS] stopped", file=sys.stderr, flush=True)
                break
        '''))
    fake.chmod(0o755)
    ffm = tmp / "ffmpeg"
    ffm.write_text("#!/bin/sh\nhead -c 17640 /dev/zero\n")  # 0.1 s of silence
    ffm.chmod(0o755)
    os.environ["PATH"] = f"{tmp}:{os.environ['PATH']}"
    DR.CLIAIRPLAY = str(fake)
    dev = {"entity": "media_player.vardagsrum", "platform": "airplay", "name": "Vardagsrum", "host": "192.168.1.30", "port": 7000,
           "txt": ap.txt, "raop": raop.raop, "creds": {}}

    async def save():
        pass
    drv = DR.AirPlay(dev, save, tmp, lambda: "sv", dacp="ABCDEF0123456789")
    await drv.play("http://x/api/bildschema/sound/abc", snd, 0.5)
    print("cliairplay args:", json.loads((tmp / "args.json").read_text()))
    print("commands:", json.loads((tmp / "cmds.json").read_text()))

asyncio.run(main())
