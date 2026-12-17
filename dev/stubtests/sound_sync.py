"""Sound sync: each speaker and each screen's page is started its delay early, so all are heard at once; a TV that
is off is never sent a sound."""
import asyncio, sys, datetime as dt, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW  # noqa: E402
import bildschema_core.manager as M, bildschema_core.sound as SO  # noqa: E402

NOW[0] = dt.datetime(2026, 12, 5, 6, 59, 0, tzinfo=dt.timezone.utc)
M.time.time = lambda: NOW[0].timestamp()
played = []  # (when it was started: now + the wait, players)
real_sleep = asyncio.sleep
waits = {}  # task -> seconds waited


async def fake_sleep(s):
    waits[asyncio.current_task()] = s  # (the clock stands still; each speaker group is a task of its own)
    await real_sleep(0)


SO.asyncio.sleep = fake_sleep


class Sounds(SO.SoundScheduler):
    async def _deliver(self, players, cue, volume, values, raise_errors):
        played.append((round(NOW[0].timestamp() + waits.pop(asyncio.current_task(), 0), 3), tuple(sorted(players))))


async def settle():
    for _ in range(20):
        await real_sleep(0)


async def main():
    P = FakePlatform()
    m = M.BildschemaManager(P); await m.async_load()
    so = Sounds(P, m)
    P.objects.update(manager=m, sounds=so)
    P.speakers = lambda: [{"id": "media_player.sonos", "on": True}, {"id": "media_player.kok", "on": True},
                          {"id": "media_player.lgtv", "on": True, "speaker": False}]
    m.settings.update(calendar="calendar.x", sound_delays={"media_player.sonos": 300},
                      screens=[{"id": "tv", "type": "webos", "entity": "media_player.lgtv", "sound_delay": 800}])
    assert so.delay("media_player.sonos") == 300 and so.delay("media_player.kok") == 0 and so.page_delay("tv") == 800
    # Planned: to be heard at T – Sonos started 300 ms before, the kitchen at T. The TV (on, but not showing the page) gets nothing.
    t = NOW[0].timestamp() + 10
    await so._async_play(["media_player.sonos", "media_player.kok", "media_player.lgtv"], {"mode": "sound", "sound": "builtin:pling"},
                         None, {}, raise_errors=False, at=t)
    await settle()
    assert sorted(played) == [(round(t - 0.3, 3), ("media_player.sonos",)), (t, ("media_player.kok",))], (played, t)
    # Played now with the display pages: heard after the slowest (the TV's page, 800 ms) + the pages' margin.
    played.clear()
    now = NOW[0].timestamp()
    await so.async_play_now(["media_player.sonos"], {"mode": "sound", "sound": "builtin:pling"}, True)
    at = now + (800 + SO.LIVE_MARGIN_MS) / 1000
    assert played == [(round(at - 0.3, 3), ("media_player.sonos",))], (played, at)
    live = so.live_cues({"*"}, None, lambda s: f"sound/{s}", "tv")
    assert live[-1]["play"] == int(at * 1000) and live[-1]["delay"] == 800, live
    assert so.live_cues({"*"}, None, lambda s: s, "pi")[-1]["delay"] == 0
    # The test in Settings: the values being tried, not the saved ones.
    played.clear()
    now = NOW[0].timestamp()
    await so.async_sync_test(["media_player.kok"], {"media_player.kok": 100}, {"tv": 500})
    at = now + (500 + SO.LIVE_MARGIN_MS) / 1000
    assert played == [(round(at - 0.1, 3), ("media_player.kok",))], (played, at)
    assert so.live_cues({"*"}, None, lambda s: s, "tv")[-1]["delay"] == 500
    print("sound sync ok")


asyncio.run(main())
