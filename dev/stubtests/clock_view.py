"""The clock and the routine's name with a routine or board (0.0.160): own setting, the default under Appearance,
and the full-screen boards' own default (bottom right on top; a web page only with the old "clock in the corner")."""
import sys, pathlib, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform  # noqa: E402,F401
from bildschema_core.showing import Showing  # noqa: E402

boards = [{"id": "ph", "type": "photos"}, {"id": "w", "type": "web"}, {"id": "w2", "type": "web", "clock": True},
          {"id": "hs", "type": "highscore"}, {"id": "aq", "type": "aquarium", "clock_view": {"clock": {"on": True, "pos": "tc", "size": 150, "mode": "room"}}}]
settings = {"clock_view": {"clock": {"pos": "tl", "size": 80}, "title": {"on": False}}}
mgr = types.SimpleNamespace(settings=settings)
plat = types.SimpleNamespace(objects={"manager": mgr, "boards": types.SimpleNamespace(boards=boards, manager=mgr)})
s = Showing(plat)
board = lambda i: {"board": {"list": [next(x for x in boards if x["id"] == i)]}}  # noqa: E731 (as _board_json gives them)

assert s.clock_view({}) is None  # the idle page
cv = s.clock_view({"routine": {"clock_view": None}})
assert cv["clock"] == {"on": True, "pos": "tl", "size": 80, "mode": "room"} and cv["title"]["on"] is False, cv
cv = s.clock_view({"routine": {"clock_view": {"clock": {"on": True, "pos": "br", "size": 100, "mode": "overlay"}}}})
assert cv["clock"]["pos"] == "br" and cv["clock"]["mode"] == "overlay" and cv["title"]["on"] is False  # (the name: as the default)
assert s.clock_view(board("hs"))["clock"]["pos"] == "tl"
assert s.clock_view(board("ph"))["clock"] == {"on": True, "pos": "br", "size": 100, "mode": "overlay"}
assert s.clock_view(board("w"))["clock"]["on"] is False and s.clock_view(board("w2"))["clock"]["on"] is True
assert s.clock_view(board("aq"))["clock"] == {"on": True, "pos": "tc", "size": 150, "mode": "room"}
assert not s.clock_view(board("aq"))["title"]["on"] and not s.clock_view(board("hs"))["title"]["on"]  # (boards: no name)
assert s.clock_view({"split": {"parts": []}})["clock"]["pos"] == "tl"
# 0.0.164: only a part of a routine (its Display) – hidden unless the routine has its own setting; the screen's extra
# addresses always without.
part = {"routine": {"clock_view": None}, "layout": "timeline"}
assert not s.clock_view(part)["clock"]["on"] and not s.clock_view(part)["title"]["on"]
own = {"routine": {"clock_view": {"clock": {"on": True, "pos": "tl", "size": 100, "mode": "overlay"}}}, "layout": "now"}
assert s.clock_view(own)["clock"]["on"] and s.clock_view(own)["clock"]["pos"] == "tl"
assert not s.clock_view({**own, "layout": "timeline"}, "timeline")["clock"]["on"]
print("clock_view OK")
