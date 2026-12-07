import os, subprocess, time
from playwright.sync_api import sync_playwright
srv=subprocess.Popen(["python3","standalone_server.py","8791"],env={**os.environ,"FAKE_CAL":"1"},stdout=subprocess.DEVNULL,stderr=open("/tmp/cal.err","w")); time.sleep(2.5)
try:
  with sync_playwright() as p:
      b=p.chromium.launch(); errs=[]
      pg=b.new_page(viewport={"width":1300,"height":950}, timezone_id="Europe/Stockholm"); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type=="error" and errs.append(m.text))
      pg.goto("http://127.0.0.1:8791/"); pg.wait_for_timeout(600)
      pg.fill("input[name=username]","admin"); pg.fill("input[name=password]","admin1"); pg.click("button.main"); pg.wait_for_timeout(1500)
      P=pg.locator("bildschema-panel")
      P.locator('[data-act="settings"]').first.click(); pg.wait_for_timeout(900)
      P.locator('[data-act="calcaldav"]').click(); pg.wait_for_timeout(200)
      P.locator('[data-cd="preset"]').select_option("other"); pg.wait_for_timeout(200)
      P.locator('[data-cd="url"]').fill("https://caldav.example.com/"); P.locator('[data-cd="username"]').fill("anna"); P.locator('[data-cd="password"]').fill("secret")
      P.locator('[data-act="caldadd"]').click(); pg.wait_for_timeout(1200)
      print("after caldav:", P.locator("#calendars").inner_text()[:200].replace("\n"," | "))
      P.locator('[data-act="calgoogle"]').click(); pg.wait_for_timeout(200)
      P.locator('[data-cg="client_id"]').fill("cid"); P.locator('[data-cg="client_secret"]').fill("cs")
      P.locator('[data-act="calgstart"]').click(); pg.wait_for_timeout(800)
      print("code shown:", "ABCD-EFGH" in P.locator("#calendars").inner_text())
      P.locator("#calendars").screenshot(path="cal_code.png")
      pg.wait_for_timeout(5000)
      print("after google:", P.locator("#calendars").inner_text()[:400].replace("\n"," | "))
      P.locator("#calendars").screenshot(path="cal_card.png")
      P.locator('[data-act="settings"]').first.click(); pg.wait_for_timeout(1000)
      P.locator('[data-act="tab"][data-tab="calendar"]').click(); pg.wait_for_timeout(800)
      print("calendar select options:", P.locator('select[data-f="calendar"] option').all_inner_texts())
      P.locator('select[data-f="calendar"]').select_option("calendar.hemma"); pg.wait_for_timeout(2500)
      pg.screenshot(path="cal_week.png")
      print("events in week:", P.locator(".cev, .ev").all_inner_texts()[:8])
      print(errs); b.close()
finally:
  srv.kill(); print(open("/tmp/cal.err").read()[-1500:])
