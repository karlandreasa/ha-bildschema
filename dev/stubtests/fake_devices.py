"""Stand-in devices for testing the panel's device page in a browser (dev/harness/standalone_server.py with
FAKE_DEV=1): a search that finds an LG TV, an Android TV, a Sonos and a HomePod; pairing codes are 1234."""
from __future__ import annotations

from bildschema_standalone.devices import discovery as D, drivers as DR

FOUND = [
    D.Found("webos", "[LG] webOS TV OLED55", "192.168.1.40", None, uid="lg1", model="OLED55C1"),
    D.Found("android", "Sovrum TV", "192.168.1.41", 6466, uid="atv1"),
    D.Found("sonos", "Kök", "192.168.1.60", 1400, uid="RINCON_1"),
    D.Found("airplay", "HomePod", "192.168.1.30", 7000, uid="aa:bb:cc:dd:ee:ff", model="AudioAccessory5,1"),
]


class FakeTv(DR.Driver):
    needs_pairing = True
    on: dict[str, bool] = {}

    async def pair_start(self):
        return {"step": "done"} if self.dev["platform"] == "webos" else {"step": "code"}

    async def pair_finish(self, code):
        if code.strip() != "1234":
            raise ValueError("wrong code")
        self.dev["creds"]["ok"] = True
        await self.save()

    async def state(self):
        on = FakeTv.on.get(self.dev["entity"], True)
        return {"on": on, "source": "HDMI 1" if on else None, "app_id": "hdmi1", "volume": 0.25, "muted": False, "sources": ["HDMI 1", "HDMI 2"]}

    async def turn_on(self):
        FakeTv.on[self.dev["entity"]] = True

    async def turn_off(self):
        FakeTv.on[self.dev["entity"]] = False

    async def open_url(self, url):
        return None


class FakeSpeaker(DR.Driver):
    kind = "speaker"

    async def play(self, url, path, volume):
        pass

    async def state(self):
        return {"on": True}


def install() -> None:
    import bildschema_standalone.devices as hub

    async def discover(seconds=5.0):
        return list(FOUND)

    hub.async_discover = discover
    for name in ("webos", "android", "samsung"):
        hub.DRIVERS[name] = FakeTv
    for name in ("sonos", "cast"):
        hub.DRIVERS[name] = FakeSpeaker
    hub.AirPlay.available = staticmethod(lambda: True)
