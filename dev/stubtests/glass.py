"""The blurred "glass" made by the server (instead of a canvas + blur filter in the browser): size, format, and that
the picture's own edges are drawn out (a picture with a red left edge gives a red-ish left side)."""
import io, pathlib, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core")]
from PIL import Image  # noqa: E402

from bildschema_core.manager import _make_glass  # noqa: E402

tmp = pathlib.Path(tempfile.mkdtemp()) / "p.png"
img = Image.new("RGB", (200, 200), (40, 90, 200))
img.paste((220, 30, 30), (0, 0, 20, 200))
img.save(tmp)
data = _make_glass(tmp, 0, {"ar": 0.5, "ex": 0.06, "ey": 0.06, "ew": 0.88, "eh": 0.88, "x": 50, "y": 50, "z": 1, "b": 0.012, "w": 96})
out = Image.open(io.BytesIO(data))
print("format:", out.format, out.size)
left, mid = out.getpixel((2, 24)), out.getpixel((48, 24))
print("left red-ish:", left[0] > left[2], "middle blue-ish:", mid[2] > mid[0])

# The panel's previews ask for the same glass through the command bildschema/glass.
import asyncio, base64  # noqa: E402
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "standalone")]
for mod, stub in (("aiohttp", "_aiohttp"), ("voluptuous", "_stubs")):
    try:
        __import__(mod)
    except ImportError:
        sys.path.insert(0, str(HERE / stub))
from bildschema_core import api  # noqa: E402
from bildschema_standalone import app as A  # noqa: E402


async def via_command():
    app = A.App(pathlib.Path(tempfile.mkdtemp()) / "data")
    await app.async_start()
    image = await app.p.objects["manager"].async_add_image_bytes(tmp.read_bytes(), "p")
    admin = api.Caller(admin=True, token="t", sign=lambda path, ttl: path)
    q = {"ar": 0.5, "ex": 0.06, "ey": 0.06, "ew": 0.88, "eh": 0.88, "x": 50, "y": 50, "z": 1, "b": 0.012, "w": 96}
    res = await api.run(app.p, admin, {"type": "bildschema/glass", "image_id": image["id"], "p": q})
    png = Image.open(io.BytesIO(base64.b64decode(res["url"].split(",", 1)[1])))
    print("command:", res["url"][:22], png.size)
    await app.async_stop()

asyncio.run(via_command())
