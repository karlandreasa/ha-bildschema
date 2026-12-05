import subprocess, time, json
from playwright.sync_api import sync_playwright
srv=subprocess.Popen(["python3","-m","http.server","8710"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]
    for vw in (1300,390):
        pg=b.new_page(viewport={"width":vw,"height":1000}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type=="error" and errs.append(m.text))
        pg.goto("http://127.0.0.1:8710/panel_ag.html"); pg.wait_for_timeout(700); P=pg.locator("bildschema-panel")
        P.locator('[data-act="newagenda"]').click(); pg.wait_for_timeout(300)
        P.locator('[data-f="name"]').fill("Lördag"); P.locator('[data-f="title"]').first.fill("Städa rummet")
        P.locator('[data-act="addstep"]').click(); P.locator('[data-f="title"]').nth(1).fill("Handla")
        P.locator('[data-act="save"]').first.click(); pg.wait_for_timeout(400)
        saved=pg.evaluate("JSON.stringify(window.calls.filter(c=>c.type==='bildschema/save_routines').slice(-1)[0].routines.filter(r=>r.agenda))")
        print("saved", saved[:300])
        rid=json.loads(saved)[0]["id"]; sids=[x["id"] for x in json.loads(saved)[0]["steps"]]
        pg.evaluate(f"window.AG=[{{key:'{rid}|1',id:'{rid}',name:'Lördag',start:new Date(Date.now()-60000).toISOString(),end:null,manual:true,steps:[{{id:'{sids[0]}',title:'Städa rummet',image:null,done:false}},{{id:'{sids[1]}',title:'Handla',image:null,done:false}}]}}]")
        pg.wait_for_timeout(4500)
        C=P.locator("bildschema-agenda-card")
        print("card steps", C.locator(".step").count())
        C.locator(".step").nth(0).click(); pg.wait_for_timeout(300); C.locator(".step").nth(1).click(); pg.wait_for_timeout(300)
        print("close btn", C.locator(".close").count())
        pg.screenshot(path=f"agp_{vw}.png", full_page=True)
        C.locator(".step").nth(1).click(); pg.wait_for_timeout(300); print("after undo close", C.locator(".close").count())
        C.locator(".step").nth(1).click(); pg.wait_for_timeout(300); C.locator(".close").click(); pg.wait_for_timeout(300)
        print("after close", C.inner_text()[:60])
        pg.close()
    print(errs); b.close()
srv.kill()
