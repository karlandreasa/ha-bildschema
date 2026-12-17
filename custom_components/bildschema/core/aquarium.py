"""The aquarium board: a screensaver with memory. The fish (kind, pattern, colours, when they came) and the
tank's layout are kept by the server; the display page draws and animates them (aquarium.js).

A "Full pott!" on a homework board gives a new fish – at most one per week. It is dropped into the tank
20 seconds after the aquarium is next shown (or right away, 20 s later, if it is shown already). Fish never die."""
from __future__ import annotations

import colorsys
import random
import time
import uuid
from typing import Any

FISH_KINDS = ("tetra", "angel", "guppy", "discus", "sword")  # the five fish species
KINDS = FISH_KINDS + ("eel", "catfish", "crayfish")
PATTERNS = 8  # 0 plain, 1 stripes, 2 long stripe, 3 dots, 4 spots, 5 gradient, 6 tiger stripes, 7 edged fins
MOVABLE = ("castle", "cap", "shoe", "bun")  # things that can get a new place of their own ("moves")
ARRIVE_DELAY = 20  # seconds after the aquarium starts being shown
NAMES = ("Bubbla", "Fena", "Glimt", "Pärla", "Sigge", "Selma", "Totte", "Kiki", "Måns", "Bosse", "Stina", "Zigge",
         "Snabben", "Silver", "Kanel", "Prick", "Randi", "Tofsen", "Vimsen", "Skutt", "Glitter", "Nisse", "Lova",
         "Morris", "Fiffi", "Ruter", "Doffe", "Mira", "Saga", "Krumelur")
DEFAULTS = {
    "feed": 20,          # minutes between feedings on average (0 = never)
    "chase": "some",     # "off" | "some" | "often"
    "pump": "left",      # "left" | "right" | "off"
    "pump_text": "date",  # the red text on the filter: "none" | "date" (11DEC) | "clock" | "custom"
    "pump_label": "",     # (custom: up to 6 characters)
    "cap": True, "shoe": True, "castle": True, "corals": True, "stones": True,
    "bun": True,
    "xmas": False,       # Christmas lights on the castle (lit also with the light off)
    "santa_hat": False,  # a Santa hat on the shark
    "diver": True,       # a diver swims past now and then (half the time with a shark close behind)         # a half-eaten cinnamon bun on the bottom that the fish nibble at
    "plants": "normal",  # "few" | "normal" | "many"
    "water": 195,        # hue of the water
    "lamp": True,        # the light on (off: darker colours, simpler drawing – less work for the computer)
    "grow_weeks": 3,
    "max_visible": 12,   # the others hide (in the cap or the shoe, or out of sight) and take turns
    "max_fish": 20,      # more than this (copies counted): the oldest (not "keep") goes into the freezer
    "quality": "auto",   # "auto" | "low" | "high"
    "eel_speed": "normal", "catfish_speed": "normal",  # "slow" | "normal" | "fast"
    "algae": "normal",   # the film on the glass that the catfish cleans: "off" | "little" | "normal" | "much"
}


def _id() -> str:
    return uuid.uuid4().hex[:12]


def _hex(h: float, s: float, l: float) -> str:  # noqa: E741
    r, g, b = colorsys.hls_to_rgb(h % 1, max(0, min(1, l)), max(0, min(1, s)))
    return f"#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}"


def random_colors(rnd: random.Random) -> tuple[str, str, str]:
    """Three colours that go together: body, pattern and fins."""
    h = rnd.random()
    body = _hex(h, rnd.uniform(0.55, 0.95), rnd.uniform(0.42, 0.62))
    pick = rnd.random()
    if pick < 0.15:
        pattern = _hex(0, 0, rnd.choice((0.08, 0.95)))  # black or white
    elif pick < 0.55:
        pattern = _hex(h + 0.5 + rnd.uniform(-0.08, 0.08), rnd.uniform(0.6, 1), rnd.uniform(0.35, 0.6))  # opposite
    else:
        pattern = _hex(h + rnd.choice((-1, 1)) * rnd.uniform(0.08, 0.2), rnd.uniform(0.6, 1), rnd.uniform(0.3, 0.65))
    fins = _hex(h + rnd.uniform(-0.1, 0.1), rnd.uniform(0.5, 1), rnd.uniform(0.5, 0.75)) if rnd.random() < 0.6 else pattern
    return body, pattern, fins


