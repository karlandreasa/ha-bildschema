import subprocess, time
from playwright.sync_api import sync_playwright
procs=[subprocess.Popen(["python3","mock.py",f"board-n{n}",str(8730+i)]) for i,n in enumerate([5,12,30,40,60])]
time.sleep(1)
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]
    for i,n in enumerate([5,12,30,40,60]):
        for vw,vh in [(1280,720),(390,700)]:
            pg=b.new_page(viewport={"width":vw,"height":vh}); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{8730+i}/"); pg.wait_for_timeout(1500)
            info=pg.evaluate("(()=>{const bd=document.getElementById('board').firstChild; const r=bd.querySelector('.rows'); return [bd.style.fontSize, r.className, r.offsetHeight, bd.querySelector('.vp').offsetHeight]})()")
            print(n,vw,info)
            if n in (30,60) and vw==1280: pg.screenshot(path=f"hs_n{n}.png")
            if n==60 and vw==1280:
                pg.wait_for_timeout(9000); pg.screenshot(path="hs_n60b.png"); print(pg.evaluate("getComputedStyle(document.querySelector('.rows')).transform"))
            pg.close()
    print(errs); b.close()
for p_ in procs: p_.kill()
