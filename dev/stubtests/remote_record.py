"""The remote control (administrators): a recording is saved as a sound effect ("Inspelning N" without a name)
and/or played now; played only = a temporary sound (not listed, gone after an hour / a restart)."""
import asyncio, base64, sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core import api  # noqa: E402
from bildschema_core.errors import BildschemaError  # noqa: E402

WAV = base64.b64encode(b"RIFF" + b"\0" * 40).decode()


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    played = []

    class Sounds:
        async def async_test(self, players, cue, volume, name): played.append((players, cue["sound"]))
        def fire_event(self, *a): played.append(("browser", a[0]["sound"]["cues"]["start"]["sound"]))
    P.objects.update(manager=m, sounds=Sounds())
    P.speakers = lambda: [{"id": "media_player.kok", "name": "Kök", "on": True}]
    admin = api.Caller(admin=True, token="t", sign=lambda p, t: p, user="a")
    user = api.Caller(admin=False, token="t", sign=lambda p, t: p, user="u")
    rec = lambda **kw: api.run(P, admin, {"type": "bildschema/remote_record", "data": WAV, "ext": "wav", **kw})  # noqa: E731
    # Users may not record.
    try:
        await api.run(P, user, {"type": "bildschema/remote_record", "data": WAV, "save": True}); raise AssertionError
    except BildschemaError:
        pass
    # Saved without a name: Inspelning 1, 2; with a name: that name.
    r1 = await rec(save=True)
    r2 = await rec(save=True)
    r3 = await rec(save=True, name=" Hej ")
    names = {s["id"]: s["name"] for s in m.sound_list()}
    assert names[r1["recorded"]] == "Inspelning 1" and names[r2["recorded"]] == "Inspelning 2" and names[r3["recorded"]] == "Hej", names
    assert any(x["id"] == r1["recorded"] for x in r1["menu"]["sounds"])
    # A gap is filled.
    await m.async_delete_sound(r1["recorded"])
    assert m.recording_name() == "Inspelning 1"
    # Saved and played.
    r4 = await rec(save=True, players=["media_player.kok", "browser"])
    assert (["media_player.kok"], r4["recorded"]) in played and ("browser", r4["recorded"]) in played, played
    # Played only: not listed, but playable; files are cleaned after an hour and at start.
    n = len(m.sounds)
    r5 = await rec(players=["media_player.kok"])
    assert r5["recorded"] is None and len(m.sounds) == n
    tmp_id = played[-1][1]
    assert tmp_id.startswith("rec-") and m.sound_path(tmp_id).exists() and tmp_id not in [x["id"] for x in m.sound_list()]
    m._temp_sounds[tmp_id] = (m._temp_sounds[tmp_id][0], time.monotonic() - 4000)
    path = m.sound_path(tmp_id)
    await rec(players=["media_player.kok"])
    assert not path.exists() and tmp_id not in m._temp_sounds
    m2 = BildschemaManager(P); await m2.async_load()
    assert not list(m2.sound_dir.glob("rec-*"))
    # Neither saved nor played: an error. Empty: an error.
    for kw in ({}, {"save": True, "data": ""}):
        try:
            await api.run(P, admin, {"type": "bildschema/remote_record", "data": WAV, **kw}); raise AssertionError(kw)
        except BildschemaError:
            pass
    # No upload files are left.
    assert not list(m.sound_dir.glob("upload-*"))
    print("ok")

asyncio.run(main())
