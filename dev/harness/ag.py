import subprocess, time
from playwright.sync_api import sync_playwright
modes=["agenda","agenda2","agendaall"]
procs=[subprocess.Popen(["python3","mock.py",m,str(8760+i)]) for i,m in enumerate(modes)]
time.sleep(1)
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]
    for i,m in enumerate(modes):
        for q in ["", "?view=timeline", "?view=now"]:
            pg=b.new_page(viewport={"width":1280,"height":720}); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{8760+i}/{q}"); pg.wait_for_timeout(1500)
            pg.screenshot(path=f"ag_{m}{q.replace('?view=','_')}.png"); pg.close()
    print(errs); b.close()
for x in procs: x.kill()
