"""The TV and Raspberry Pi steps in Home Assistant, with a stand-in hass that records every service call and
pause: switching on (wake, note, volume, open the page, OK), putting back and turning off.
Written before the steps moved to the core, so the sequence can be compared (`--print` shows it all)."""
import asyncio, importlib, importlib.abc, importlib.machinery, pathlib, sys, tempfile, time, types
from unittest.mock import MagicMock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
VERBOSE = "--print" in sys.argv


class _Stub(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    PREFIXES = ("homeassistant", "voluptuous", "asyncssh", "cryptography", "aiohttp")

    def find_spec(self, name, path, target=None):
        if name.split(".")[0] in self.PREFIXES:
            return importlib.machinery.ModuleSpec(name, self, is_package=True)
        return None

    def create_module(self, spec):
        m = MagicMock(name=spec.name)
        m.__path__ = []
        m.__spec__ = spec
        return m

    def exec_module(self, module):
        pass


sys.meta_path.insert(0, _Stub())
HAError = importlib.import_module("homeassistant.exceptions").HomeAssistantError = type("HomeAssistantError", (Exception,), {})
importlib.import_module("homeassistant.core").callback = lambda f: f
er = importlib.import_module("homeassistant.helpers.entity_registry")


class Store:
    def __init__(self, hass, version, key):
        self.data = None

    async def async_load(self):
        return self.data

    async def async_save(self, data):
        self.data = data

    def async_delay_save(self, func, delay=0):
        self.data = func()


importlib.import_module("homeassistant.helpers.storage").Store = Store
screens_mod = importlib.import_module("custom_components.bildschema.screens")
manager_mod = importlib.import_module("custom_components.bildschema.manager")

# ------------------------------------------------------------------ time: pauses are recorded, not waited
LOG: list = []
CLOCK = [1000.0]
_real_sleep = asyncio.sleep


async def fake_sleep(s, *a, **k):
    if s:
        LOG.append(("sleep", s))
        CLOCK[0] += s
    await _real_sleep(0)


asyncio.sleep = fake_sleep
time.time = lambda: CLOCK[0]


# ------------------------------------------------------------------ a stand-in hass with TVs
class State:
    def __init__(self, state, attributes):
        self.state = state
        self.attributes = attributes


class Entry:
    def __init__(self, entity_id, platform, device_id, domain):
        self.entity_id, self.platform, self.device_id, self.domain, self.disabled_by = entity_id, platform, device_id, domain, None


class Hass:
    def __init__(self, tmp):
        self.data = {}
        self.config = types.SimpleNamespace(path=lambda *p: str(pathlib.Path(tmp, *p)), language="sv", media_dirs={}, time_zone="UTC")
        self.states = types.SimpleNamespace(get=lambda e: self._states.get(e))
        self._states: dict = {}
        self.services = types.SimpleNamespace(async_call=self._call)
        self.registry: dict = {}
        self.tasks: list = []
        self.tv: dict = {}  # entity -> how it reacts
        self.fail: list = []  # (domain, service) to fail once

    def async_create_task(self, coro):
        self.tasks.append(coro)  # run after the step, so their calls are listed separately

    async def async_add_executor_job(self, func, *args):
        return func(*args)

    async def _call(self, domain, service, data, blocking=False):
        LOG.append(("call", domain, service, data))
        if (domain, service) in self.fail:
            self.fail.remove((domain, service))
            raise RuntimeError(f"{domain}.{service} failed")
        entity = data.get("entity_id")
        tv = self.tv.get(entity) or {}
        st = self._states.get(entity)
        if domain == "media_player" and service == "turn_on" and tv.get("wakes", True):
            self._states[entity] = State("on", {**(st.attributes if st else {}), **tv.get("on_attrs", {})})
        elif service == "turn_off":
            self._states[entity] = State("off", {k: v for k, v in st.attributes.items() if k == "supported_features"})
        elif service == "select_source":
            st.attributes["source"] = data["source"]
        elif domain == "webostv" and service == "command" and data["command"].startswith("system.launcher/") and data["command"] != "system.launcher/close":
            if tv.get("browser_opens", True):
                st.attributes["source"] = "Webbläsare"
                st.attributes["app_id"] = "com.webos.app.browser"
        elif (domain == "androidtv" and data.get("command", "").startswith("am start")) or (service == "play_media" and data.get("media_content_type") == "url"):
            st.attributes["app_id"] = "com.tvbro"
        elif domain == "webostv" and service == "button":
            self.seen_after_ok(entity)

    def seen_after_ok(self, entity):
        if self.tv.get(entity, {}).get("ok_reaches"):
            screens = self.data["bildschema"]["screens"]
            screens.seen[self.tv[entity]["screen"]] = {"at": CLOCK[0] + 1, "fullscreen": True}


tmp = tempfile.mkdtemp()
pathlib.Path(tmp, ".storage").mkdir()
hass = Hass(tmp)


def reg_get(_hass):
    return types.SimpleNamespace(async_get=lambda e: hass.registry.get(e))


er.async_get = reg_get
er.async_entries_for_device = lambda reg, device_id: [x for x in hass.registry.values() if x.device_id == device_id]
screens_mod.er = er


def add_tv(entity, platform, state="off", attrs=None, remote=False, **behaviour):
    hass.registry[entity] = Entry(entity, platform, "dev_" + entity, "media_player")
    if remote:
        rid = "remote." + entity.split(".", 1)[1]
        hass.registry[rid] = Entry(rid, platform, "dev_" + entity, "remote")
    hass._states[entity] = State(state, dict(attrs or {}))
    hass.tv[entity] = behaviour


# ------------------------------------------------------------------ SSH stand-in
class FakeConn:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def run(self, command, check=False):
        LOG.append(("ssh", command[-120:]))
        return types.SimpleNamespace(exit_status=0, stdout="pi · /usr/bin/chromium\n", stderr="")


class FakeKey:
    def export_private_key(self):
        return b"PRIVATE"

    def export_public_key(self):
        return b"ssh-ed25519 AAAA bildschema\n"


fake_ssh = types.SimpleNamespace(
    connect=lambda **kw: (LOG.append(("ssh-connect", {k: v for k, v in kw.items() if k != "client_keys"})), FakeConn())[1],
    generate_private_key=lambda *a, **k: FakeKey(), import_private_key=lambda b: FakeKey())


async def main():
    mgr = manager_mod.BildschemaManager(hass)
    await mgr.async_load()
    mgr.settings.update(port=8123, key="nyckel", require_key=True)
    sc = screens_mod.ScreenControl(hass, mgr)
    await sc.async_load()
    sc.p.local_host = lambda: "192.168.1.5"
    boards = MagicMock()

    async def stop_showing(where):
        LOG.append(("boards", "stop", where))

    boards.async_stop_showing = stop_showing
    hass.data["bildschema"] = {"manager": mgr, "screens": sc, "boards": boards}

    async def _asyncssh():
        return fake_ssh

    sc._asyncssh = _asyncssh

    full = []

    async def step(title, screen, action):
        LOG.clear()
        try:
            text = await sc.async_run(screen, action)
        except Exception as err:  # noqa: BLE001
            kind = "HomeAssistantError" if isinstance(err, HAError) else type(err).__name__
            text = f"{kind}: {err}"
        tasks = list(hass.tasks)
        hass.tasks.clear()
        if tasks:
            LOG.append(("--- in the background",))
            for t in tasks:
                await t
        snap = {k: v for k, v in sc.snap.get(screen["id"], {}).items() if k != "at"}
        lines = [f"== {title}: {text}"]
        prev = None
        for item in LOG:
            if item[0] == "sleep" and prev and prev[0] == "sleep" and prev[1] == item[1]:
                prev[2] += 1
                continue
            prev = [item[0], item[1] if len(item) > 1 else None, 1, item] if item[0] == "sleep" else None
            lines.append(prev if prev else item)
        out = [f"   sleep {p[1]} x{p[2]}" if isinstance(p, list) else (p if isinstance(p, str) else f"   {p}") for p in lines]
        out.append(f"   snap: {snap}")
        full.extend(out)
        if VERBOSE:
            print("\n".join(out))
        return text

    # LG webOS, off, woken (first launch fails → legacy "open"), volume and mute, OK reaches the page.
    add_tv("media_player.lg", "webostv", attrs={"supported_features": 4 | 8},
           on_attrs={"source": "HDMI 2", "app_id": "com.webos.app.hdmi2", "source_list": ["HDMI 1", "HDMI 2", "Netflix"],
                     "volume_level": 0.4, "is_volume_muted": True}, ok_reaches=True, screen="lg")
    lg = {"id": "lg", "type": "webos", "entity": "media_player.lg", "mac": "aa:bb:cc:dd:ee:ff", "volume": 20, "turn_off": True}
    hass.fail.append(("webostv", "command"))
    screens_mod.send_wol = lambda mac: LOG.append(("wol", mac))
    t = await step("webos on", lg, "on")
    assert t.startswith("Sidan öppnad") and "Webbläsare" in t, t
    assert sc.snap["lg"]["source"] == "HDMI 2" and sc.snap["lg"]["was_on"] is False
    assert await step("webos test", lg, "test") == "Påslagen"
    # Something else is shown right after (TV still on, page reporting): nothing is sent to the TV.
    sc.seen["lg"] = {"at": CLOCK[0], "fullscreen": True}
    t = await step("webos on again (page open)", lg, "on")
    assert t == "Visar redan sidan", t
    # The page dropped out of full screen (reloaded itself): OK is pressed – once a minute at most.
    mgr.settings["screens"] = [lg]
    for report in range(2):
        LOG.clear()
        sc.seen["lg"] = {"at": CLOCK[0], "fullscreen": False, "fs_tried": "0"}
        sc.page_report("lg")
        for task in list(hass.tasks):
            await task
        hass.tasks.clear()
        pressed = [x for x in LOG if x[0] == "call" and x[2] == "button"]
        assert len(pressed) == (1 if report == 0 else 0), (report, LOG)
    sc.seen.pop("lg")
    t = await step("webos end", lg, "end")
    assert t == "Avstängd" and hass._states["media_player.lg"].state == "off", t
    assert "lg" not in sc.snap

    # Already on: input and volume back, left on.
    hass._states["media_player.lg"] = State("on", {"supported_features": 12, "source": "Netflix", "app_id": "netflix",
                                                   "source_list": ["HDMI 1", "HDMI 2", "Netflix"], "volume_level": 0.3, "is_volume_muted": False})
    hass.tv["media_player.lg"]["ok_reaches"] = False
    await step("webos on (was on, OK never seen)", lg, "on")
    t = await step("webos end (was on)", lg, "end")
    assert t.startswith("Återställd (tv:n var på innan)") and hass._states["media_player.lg"].attributes["source"] == "Netflix", t
    await step("webos off now", lg, "off")

    # Browser never opens: stays on HDMI.
    hass.tv["media_player.lg"]["browser_opens"] = False
    t = await step("webos stays on HDMI", {**lg, "press_ok": False}, "on")
    assert "står kvar" in t, t
    await step("webos end after failure", {**lg, "off_source": "HDMI 1"}, "end")

    # Doesn't wake.
    add_tv("media_player.dead", "webostv", wakes=False)
    t = await step("webos never wakes", {"id": "dead", "type": "webos", "entity": "media_player.dead"}, "on")
    assert "Quick Start" in t, t
    t = await step("no entity", {"id": "x", "type": "webos"}, "on")
    assert "Välj tv:n" in t, t

    # Android TV over ADB: was showing an app; back to it at the end.
    add_tv("media_player.shield", "androidtv", attrs={"supported_features": 12},
           on_attrs={"source": "YouTube", "app_id": "com.google.youtube", "source_list": [], "volume_level": 0.5})
    shield = {"id": "shield", "type": "android", "entity": "media_player.shield", "volume": 30, "turn_off": True}
    t = await step("android adb on", shield, "on")
    assert sc.snap["shield"]["browser_app"] == "com.tvbro", sc.snap
    await step("android adb end", shield, "end")
    # Android TV Remote with a remote entity, already on with the home screen.
    add_tv("media_player.gtv", "androidtv_remote", state="on", remote=True,
           attrs={"supported_features": 8, "app_id": "com.google.android.apps.tv.launcherx", "source": None})
    gtv = {"id": "gtv", "type": "android", "entity": "media_player.gtv"}
    await step("android remote on", gtv, "on")
    await step("android remote end", gtv, "end")
    add_tv("media_player.other", "cast", state="on")
    t = await step("android wrong integration", {"id": "o", "type": "android", "entity": "media_player.other"}, "on")
    assert "Android Debug Bridge" in t, t

    # Samsung: browser among the sources, a remote; end without changing input.
    add_tv("media_player.sam", "samsungtv", remote=True, attrs={"supported_features": 4},
           on_attrs={"source": "TV", "source_list": ["TV", "HDMI", "Internet"]})
    sam = {"id": "sam", "type": "samsung", "entity": "media_player.sam", "off_source": "", "turn_off": True}
    t = await step("samsung on", sam, "on")
    assert "startsida" in t, t
    await step("samsung end", sam, "end")
    # Samsung without a browser source or remote.
    add_tv("media_player.sam2", "samsungtv", state="on", attrs={"source_list": ["TV"]})
    await step("samsung (no browser, no remote) on", {"id": "sam2", "type": "samsung", "entity": "media_player.sam2"}, "on")
    await step("samsung end, input chosen", {"id": "sam2", "type": "samsung", "entity": "media_player.sam2", "off_source": "TV"}, "end")

    # Raspberry Pi over SSH.
    pi = {"id": "pi", "type": "pi", "host": "pi.local", "username": "pi", "cec": True, "turn_off": True}
    t = await step("pi test", pi, "test")
    assert t.startswith("pi ·"), t
    await step("pi on", pi, "on")
    assert sc.pi_on["pi"] is True
    await step("pi end", pi, "end")
    assert sc.pi_on["pi"] is False
    t = await step("pi end (left on)", {**pi, "turn_off": False}, "end")
    assert t == "Lämnad på", t
    await step("pi with password", {**pi, "auth": "password", "password": "x", "port": "2222"}, "test")
    t = await step("pi without host", {"id": "p2", "type": "pi"}, "test")
    assert "Fyll i" in t, t
    assert (await sc.async_public_key()).startswith("ssh-ed25519")

    # The whole sequence, kept to compare with (the steps are the same in the core).
    golden = pathlib.Path(__file__).with_name("ha_screens.golden")
    text = "\n".join(str(x) for x in full) + "\n"
    if "--save" in sys.argv:
        golden.write_text(text)
    elif golden.exists() and golden.read_text() != text:
        import difflib
        sys.stdout.writelines(difflib.unified_diff(golden.read_text().splitlines(True), text.splitlines(True), "before", "now"))
        raise SystemExit("the TV steps changed (run with --save if that is intended)")
    print(f"ok: {len(full)} lines, same as before")


asyncio.run(main())
