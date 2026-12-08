"""A picture from the panel (sent as text in a command – Safari makes a big PNG/JPEG) must not be refused as
"Content Too Large": the standalone server takes bodies up to 24 MB, the picture itself is limited to 12 MB."""
import asyncio, base64, io, json, os, pathlib, random, socket, sys, tempfile, urllib.error, urllib.request
from http.cookiejar import CookieJar

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "core"), str(ROOT / "standalone")]
for mod, stub in (("aiohttp", "_aiohttp"), ("voluptuous", "_stubs")):
    try:
        __import__(mod)
    except ImportError:
        sys.path.insert(0, str(HERE / stub))
from PIL import Image  # noqa: E402

from bildschema_standalone import app as A  # noqa: E402

with socket.socket() as s:
    s.bind(("127.0.0.1", 0)); PORT = s.getsockname()[1]
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))


def call(path, body):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"})
    try:
        with op.open(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, (e.read() or b"")[:80]


# A noisy 1024 px PNG (like Safari's fallback for a photo): about 3 MB, 4 MB as text.
random.seed(1)
img = Image.frombytes("RGB", (1024, 768), bytes(random.getrandbits(8) for _ in range(1024 * 768 * 3)))
buf = io.BytesIO(); img.save(buf, "PNG")
data = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
print("picture:", round(len(buf.getvalue()) / 1e6, 1), "MB, as text", round(len(data) / 1e6, 1), "MB")


async def main():
    loop = asyncio.get_running_loop()
    app = A.App(pathlib.Path(tempfile.mkdtemp()) / "data")
    await app.async_start()
    app.p.objects["manager"].settings["port"] = PORT
    await app.p.objects["server"].async_apply()
    await app.p.objects["users"].async_save_user({"name": "a", "username": "a", "password": "admin1", "role": "admin"})
    print("login:", (await loop.run_in_executor(None, call, "/api/bildschema/login", {"username": "a", "password": "admin1"}))[0])
    st, res = await loop.run_in_executor(None, call, "/api/bildschema/ws", {"type": "bildschema/upload_image", "name": "foto", "data": data})
    print("upload:", st, res["image"]["ext"] if st == 200 else res)
    await app.async_stop()

asyncio.run(main())