def new_fish(kind: str | None = None, rnd: random.Random | None = None, taken: list[dict[str, Any]] | None = None, **values) -> dict[str, Any]:
    """A fish with random looks (any of them can be given instead). A random kind prefers one not in the tank yet."""
    rnd = rnd or random.Random()
    if kind not in KINDS:
        have = {f.get("kind") for f in taken or []}
        fresh = [k for k in FISH_KINDS if k not in have]
        kind = rnd.choice(fresh or list(FISH_KINDS))
    c1, c2, c3 = random_colors(rnd)
    used = {f.get("name") for f in taken or []}
    names = [n for n in NAMES if n not in used] or list(NAMES)
    fish = {"id": _id(), "kind": kind, "pattern": rnd.randrange(PATTERNS), "c1": c1, "c2": c2, "c3": c3,
            "name": rnd.choice(names), "size": round(rnd.uniform(0.85, 1.15), 2), "born": int(time.time() * 1000), "arrive": None}
    fish.update({k: v for k, v in values.items() if v is not None})
    return clean_fish(fish)


def clean_fish(f: dict[str, Any]) -> dict[str, Any]:
    def col(v: Any, default: str) -> str:
        v = str(v or "")
        return v.lower() if len(v) == 7 and v.startswith("#") and all(c in "0123456789abcdefABCDEF" for c in v[1:]) else default
    return {
        "id": str(f.get("id") or _id()),
        "kind": f.get("kind") if f.get("kind") in KINDS else "tetra",
        "pattern": max(0, min(PATTERNS - 1, int(f.get("pattern") or 0))),
        "c1": col(f.get("c1"), "#d08030"), "c2": col(f.get("c2"), "#202020"), "c3": col(f.get("c3"), "#f0c060"),
        "name": str(f.get("name") or "")[:40],
        "size": max(0.6, min(1.4, float(f.get("size") or 1))),
        "count": max(1, min(30, int(f.get("count") or 1))),  # how many alike (a school)
        "born": int(f.get("born") or time.time() * 1000),
        "arrive": f.get("arrive") if f.get("arrive") == "pending" or isinstance(f.get("arrive"), int) else None,
        **({"keep": True} if f.get("keep") else {}),  # never frozen by itself
        **({"frozen": int(f["frozen"])} if isinstance(f.get("frozen"), (int, float)) and f["frozen"] else {}),  # in the freezer since (ms)
    }


CATFISH = ("#4a3322", "#241810", "#5c4330")  # dark brown (0.0.131; before: light grey-brown)


def default_fish() -> list[dict[str, Any]]:
    """What a new aquarium comes with: a small school, an angelfish, a guppy, an eel and a catfish."""
    out = [new_fish("tetra", c1="#a9c4d4", c2="#19c6ff", c3="#ff4a3a", pattern=2, size=s, name=n)
           for s, n in ((1.0, "Glimt"), (0.95, "Prick"), (1.05, "Silver"), (0.9, "Skutt"))]
    out += [new_fish("angel", c1="#dcd8cc", c2="#26221e", c3="#e8e2d2", pattern=1, size=1.0, name="Selma"),
            new_fish("guppy", c1="#ffb36b", c2="#ff3d7f", c3="#4d8dff", pattern=7, size=1.0, name="Kiki"),
            new_fish("eel", c1="#7a6640", c2="#2e2617", c3="#8a7650", pattern=4, size=1.0, name="Slingan"),
            new_fish("catfish", c1=CATFISH[0], c2=CATFISH[1], c3=CATFISH[2], pattern=3, size=1.0, name="Sigge")]
    return out


def new_tank() -> dict[str, Any]:
    """The server's part of a new aquarium board (layout, fish, when the plants were planted)."""
    return {"seed": random.randrange(1, 2 ** 31), "fish": default_fish(), "planted": int(time.time() * 1000), "last_week": None}


def clean_settings(b: dict[str, Any]) -> None:
    for k, v in DEFAULTS.items():
        if k not in b or b[k] is None:
            b[k] = v
    b["feed"] = max(0, min(240, int(b["feed"])))
    b["grow_weeks"] = max(0, min(12, int(b["grow_weeks"])))
    b["max_visible"] = max(1, min(40, int(b["max_visible"])))
    b["max_fish"] = max(1, min(200, int(b["max_fish"])))
    b["water"] = int(b["water"]) % 360
    b["pump_label"] = str(b["pump_label"] or "")[:6]
    for k, ok in (("chase", ("off", "some", "often")), ("pump", ("left", "right", "off")), ("pump_text", ("none", "date", "clock", "custom")), ("plants", ("few", "normal", "many")),
                  ("quality", ("auto", "low", "high")), ("eel_speed", ("slow", "normal", "fast")),
                  ("catfish_speed", ("slow", "normal", "fast")), ("algae", ("off", "little", "normal", "much"))):
        if b[k] not in ok:
            b[k] = DEFAULTS[k]
    for k in ("cap", "shoe", "castle", "corals", "stones", "bun", "diver", "lamp"):
        b[k] = b[k] is not False
    b["xmas"] = b["xmas"] is True
    b["santa_hat"] = b["santa_hat"] is True


