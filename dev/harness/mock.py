import json, os, sys, time, http.server, pathlib, urllib.parse
REPO = pathlib.Path(__file__).resolve().parents[2]
HTML_PATH = REPO / "core/bildschema_core/web/display.html"
BOOTID = ["b1"]
MODE = sys.argv[1] if len(sys.argv) > 1 else "running"
EMO = {"wake":"⏰","dress":"👕","eat":"🥣","teeth":"🪥","coat":"🧥","walk":"🚶"}
PHOTO='<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200" viewBox="0 0 300 200"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff9a3c"/><stop offset="1" stop-color="#c2185b"/></linearGradient></defs><rect width="300" height="200" fill="url(#g)"/><circle cx="220" cy="70" r="35" fill="#ffe082"/><path d="M0 160 L80 90 L150 150 L210 110 L300 170 L300 200 L0 200Z" fill="#2e7d32"/></svg>'
PINK='<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400"><defs><radialGradient id="p" cx="50%" cy="45%" r="70%"><stop offset="0" stop-color="#ffd1e6"/><stop offset="1" stop-color="#f48fb1"/></radialGradient></defs><rect width="400" height="400" fill="url(#p)"/><circle cx="200" cy="210" r="95" fill="#fff59d" stroke="#5d4037" stroke-width="8"/><circle cx="165" cy="190" r="12" fill="#5d4037"/><circle cx="235" cy="190" r="12" fill="#5d4037"/><path d="M150 240 Q200 285 250 240" stroke="#5d4037" stroke-width="9" fill="none"/></svg>'
def svg(e): return f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 100 100"><text x="50" y="72" font-size="70" text-anchor="middle">{e}</text></svg>'
steps=[("Vakna","wake",5),("Klä på dig","dress",10),("Frukost","eat",20),("Borsta tänderna","teeth",5),("Ytterkläder","coat",5),("Gå till skolan","walk",15)]
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send(self, body, ct):
        b = body.encode(); self.send_response(200); self.send_header("Content-Type", ct); self.send_header("Content-Length", len(b)); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        self.server.posts = getattr(self.server, "posts", []) + [self.rfile.read(int(self.headers.get("Content-Length",0))).decode()]
        return self.send('{"ok":true}', "application/json")
    def do_GET(self):
        if self.path.startswith("/posts"): return self.send(json.dumps(getattr(self.server,"posts",[])), "application/json")
        p = self.path.split("?")[0]
        if p == "/": self.server.pages = getattr(self.server, "pages", 0) + 1; return self.send(HTML_PATH.read_text().replace("/*BOOT*/null", json.dumps({"lang":"sv","key":"","version":"t","boot":BOOTID[0]})), "text/html; charset=utf-8")
        if p == "/aquarium.js": return self.send((REPO / "core/bildschema_core/web/aquarium.js").read_text(), "text/javascript")
        if p == "/reboot": BOOTID[0] = "b2"; return self.send("ok","text/plain")
        if p == "/pages": return self.send(str(getattr(self.server,"pages",0)),"text/plain")
        if p.startswith("/sound/"):
            b=open(REPO / "core/bildschema_core/sounds/pling.wav","rb").read(); self.send_response(200); self.send_header("Content-Type","audio/wav"); self.send_header("Content-Length",len(b)); self.end_headers(); self.wfile.write(b); return
        if p.startswith("/glass/") or (p.startswith("/image/") and p[7:] in ("eat", "dress")):
            # Real pictures (PNG) for the photo-like steps, and the server-made "glass" behind them (as Bildschema makes it).
            import io, urllib.parse
            from PIL import Image, ImageDraw
            sys.path.insert(0, str(REPO / "core"))
            from bildschema_core.manager import _make_glass
            name = p.split("/")[2]
            path = pathlib.Path(f"/tmp/mock-{name}.png")
            if not path.exists():
                if name == "dress":
                    im = Image.new("RGB", (300, 200), "#ff9a3c"); d = ImageDraw.Draw(im)
                    for y in range(200): d.line([(0, y), (300, y)], fill=(255, 154 - y // 3, 60 + y // 2))
                    d.ellipse((110, 50, 190, 130), fill="#2f6fde"); d.rectangle((0, 160, 300, 200), fill="#3b8a3e")
                else:
                    im = Image.new("RGB", (400, 400), "#ffb3d1"); d = ImageDraw.Draw(im)
                    d.ellipse((90, 90, 310, 310), fill="#fff0a0", outline="#5a3b2e", width=10)
                im.save(path)
            if p.startswith("/image/"):
                b = path.read_bytes(); ct = "image/png"
            else:
                q = dict(urllib.parse.parse_qsl(self.path.split("?", 1)[1]))
                b = _make_glass(path, 0, {k: float(q[k]) for k in ("ar", "ex", "ey", "ew", "eh", "x", "y", "z", "b", "w")}); ct = "image/png"
                self.server.glass = getattr(self.server, "glass", 0) + 1
            self.send_response(200); self.send_header("Content-Type", ct); self.send_header("Content-Length", len(b)); self.end_headers(); self.wfile.write(b); return
        if p == "/glasscount": return self.send(str(getattr(self.server, "glass", 0)), "text/plain")
        if p.startswith("/image/"): return self.send(PINK if p[7:]=="eat" else PHOTO if p[7:]=="dress" else svg(EMO[p[7:]]), "image/svg+xml")
        if p.startswith("/still/"): return self.send(svg("⏸"), "image/svg+xml")
        global MODE
        if MODE.startswith("split") or getattr(self.server, "split", False):
            self.server.split = True
            import urllib.parse
            part = dict(urllib.parse.parse_qsl(self.path.split("?", 1)[1] if "?" in self.path else "")).get("part", "")
            MODE = "board-pg" if part.startswith("b:") else "running" if part.startswith("r:") else "split"
            if MODE == "split":
                return self.send(json.dumps({"now": int(time.time()*1000), "time_zone": "Europe/Stockholm", "routine": None, "next": None, "theme": os.environ.get("THEME","dark"),
                    "split": {"parts": ["r:r1", "b:b4"], "ratio": 50}, "utc_offset": 3600, "version": "t", "boot": BOOTID[0], "board": None, "rev": None}), "application/json")
        now = int(time.time()*1000)
        start = {"warn": now-35*60000+12000, "soon": now-15*60000+3000, "running": now-17.5*60000, "pending": now+8*60000, "finished": now-62*60000}.get(MODE, now)
        board = None
        if MODE.startswith("board"):
            kind = MODE.split("-")[1]
            b = None if kind[0] in "nw" else {"hs":{"id":"b1","type":"highscore","title":"Läsning","unit":"sidor","rows":[{"name":"Elsa","score":312},{"name":"Ville","score":290},{"name":"Pappa","score":120},{"name":"Mamma","score":88}]},
                 "cl":{"id":"b2","type":"checklist","title":"När vi kommer hem","items":[{"id":"i1","text":"Häng av jackan","done":True,"image":None},{"id":"i2","text":"Skorna i hallen","done":False,"image":"image/coat"},{"id":"i3","text":"Packa upp matlådan","done":False,"image":None},{"id":"i4","text":"Tvätta händerna","done":False,"image":None}]},
                 "pg":{"id":"b4","type":"progress","title":"Läxor","scale":({"w":int(os.environ["SW"]),"h":int(os.environ.get("SH","100"))} if os.environ.get("SW") else None),"scale_split":({"w":int(os.environ["SW"]),"h":int(os.environ.get("SH","100"))} if os.environ.get("SW") else None),"rows":[{"id":"m","name":"Matte","parts":5,"filled":3,"trophies":2},{"id":"s","name":"Svenska","parts":3,"filled":3,"trophies":1},{"id":"e","name":"Engelska glosor","parts":4,"filled":0,"trophies":0},{"id":"o","name":"SO – Åland och Öresund","parts":8,"filled":6,"trophies":0}]},
                 "ph":{"id":"b3","type":"photos","title":"","seconds":5,"kenburns":True,"photos":["image/dress","image/eat"]}}.get(kind)
            board = {"rotate":30,"list":[b]}
        if MODE.startswith("board-n"):
            n=int(MODE[7:]); board={"rotate":30,"list":[{"id":"bx","type":"highscore","title":"Läsning","unit":"p","sep":".","rows":[{"name":f"Spelare nummer {i+1}","score":307182880-i*1234567} for i in range(n)]}]}
        if MODE=="board-aq":
            # The aquarium: the default fish (+ EXTRA random ones, one of them dropped in 5 s after the start), LAMP=0 = light off.
            sys.path.insert(0, str(REPO / "core"))
            from bildschema_core import aquarium as aqm
            if not hasattr(self.server, "aq"):
                tank = {"id": "aq1", "type": "aquarium", **aqm.new_tank()}
                aqm.clean_settings(tank)
                tank["feed"] = int(os.environ.get("FEED", "1")); tank["chase"] = "often"; tank["lamp"] = os.environ.get("LAMP", "1") == "1"; tank["xmas"] = os.environ.get("XMAS", "") != ""; tank["santa_hat"] = os.environ.get("HAT", "") != ""; tank["quality"] = os.environ.get("QUALITY", "auto")
                tank["max_visible"] = int(os.environ.get("MAXV", "12")); tank["planted"] = now - 30 * 864e5
                for f in tank["fish"]: f["born"] = now - 30 * 864e5
                for i in range(int(os.environ.get("EXTRA", "0"))): tank["fish"].append(aqm.new_fish(taken=tank["fish"]))
                tank["fish"][0]["count"] = int(os.environ.get("COUNT", "1"))
                if os.environ.get("PTXT"): tank["pump_text"] = "custom"; tank["pump_label"] = os.environ["PTXT"]
                if os.environ.get("SEED"): tank["seed"] = int(os.environ["SEED"])
                if os.environ.get("MOVES"): tank["moves"] = json.loads(os.environ["MOVES"])
                if os.environ.get("CRAY"): tank["fish"].append(aqm.new_fish("crayfish", taken=tank["fish"], c1="#8a3a22", c2="#5e2414", c3="#c2683f", name="Kräftan", born=now - 30 * 864e5))
                if os.environ.get("DISCUS"): tank["fish"].append(aqm.new_fish("discus", taken=tank["fish"], c1="#e04080", c2="#ffd000", c3="#ff90b0", pattern=4, born=now - 30 * 864e5))
                if os.environ.get("DROP"): tank["fish"][-1]["arrive"] = now + 5000
                self.server.aq = tank
            board = {"rotate": 30, "list": [{"id": "aq1", "type": "aquarium", "title": "", "scale": None, "scale_split": None, **aqm.board_json(self.server.aq)}]}
        if MODE=="board-web":
            board={"rotate":30,"list":[{"id":"bw","type":"web","title":"Webb","url":"http://127.0.0.1:8710/embed.html","zoom":100}]}
        r = None if (MODE=="idle" or board) else {"id":"r1","name":"Morgonrutin","start":int(start),"manual":False,
             "steps":[{"title":t,"minutes":m,"image":(f"image/{i}" if i!="walk" else None),"still":None,"transparent":(i in ("wake","teeth","coat")),"view":({"row":{"fit":"contain","x":50,"y":50,"zoom":1},"big":{"fit":"contain","x":50,"y":50,"zoom":1}} if i=="eat" else None)} for t,i,m in steps],
             "cues":[{"at":15*60000,"key":"2start","mode":"sound","url":"sound/builtin:pling"},{"at":35*60000-10000,"key":"2warn","mode":"tts","text":"10 sekunder kvar av Frukost"}],"scale":({"w":int(os.environ["RW"]),"h":int(os.environ.get("RH","100"))} if os.environ.get("RW") else None),"display":os.environ.get("DISP")}
        if MODE.startswith("agenda"):
            done = {"agenda": set(), "agenda2": {"Klä på dig","Borsta tänderna"}, "agendaall": {t for t,_,_ in steps}}[MODE]
            r = {"id":"a1","name":"Lördag","agenda":True,"start":now-3600000,"end":now+3600000,"manual":False,
                 "steps":[{"id":i,"title":t,"minutes":1,"done":t in done,"image":(f"image/{i}" if i!="walk" else None),"still":None,"transparent":(i in ("wake","teeth","coat")),"view":None} for t,i,m in steps],"cues":None,"display":os.environ.get("DISP"),"touch":os.environ.get("TOUCH")=="1","key":"r1|x","scale":({"w":int(os.environ["RW"]),"h":int(os.environ.get("RH","100"))} if os.environ.get("RW") else None)}
        self.send(json.dumps({"now":now,"time_zone":"Europe/Stockholm","routine":r,"next":{"name":"Kvällsrutin","start":now+3*3600000},"theme":os.environ.get("THEME","dark"),"clock_view":(json.loads(os.environ["CLOCK"]) if os.environ.get("CLOCK") else ({"clock":{"on":True,"pos":"br","size":100,"mode":"overlay"},"title":{"on":False,"pos":"tc","size":100,"mode":"room"}} if board and board.get("list") and board["list"][0].get("type") in ("photos","aquarium") else ({"clock":{"on":True,"pos":"tc","size":100,"mode":"room"},"title":{"on":True,"pos":"tc","size":100,"mode":"room"}} if (r or board) else None))),"show_seconds":True,"text_size":int(os.environ.get("TS","1")),"text_sizes":json.loads(os.environ.get("TSZ","{}")),"show_total":False,"dim_done":False,"blur_bg":True,"error":None,"utc_offset":3600,"version":"t","boot":BOOTID[0],"board":board,"rev":None,
            # how the page is laid out (the engine: the address's view=, else the routine's choice)
            "layout":(__import__("urllib.parse").parse.parse_qs(__import__("urllib.parse").parse.urlparse(self.path).query).get("view") or [{"list":"timeline","now":"now"}.get(os.environ.get("DISP") or "", "full")])[0]}), "application/json")
http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), H).serve_forever()
