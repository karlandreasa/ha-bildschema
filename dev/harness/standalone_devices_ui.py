"""The device page in the standalone version, with stand-in devices (FAKE_DEV=1)."""
import os, subprocess, time
from playwright.sync_api import sync_playwright
srv = subprocess.Popen(["python3", "standalone_server.py", "8793"], env={**os.environ, "FAKE_DEV": "1"}, stdout=subprocess.DEVNULL, stderr=open("/tmp/dev.err", "w"))
time.sleep(2.5)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); errs = []
        pg = b.new_page(viewport={"width": 1300, "height": 950}); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("http://127.0.0.1:8793/"); pg.wait_for_timeout(500)
        pg.fill("input[name=username]", "admin"); pg.fill("input[name=password]", "admin1"); pg.click("button.main"); pg.wait_for_timeout(1500)
        P = pg.locator("bildschema-panel")
        P.locator('[data-act="settings"]').first.click(); pg.wait_for_timeout(900)
        P.locator('[data-act="devscan"]').click(); pg.wait_for_timeout(2500)
        print("found:", P.locator('[data-act="devadd"]').count())
        P.locator('[data-act="devadd"]').first.click(); pg.wait_for_timeout(2500)   # LG: allowed on the TV at once
        print("after LG:", P.locator("#devices").inner_text()[:300].replace("\n", " | "))
        P.locator('[data-act="devadd"]').first.click(); pg.wait_for_timeout(1500)   # Android: code
        print("asks code:", P.locator("[data-devcode]").count())
        P.locator("[data-devcode]").fill("1234"); P.locator('[data-act="devcode"]').click(); pg.wait_for_timeout(1200)
        for _ in range(2):
            P.locator('[data-act="devadd"]').first.click(); pg.wait_for_timeout(1200)
        P.locator("#devices").screenshot(path="dev_card.png")
        print("devices:", P.locator('#devices [data-act="devremove"]').count())
        # The TVs can now be chosen as screens, the speakers for sound.
        print("screen choices:", P.locator('select[data-addscreen] option').all_inner_texts())
        P.locator('select[data-addscreen]').select_option(index=1); pg.wait_for_timeout(800)
        print("tv picker:", P.locator('select[data-k="entity"] option').all_inner_texts(), "| volume control:", P.locator('[data-k="volume_on"]').count())
        print(errs); b.close()
finally:
    srv.kill(); print(open("/tmp/dev.err").read()[-800:])
