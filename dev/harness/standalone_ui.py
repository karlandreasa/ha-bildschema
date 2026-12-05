import subprocess, time
from playwright.sync_api import sync_playwright
srv=subprocess.Popen(["python3","standalone_server.py","8790"],stdout=subprocess.DEVNULL,stderr=open("/tmp/sa.err","w")); time.sleep(2.5)
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]
    pg=b.new_page(viewport={"width":1300,"height":900}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type=="error" and errs.append(m.text))
    pg.goto("http://127.0.0.1:8790/"); pg.wait_for_timeout(600); pg.screenshot(path="sa_login.png")
    pg.fill("input[name=username]","admin"); pg.fill("input[name=password]","admin1"); pg.click("button.main"); pg.wait_for_timeout(1500)
    P=pg.locator("bildschema-panel")
    print("tabs:", P.locator("nav.tabs button").all_inner_texts(), "logout:", P.locator('[data-act="logout"]').count())
    pg.screenshot(path="sa_admin.png")
    P.locator('[data-act="settings"]').first.click(); pg.wait_for_timeout(1200)
    print("system card:", P.locator("#system select").count(), "tls:", P.locator("#tlscard").count())
    P.locator("#system").screenshot(path="sa_system.png")
    P.locator('[data-sys="keyboard"]').select_option("no"); pg.wait_for_timeout(700)
    print("toast:", P.locator("#toasts").inner_text()[:80])
    P.locator('[data-act="usernew"]').click(); pg.wait_for_timeout(200); print("role select:", P.locator('[data-us="role"]').count())
    P.locator('[data-act="logout"]').click(); pg.wait_for_timeout(1200); print("after logout login form:", pg.locator("form").count())
    pg.fill("input[name=username]","elsa"); pg.fill("input[name=password]","hemlig"); pg.click("button.main"); pg.wait_for_timeout(1500)
    print("user tabs:", P.locator("nav.tabs button").all_inner_texts(), "cog:", P.locator('[data-act="settings"]').count())
    pg.set_viewport_size({"width":390,"height":800}); pg.wait_for_timeout(500); pg.screenshot(path="sa_user.png")
    print(errs); b.close()
srv.kill(); print(open("/tmp/sa.err").read()[-1500:])
