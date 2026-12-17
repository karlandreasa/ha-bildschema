"""The panel's commands in the core, with a stand-in platform: names, admin rule, results and errors."""
import asyncio, sys, datetime as dt, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW
import voluptuous as vol  # noqa: F401  (the core's schemas)
from bildschema_core import api, manager as M, boards as B, screens as S
from bildschema_core.errors import BildschemaError
M.time.time = lambda: NOW[0].timestamp()  # the test runs on its own clock

EXPECTED = {"glass", "remote_progress_undo", "remote_screen_on", "sound_sync_test", "fish_proposal", "board_aquarium_restore", "remote_sound", "remote_record", "board_aquarium", "remote_accounts", "remote_show", "remote_close_all", "show", "stop", "replace_entities", "board_progress", "remote_progress", "backup_info", "backup_undo", "agenda", "agenda_check", "agenda_close", "get", "save_routines", "save_settings",
            "new_key", "upload_image", "delete_image", "delete_sound", "test_sound", "light_test",
            "test_screen", "import_media", "frame", "preview_state", "ssh_key", "tls_status", "tls_setup", "save_boards",
            "board_check", "board_reset", "media_folders", "boards",
            "remote", "remote_check", "users", "user_save", "user_delete"}
names = {t.split("/", 1)[1] for t in api.COMMANDS}
assert names == EXPECTED, (names ^ EXPECTED)
assert {t for t, c in api.COMMANDS.items() if not c.admin} == {"bildschema/agenda", "bildschema/agenda_check", "bildschema/agenda_close", "bildschema/remote", "bildschema/remote_check", "bildschema/remote_progress", "bildschema/remote_progress_undo"}


class Screens(S.ScreenControl):
    async def async_run(self, screen, action):
        raise RuntimeError("tv offline")


class Server:
    applied = 0
    async def async_apply(self): Server.applied += 1


async def main():
    P = FakePlatform()
    m = M.BildschemaManager(P); await m.async_load()
    b = B.BoardManager(P, m); await b.async_load()
    sc = Screens(P, m)
    P.objects.update(manager=m, boards=b, screens=sc, server=Server())
    admin = api.Caller(admin=True, token="t1", sign=lambda path, ttl: f"{path}?authSig=x")
    user = api.Caller(admin=False, token="t2", sign=lambda path, ttl: f"{path}?authSig=y", user="u1")
    run = lambda c, msg: api.run(P, c, msg)  # noqa: E731
    data = await run(admin, {"type": "bildschema/get"}); print("get:", sorted(data)[:6], "version", data["version"])
    msg = {"type": "bildschema/save_routines", "routines": [{"name": "Lördag", "agenda": True, "remote_users": ["u1"], "steps": [{"title": "Städa", "minutes": 0}]}]}
    data = await run(admin, msg); print("saved:", [r["name"] for r in data["routines"]])
    await run(admin, {"type": "bildschema/save_settings", "settings": {"lead_minutes": 5}}); print("server applied:", Server.applied)
    try: await run(user, {"type": "bildschema/get"})
    except BildschemaError as e: print("user denied:", e)
    print("user agenda:", await run(user, {"type": "bildschema/agenda"}))
    try: await run(admin, {"type": "bildschema/test_screen", "screen": {"id": "x", "type": "webos"}, "action": "test"})
    except BildschemaError as e: print("test_screen error:", e)
    try: await run(admin, {"type": "bildschema/tls_status"})
    except BildschemaError as e: print("tls:", e)
    await run(admin, {"type": "bildschema/show", "ref": f"r:{m.routines[0]['id']}"})
    ag = await run(user, {"type": "bildschema/agenda"}); a = ag["agendas"][0]
    ag = await run(user, {"type": "bildschema/agenda_check", "key": a["key"], "step": a["steps"][0]["id"], "done": True})
    print("ticked:", [s["done"] for s in ag["agendas"][0]["steps"]])
    print("boards:", sorted(await run(admin, {"type": "bildschema/boards"})))

    # Replacing calendars/TVs/speakers that are missing (a backup from another computer).
    m.settings.update(calendar="calendar.old", screens=[{"id": "s", "type": "webos", "entity": "media_player.old_tv"}])
    await m.async_set_routines([{"name": "Morgon", "sound": {"players": ["media_player.old_tv", "media_player.kok", "media_player.gone"]},
                                 "light": {"on": True, "lights": ["light.old"], "dim": {"on": True, "lights": ["light.old"]}},
                                 "steps": [{"title": "Vakna", "minutes": 5, "sound": {"players": ["media_player.gone"]}}]}])
    await run(admin, {"type": "bildschema/replace_entities", "map": {"calendar.old": "calendar.new", "media_player.old_tv": "media_player.kok",
                                                                    "media_player.gone": "", "light.old": "light.sovrum"}})
    r = m.routines[0]
    assert m.settings["calendar"] == "calendar.new" and m.settings["screens"][0]["entity"] == "media_player.kok", m.settings
    assert r["sound"]["players"] == ["media_player.kok"] and r["steps"][0]["sound"]["players"] == [], r
    assert r["light"]["lights"] == ["light.sovrum"] == r["light"]["dim"]["lights"] and r["name"] == "Morgon"
    try:
        await run(admin, {"type": "bildschema/replace_entities", "map": {"calendar.new": "light.x"}})
        assert m.settings["calendar"] == "calendar.new"  # another kind of thing is not swapped in
    except BildschemaError:
        pass
    print("replaced:", m.settings["calendar"], r["sound"]["players"], r["light"]["lights"])

asyncio.run(main())