def week_key(now) -> str:
    y, w, _ = now.isocalendar()
    return f"{y}-W{w:02d}"


def reward(b: dict[str, Any], now, shown: bool) -> dict[str, Any] | None:
    """A "Full pott!": a new fish, once per week. It arrives 20 s after the aquarium is shown."""
    week = week_key(now)
    if b.get("last_week") == week:
        return None
    b["last_week"] = week
    fish = new_fish(taken=[f for f in b.get("fish") or [] if not f.get("frozen")])
    fish["arrive"] = int(time.time() * 1000) + ARRIVE_DELAY * 1000 if shown else "pending"
    b.setdefault("fish", []).append(fish)
    return fish


def arrive_pending(b: dict[str, Any]) -> bool:
    """The aquarium starts being shown: waiting fish are dropped in 20 s from now."""
    changed = False
    for f in b.get("fish") or []:
        if f.get("arrive") == "pending":
            f["arrive"] = int(time.time() * 1000) + ARRIVE_DELAY * 1000
            changed = True
    return changed


def wait_again(b: dict[str, Any]) -> bool:
    """The aquarium is no longer shown: fish that have not been dropped in yet wait for the next time."""
    changed = False
    now = int(time.time() * 1000)
    for f in b.get("fish") or []:
        if isinstance(f.get("arrive"), int) and f["arrive"] > now:
            f["arrive"] = "pending"
            changed = True
    return changed


# ---------------------------------------------------------------- the freezer
FROZEN_SHOWN_MS = 90_000  # a fish just frozen still goes to the display pages (it swims out of sight there)


def count(fish: list[dict[str, Any]]) -> int:
    """How many fish swim (copies counted; not the frozen)."""
    return sum(int(f.get("count") or 1) for f in fish if not f.get("frozen"))


def freeze(f: dict[str, Any]) -> None:
    f["frozen"] = int(time.time() * 1000)
    f["arrive"] = None


def revive(b: dict[str, Any], f: dict[str, Any], shown: bool) -> None:
    """Out of the freezer: its age stood still meanwhile; dropped in from above (20 s after the aquarium is shown).
    A full aquarium gets room for it (the maximum is raised)."""
    now = int(time.time() * 1000)
    f["born"] = int(f.get("born") or now) + max(0, now - int(f.pop("frozen", now)))
    f["arrive"] = now + ARRIVE_DELAY * 1000 if shown else "pending"
    b["max_fish"] = max(int(b.get("max_fish") or DEFAULTS["max_fish"]), count(b.get("fish") or []))


def enforce(b: dict[str, Any], spare: str | None = None) -> list[str]:
    """Too many fish: the oldest ones (not "keep", not `spare` – the one just added) go into the freezer.
    The ids frozen."""
    out = []
    fish = b.get("fish") or []
    limit = int(b.get("max_fish") or DEFAULTS["max_fish"])
    for f in sorted(fish, key=lambda x: int(x.get("born") or 0)):
        if count(fish) <= limit:
            break
        if not f.get("frozen") and not f.get("keep") and f["id"] != spare:
            freeze(f)
            out.append(f["id"])
    return out


def board_json(b: dict[str, Any]) -> dict[str, Any]:
    """What the display page needs (no times that change by themselves: the page works out ages from "born").
    Frozen fish only just after they were frozen (they swim out of sight)."""
    out = {k: b.get(k, v) for k, v in DEFAULTS.items()}
    now = time.time() * 1000
    out.update(seed=int(b.get("seed") or 1), planted=int(b.get("planted") or 0), moves={k: int(v) for k, v in (b.get("moves") or {}).items() if k in MOVABLE},
               fish=[{k: f.get(k) for k in ("id", "kind", "pattern", "c1", "c2", "c3", "size", "born", "arrive", "count", "frozen") if k != "frozen" or f.get(k)}
                     for f in b.get("fish") or [] if not f.get("frozen") or now - f["frozen"] < FROZEN_SHOWN_MS])
    return out
