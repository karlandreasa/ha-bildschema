"""Imports every module of the integration with Home Assistant replaced by stand-ins, and creates the
manager, boards and display server with a stand-in hass – catches wrong names and imports after moves."""
import asyncio, importlib, importlib.abc, importlib.machinery, pathlib, sys, tempfile, types
from unittest.mock import MagicMock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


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
# Things used as base classes / decorators must be real classes / pass-through functions.
for name in ["homeassistant.helpers.entity", "homeassistant.components.select", "homeassistant.components.switch",
             "homeassistant.components.http", "homeassistant.config_entries"]:
    importlib.import_module(name)
sys.modules["homeassistant.helpers.entity"].Entity = type("Entity", (), {})
sys.modules["homeassistant.components.select"].SelectEntity = type("SelectEntity", (), {})
sys.modules["homeassistant.components.switch"].SwitchEntity = type("SwitchEntity", (), {})
sys.modules["homeassistant.components.http"].HomeAssistantView = type("HomeAssistantView", (), {})
sys.modules["homeassistant.config_entries"].ConfigFlow = type("ConfigFlow", (), {"__init_subclass__": classmethod(lambda cls, **kw: None)})
importlib.import_module("homeassistant.exceptions").HomeAssistantError = type("HomeAssistantError", (Exception,), {})
ident = lambda *a, **k: (a[0] if a and callable(a[0]) and not k else (lambda f: f))  # noqa: E731
ws = importlib.import_module("homeassistant.components.websocket_api")
ws.websocket_command = lambda schema: (lambda f: f)
ws.require_admin = lambda f: f
ws.async_response = lambda f: f
importlib.import_module("homeassistant.core").callback = lambda f: f

pkg = "custom_components.bildschema"
mods = sorted(p.stem for p in (ROOT / "custom_components/bildschema").glob("*.py") if p.stem != "__init__")
importlib.import_module(pkg)
for m in mods:
    importlib.import_module(f"{pkg}.{m}")
print("imported:", ", ".join(mods))

tmp = tempfile.mkdtemp()
hass = MagicMock()
hass.data = {}
hass.config.path = lambda *p: str(pathlib.Path(tmp, *p))
hass.config.language = "sv"
hass.config.media_dirs = {}
mgr = importlib.import_module(f"{pkg}.manager").BildschemaManager(hass)
boards = importlib.import_module(f"{pkg}.boards").BoardManager(hass, mgr)
server = importlib.import_module(f"{pkg}.server").DisplayServer(hass, mgr)
assert mgr.p.path("x") == str(pathlib.Path(tmp, "x")) and boards.p is mgr.p and server.p is mgr.p
assert mgr.builtin_dir.is_dir(), mgr.builtin_dir
from custom_components.bildschema.core import server as core_server  # noqa: E402
assert core_server.DISPLAY_HTML.is_file(), core_server.DISPLAY_HTML
print("created: manager, boards, server; builtin sounds and display page found")

screens = importlib.import_module(f"{pkg}.screens").ScreenControl(hass, mgr)
sounds = importlib.import_module(f"{pkg}.sound").SoundScheduler(hass, mgr)
light = importlib.import_module(f"{pkg}.wakelight").WakeLight(hass, mgr)
from custom_components.bildschema.core import screens as cs, sound as cso, wakelight as cw  # noqa: E402
assert type(screens).async_run is not cs.ScreenControl.async_run
assert type(sounds)._deliver is not cso.SoundScheduler._deliver
for name in ("_light", "_light_on", "_light_off", "_light_snapshot", "_light_restore"):
    assert getattr(type(light), name) is not getattr(cw.WakeLight, name), name
assert screens.p is mgr.p and sounds.p is mgr.p and light.p is mgr.p
print("created: screens, sounds, wake-up light – HA drivers in place")

registered = []
ws.async_register_command = lambda h, handler: registered.append(handler)
hass.http.register_view = lambda v: None
importlib.import_module(f"{pkg}.websocket").async_register(hass)
from custom_components.bildschema.core import api as core_api  # noqa: E402
assert len(registered) == len(core_api.COMMANDS) == 31, (len(registered), len(core_api.COMMANDS))
print(f"websocket: {len(registered)} commands registered from the core")
