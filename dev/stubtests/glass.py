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
