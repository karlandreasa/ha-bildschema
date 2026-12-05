import subprocess, time, json
from playwright.sync_api import sync_playwright
srv=subprocess.Popen(["python3","-m","http.server","8710"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]
    # 1: fallback list with search
    pg=b.new_page(viewport={"width":1300,"height":1000}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:8710/panel_bd.html"); pg.wait_for_timeout(700); P=pg.locator("bildschema-panel")
    pg.evaluate("for (const n of ['Sovrum','Kök','Hall','Sängbord','Vardagsrum']) p._hass.states['light.'+n.toLowerCase().replace(/[^a-z]/g,'')]={entity_id:'light.'+n.toLowerCase().replace(/[^a-z]/g,''),attributes:{friendly_name:n}}")
    P.locator('[data-lton="0"]').check(); pg.wait_for_timeout(300)
    P.locator('[data-ltfilter]').press_sequentially("sov"); pg.wait_for_timeout(200)
    print("filtered", P.locator('[data-lt="light"]').count(), pg.evaluate("p.shadowRoot.activeElement && p.shadowRoot.activeElement.dataset.ltfilter"))
    P.locator('[data-lt="light"]').first.check(); pg.wait_for_timeout(4500)
    print("fallback lights", pg.evaluate("JSON.stringify(p._routine.steps[0].light.lights)"), "picker?", pg.evaluate("!!p._pickerOk"))
    pg.close()
    # 2: with a stand-in ha-selector
    pg=b.new_page(viewport={"width":1300,"height":1000}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script("""customElements.define('ha-selector', class extends HTMLElement { set value(v){this._v=v; this.textContent='PICKER:'+JSON.stringify(v);} get value(){return this._v} });""")
    pg.goto("http://127.0.0.1:8710/panel_bd.html"); pg.wait_for_timeout(700); P=pg.locator("bildschema-panel")
    P.locator('[data-lton="0"]').check(); pg.wait_for_timeout(400)
    print("picker shown", P.locator("ha-selector").count(), json.dumps(pg.evaluate("p._ltPicker.selector")))
    pg.evaluate("p._ltPicker.dispatchEvent(new CustomEvent('value-changed',{detail:{value:['light.a','light.b','switch.x']}}))")
    P.locator('[data-lt="color"]').uncheck(); pg.wait_for_timeout(200)
    print("after", pg.evaluate("JSON.stringify(p._routine.steps[0].light.lights)"), P.locator("ha-selector").inner_text())
    pg.close()
    print(errs); b.close()
srv.kill()
