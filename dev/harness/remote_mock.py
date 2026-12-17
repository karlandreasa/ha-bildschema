"""A stand-in for the remote control part of Bildschema's web server (for testing remote.html in a browser).
Account: elsa / hemlig (user), admin / admin1 (administrator). Usage: python3 remote_mock.py <port>"""
import http.server, json, os, pathlib, sys, time

WEB = pathlib.Path(__file__).resolve().parents[2] / "core/bildschema_core/web"
USERS = {"elsa": ("hemlig", {"name": "Elsa", "role": "user", "admin_url": None}),
         "admin": ("admin1", {"name": "Pappa", "role": "admin", "admin_url": "http://ha.local:8123/bildschema"})}
SESSIONS = {}
ON = []
PLAYED = []
SAVED = []
DATA = {"agendas": [{"key": "a|1", "id": "a", "name": "Lördag", "start": "2026-12-05T08:00:00+01:00", "end": None, "manual": True,
                     "steps": [{"id": "s1", "title": "Städa", "image": None, "done": False}, {"id": "s2", "title": "Handla", "image": None, "done": False}]}],
        "checklists": [{"id": "c", "title": "Hem", "items": [{"id": "i1", "text": "Jacka", "done": False, "image": None}]}],
        "progress": [{"id": "p", "title": "Läxor", "rows": [{"id": "m", "name": "Matte", "parts": 5, "filled": 2, "trophies": 2},
                                                            {"id": "s", "name": "Svenska", "parts": 3, "filled": 3, "trophies": 0}]}]}


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, body, ctype="application/json", headers=()):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", len(b))
        for k, v in headers: self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

    def user(self):
        c = self.headers.get("Cookie") or ""
        tok = next((x.split("=", 1)[1] for x in c.split("; ") if x.startswith("bildschema_session=")), None)
        return SESSIONS.get(tok)

    def do_GET(self):
        if self.path.startswith("/fjarrkontroll/bildschema-remote.js"):
            return self.send(200, (WEB / "bildschema-remote.js").read_bytes(), "text/javascript")
        if self.path.startswith("/played"):
            return self.send(200, json.dumps(PLAYED))
        if self.path.startswith("/fjarrkontroll/me"):
            return self.send(200, json.dumps({"user": self.user()}))
        if self.path.startswith("/fjarrkontroll"):
            html = (WEB / "remote.html").read_text().replace("/*BOOT*/null", json.dumps({"lang": "sv", "version": "x"}))
            return self.send(200, html, "text/html; charset=utf-8")
        self.send(404, "{}")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.path == "/fjarrkontroll/login":
            u = USERS.get(body.get("username", "").lower())
            if not u or u[0] != body.get("password"):
                return self.send(401, json.dumps({"error": "Fel användarnamn eller lösenord"}))
            tok = "t" + body["username"]; SESSIONS[tok] = u[1]
            return self.send(200, json.dumps({"user": u[1]}), headers=[("Set-Cookie", f"bildschema_session={tok}; Path=/fjarrkontroll; HttpOnly; SameSite=Strict")])
        if self.path == "/fjarrkontroll/logout":
            return self.send(200, "{}", headers=[("Set-Cookie", "bildschema_session=; Path=/fjarrkontroll; Max-Age=0")])
        if self.path == "/fjarrkontroll/api":
            if not self.user():
                return self.send(401, json.dumps({"error": "login"}))
            t = body.get("type")
            if t == "bildschema/agenda_check":
                next(s for s in DATA["agendas"][0]["steps"] if s["id"] == body["step"])["done"] = body["done"]
                return self.send(200, json.dumps({"agendas": DATA["agendas"]}))
            pg = DATA["progress"][0]
            if t == "bildschema/remote_progress" and not pg.get("done"):
                r = next(r for r in pg["rows"] if r["id"] == body["row"])
                r["filled"] = max(0, min(r["parts"], r["filled"] + body["delta"]))
                if all(x["filled"] >= x["parts"] for x in pg["rows"]):
                    pg.update(done=True, undo=int(time.time() * 1000) + 120000, pot=pg.get("pot", 0) + 1, last=r["id"])
            if t == "bildschema/remote_progress_undo" and pg.get("done"):
                next(r for r in pg["rows"] if r["id"] == pg["last"])["filled"] -= 1
                pg.update(done=False, undo=0, pot=pg["pot"] - 1)
            if t == "bildschema/remote_check":
                next(i for i in DATA["checklists"][0]["items"] if i["id"] == body["item"])["done"] = body["done"]
            out = dict(DATA)
            if self.user().get("role") == "admin":
                if t == "bildschema/remote_show": ON[:] = ([] if body.get("close") else ON) if body["ref"] in ON else [body["ref"]]
                if t == "bildschema/remote_close_all": ON[:] = []
                out.update(admin=True, menu={"routines": [{"ref": "r:m", "name": "Morgonrutin"}], "agendas": [{"ref": "r:a", "name": "Lördag"}],
                                             "boards": [{"ref": "b:c", "name": "Hem", "type": "checklist"}, {"ref": "b:p", "name": "Läxor", "type": "progress"}],
                                             "splits": [{"ref": "b:s", "name": "Morgon + läxor", "type": "split"}], "on": list(ON), "busy": bool(ON), "tap_play": os.environ.get("TAP") == "1",
                                             "sounds": [{"id": "builtin:pling", "name": "Pling"}, {"id": "builtin:gong", "name": "Gonggong"}, {"id": "s1", "name": "Fanfar"}] + SAVED,
                                             "speakers": [{"id": "media_player.kok", "name": "Kök"}, {"id": "media_player.tv", "name": "Vardagsrum tv"}]})
                if t == "bildschema/remote_sound": PLAYED.append((body["sound"], body["players"]))
                if t == "bildschema/remote_record":
                    sid = None
                    if body.get("save"):
                        sid = f"rec{len(SAVED) + 1}"
                        SAVED.append({"id": sid, "name": body.get("name") or f"Inspelning {len(SAVED) + 1}"})
                        out["menu"]["sounds"] = out["menu"]["sounds"] + [SAVED[-1]]
                    if body.get("players"): PLAYED.append((sid or "temp", body["players"], len(body["data"]), body.get("ext")))
                    out["recorded"] = sid
            return self.send(200, json.dumps(out))
        self.send(404, "{}")


http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
