from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":390,"height":800}, has_touch=True, is_mobile=True); errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:8710/panel_bd.html"); pg.wait_for_timeout(700); P=pg.locator("bildschema-panel")
    pg.evaluate("const o=p._render.bind(p); window.R=0; p._render=function(){window.R++; return o();}")
    P.locator('[data-act="bdnew"][data-type="highscore"]').click(); pg.wait_for_timeout(300)
    for sel in ['[data-bd="title"]','[data-bd="rname"]','[data-bd="rscore"]']:
        pg.evaluate("window.R=0")
        P.locator(sel).first.tap(); P.locator(sel).first.press_sequentially("123", delay=150); pg.wait_for_timeout(1500)
        print(sel, "renders", pg.evaluate("window.R"))
    P.locator('[data-act="select"]').first.tap(); pg.wait_for_timeout(300)
    for sel in ['[data-f="name"]','[data-f="title"]','[data-f="minutes"]']:
        pg.evaluate("window.R=0"); P.locator(sel).first.tap(); P.locator(sel).first.press_sequentially("1", delay=150); pg.wait_for_timeout(500)
        print(sel, "renders", pg.evaluate("window.R"))
    print(errs); b.close()
