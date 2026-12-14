"""The remote control's accounts and the commands for it, with a stand-in platform."""
import asyncio, sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, DISK
from bildschema_core import api, users as U, boards as B, manager as M
from bildschema_core.errors import BildschemaError


def ha_validate(msg):
    """Like Home Assistant: its own "id" (message number) plus the command's schema."""
    import voluptuous as vol
    cmd = api.COMMANDS[msg["type"]]
    return vol.Schema({vol.Required("id"): int, vol.Required("type"): str, **cmd.schema})(msg)


async def main():
    for m in ({"type": "bildschema/user_save", "id": 49, "username": "x", "user": "abc"}, {"type": "bildschema/user_delete", "id": 3, "user": "abc"}):
        ha_validate(m)
    print("HA's message id passes")
    P = FakePlatform()
    m = M.BildschemaManager(P); await m.async_load()
    b = B.BoardManager(P, m); await b.async_load()
    us = U.Users(P); await us.async_load()
    P.objects.update(manager=m, boards=b, users=us)
    admin = api.Caller(admin=True, token="t", sign=lambda path, ttl: path)
    kid = api.Caller(admin=False, token="k", sign=lambda path, ttl: path, user="kid1")
    r = await api.run(P, admin, {"type": "bildschema/user_save", "id": 49, "name": "Elsa", "username": "elsa", "role": "user", "password": "hemlig"})
    print("users:", r["users"])
    try: await api.run(P, admin, {"type": "bildschema/user_save", "username": "ELSA", "password": "xxxx"})
    except BildschemaError as e: print("taken:", e)
    try: await api.run(P, admin, {"type": "bildschema/user_save", "username": "kort", "password": "abc"})
    except BildschemaError as e: print("short:", e)
    assert "hash" in DISK["bildschema.users"]["users"][0] and "hemlig" not in str(DISK["bildschema.users"])
    token, who = await us.async_login("Elsa", "hemlig", "1.2.3.4"); print("login:", who["name"], bool(us.session(token)))
    for i in range(5):
        try: await us.async_login("elsa", "fel", "9.9.9.9")
        except BildschemaError as e: last = str(e)
    try: await us.async_login("elsa", "hemlig", "9.9.9.9")
    except BildschemaError as e: print("paused:", e)
    uid = r["users"][0]["id"]
    await api.run(P, admin, {"type": "bildschema/user_save", "id": 50, "user": uid, "username": "elsa", "name": "Elsa A", "password": "nytt1"})
    print("new password logs out:", us.session(token) is None)
    try: await api.run(P, kid, {"type": "bildschema/users"})
    except BildschemaError as e: print("user may not list users:", e)
    await b.async_set([{"id": "c", "type": "checklist", "title": "Hem", "remote_users": [kid.user], "items": [{"id": "i1", "text": "Jacka"}, {"id": "i2", "text": "Skor"}]}], {})
    P.objects["manager"].settings["remote_pinned"] = ["b:c"]  # (otherwise only what is shown on a screen now)
    rd = await api.run(P, kid, {"type": "bildschema/remote"}); print("remote:", [(c["title"], [i["done"] for i in c["items"]]) for c in rd["checklists"]], rd["agendas"])
    rd = await api.run(P, kid, {"type": "bildschema/remote_check", "board": "c", "item": "i2", "done": True}); print("ticked:", [i["done"] for i in rd["checklists"][0]["items"]])
    print("backup has:", list(us.backup()["users"][0]), )
    await api.run(P, admin, {"type": "bildschema/user_delete", "id": 51, "user": uid}); print("after delete:", us.export())

asyncio.run(main())
