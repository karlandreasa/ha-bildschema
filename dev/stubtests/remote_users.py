"""Per account: who may tick off an agenda / checklist or fill in a progress board from the remote control.
None (from before 0.0.108) = everyone; a list = those accounts; administrators always. TV screens: never by touch."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform  # noqa: E402
from bildschema_core.manager import BildschemaManager  # noqa: E402
from bildschema_core.boards import BoardManager  # noqa: E402
from bildschema_core import api  # noqa: E402


class Users:
    def export(self):
        return [{"id": "u1", "name": "Elsa", "role": "user"}, {"id": "u0", "name": "Admin", "role": "admin"}]


async def main():
    P = FakePlatform()
    m = BildschemaManager(P); await m.async_load()
    b = BoardManager(P, m); await b.async_load()
    P.objects.update(manager=m, boards=b, users=Users())
    sign = lambda path, ttl: path  # noqa: E731
    elsa = api.Caller(admin=False, token="t", sign=sign, user="u1")
    ville = api.Caller(admin=False, token="t", sign=sign, user="u2")
    admin = api.Caller(admin=True, token="t", sign=sign, user="u0")
    await api.run(P, admin, {"type": "bildschema/save_boards", "places": {}, "night": {}, "boards": [
        {"type": "checklist", "title": "Gammal", "items": [{"text": "A"}]},
        {"type": "checklist", "title": "Elsas", "remote_users": ["u1"], "items": [{"text": "B"}]},
        {"type": "progress", "title": "Ingen", "remote_users": [], "rows": [{"name": "Matte", "parts": 2}]}]})
    old, mine, none = b.boards
    m.settings["remote_pinned"] = [f"b:{x['id']}" for x in b.boards]  # (otherwise only what is shown now)
    seen = lambda res: sorted(x["title"] for x in res["checklists"] + res["progress"])  # noqa: E731
    assert seen(await api.run(P, elsa, {"type": "bildschema/remote"})) == ["Elsas", "Gammal"]
    assert seen(await api.run(P, ville, {"type": "bildschema/remote"})) == ["Gammal"]
    assert seen(await api.run(P, admin, {"type": "bildschema/remote"})) == ["Elsas", "Gammal", "Ingen"]
    for c, board, ok in ((ville, mine, False), (elsa, mine, True), (elsa, none, False), (admin, none, True)):
        msg = ({"type": "bildschema/remote_check", "board": board["id"], "item": board["items"][0]["id"], "done": True} if board["type"] == "checklist"
               else {"type": "bildschema/remote_progress", "board": board["id"], "row": board["rows"][0]["id"], "delta": 1})
        try:
            await api.run(P, c, msg); got = True
        except Exception:  # noqa: BLE001
            got = False
        assert got == ok, (c.user, board["title"])
    acc = await api.run(P, admin, {"type": "bildschema/remote_accounts"})
    assert acc["accounts"] == [{"id": "u1", "name": "Elsa", "kind": "bildschema"}], acc
    # TV screens never tick off by touch.
    m.settings["screens"] = [{"id": "s1", "type": "webos", "entity": "media_player.tv"}, {"id": "s2", "type": "pi"}]
    assert m.is_tv_screen("s1") and not m.is_tv_screen("s2") and not m.is_tv_screen(None)
    st = await m.async_display_state(lambda i: i, screen_id="s1")
    assert st["tv"] is True
    print("remote users ok")


asyncio.run(main())
