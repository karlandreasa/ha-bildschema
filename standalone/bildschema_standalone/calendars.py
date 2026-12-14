"""Calendars in the standalone version: Google (Calendar API, signed in with a code as on a TV) and CalDAV
(iCloud, Fastmail, Nextcloud …). Each calendar that is turned on looks to the panel like one of Home
Assistant's calendar entities ("calendar.…"), so the panel's calendar works as in Home Assistant.

Logins (Google's refresh token, CalDAV passwords) are in .storage/bildschema.calendars (only the service can
read it), and only in backups that are protected with a password."""

from __future__ import annotations

import asyncio
import base64
import datetime as dt
import logging
import re
import time
import unicodedata
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote, urlencode, urljoin, urlparse

import voluptuous as vol

from bildschema_core import api
from bildschema_core.errors import BildschemaError, error
from bildschema_core.i18n import tr

from . import dt as dtu
from . import ical

_LOGGER = logging.getLogger(__name__)

STORE_KEY = "bildschema.calendars"
GOOGLE_SCOPE = "https://www.googleapis.com/auth/calendar"
GOOGLE_DEVICE = "https://oauth2.googleapis.com/device/code"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
GOOGLE_API = "https://www.googleapis.com/calendar/v3"
DAV = "{DAV:}"
CAL = "{urn:ietf:params:xml:ns:caldav}"
PRESETS = {"icloud": "https://caldav.icloud.com/", "fastmail": "https://caldav.fastmail.com/"}


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes
    url: str

    def json(self) -> Any:
        import json  # noqa: PLC0415

        return json.loads(self.body or b"null")

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")


class Http:
    """HTTP out of Bildschema (tests replace `request`). Redirects are followed with the same method."""

    def __init__(self) -> None:
        self._session = None

    async def request(self, method: str, url: str, *, headers: dict[str, str] | None = None, data: bytes | str | None = None,
                      auth: tuple[str, str] | None = None) -> Response:
        import aiohttp  # noqa: PLC0415

        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
        hdrs = dict(headers or {})
        if auth:
            hdrs["Authorization"] = "Basic " + base64.b64encode(f"{auth[0]}:{auth[1]}".encode()).decode()
        for _ in range(6):
            async with self._session.request(method, url, headers=hdrs, data=data, allow_redirects=False) as resp:
                body = await resp.read()
                if resp.status in (301, 302, 303, 307, 308) and resp.headers.get("Location"):
                    url = urljoin(url, resp.headers["Location"])
                    continue
                return Response(resp.status, {k.lower(): v for k, v in resp.headers.items()}, body, str(resp.url))
        raise error("too many redirects")

    async def close(self) -> None:
        if self._session is not None:
            await self._session.close()


def _slug(name: str) -> str:
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_") or "kalender"


def _when(value: str) -> dt.datetime:
    when = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return when if when.tzinfo else when.replace(tzinfo=dtu.get_default_time_zone())


class Calendars:
    def __init__(self, p) -> None:
        self.p = p
        self.http = Http()
        self.accounts: list[dict[str, Any]] = []
        self.calendars: list[dict[str, Any]] = []
        self._store = p.store(STORE_KEY)
        self._tokens: dict[str, tuple[str, float]] = {}
        self._masters: dict[tuple[str, str], tuple[str | None, float]] = {}
        self._flows: dict[str, dict[str, Any]] = {}

    def _t(self, text: str, **kw: Any) -> str:
        return tr(self.p.language, text, **kw)

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.accounts = data.get("accounts", [])
        self.calendars = data.get("calendars", [])

    async def _save(self) -> None:
        await self._store.async_save({"accounts": self.accounts, "calendars": self.calendars})

    def backup(self) -> dict[str, Any]:
        return {"accounts": self.accounts, "calendars": self.calendars}

    async def async_restore(self, data: dict[str, Any], merge: bool = True) -> None:
        """From a backup: the logins here stay and the file's new ones are added (not `merge`: exactly the file's)."""
        if merge:
            have_a = {a.get("account") for a in self.accounts}
            have_c = {c.get("entity") for c in self.calendars}
            self.accounts = self.accounts + [a for a in data.get("accounts", []) if a.get("account") not in have_a]
            self.calendars = self.calendars + [c for c in data.get("calendars", []) if c.get("account") not in have_a and c.get("entity") not in have_c]
        else:
            self.accounts, self.calendars = data.get("accounts", []), data.get("calendars", [])
        self._tokens.clear()
        self._masters.clear()
        await self._save()

    async def async_stop(self) -> None:
        for flow in self._flows.values():
            if flow.get("task"):
                flow["task"].cancel()
        await self.http.close()

    # ------------------------------------------------------------------ for the panel
    def export(self) -> dict[str, Any]:
        return {"accounts": [{"account": a["account"], "kind": a["kind"], "name": a.get("name", "")} for a in self.accounts],
                "calendars": [{k: c.get(k) for k in ("entity", "account", "name", "enabled", "writable")} for c in self.calendars]}

    def states(self) -> dict[str, Any]:
        """The calendars that are on, as Home Assistant states (supported_features 3 = create and delete events)."""
        return {c["entity"]: {"entity_id": c["entity"], "state": "off",
                              "attributes": {"friendly_name": c["name"], "supported_features": 3 if c.get("writable") else 0}}
                for c in self.calendars if c.get("enabled")}

    def _cal(self, entity: str) -> tuple[dict[str, Any], dict[str, Any]]:
        cal = next((c for c in self.calendars if c["entity"] == entity), None)
        acc = next((a for a in self.accounts if cal and a["account"] == cal["account"]), None)
        if cal is None or acc is None:
            raise error(self._t("Kalendern finns inte"))
        return cal, acc

    def _entity_for(self, name: str) -> str:
        base, n = "calendar." + _slug(name), 1
        entity = base
        taken = {c["entity"] for c in self.calendars}
        while entity in taken:
            n += 1
            entity = f"{base}_{n}"
        return entity

    def _add_calendars(self, account: str, found: list[tuple[str, str, bool]]) -> None:
        known = {(c["account"], c["remote"]) for c in self.calendars}
        for remote, name, writable in found:
            if (account, remote) not in known:
                self.calendars.append({"entity": self._entity_for(name), "account": account, "remote": remote, "name": name,
                                       "enabled": True, "writable": writable})

    async def async_toggle(self, entity: str, enabled: bool) -> None:
        cal, _acc = self._cal(entity)
        cal["enabled"] = enabled
        await self._save()

    async def async_remove_account(self, account: str) -> None:
        if not any(a["account"] == account for a in self.accounts):
            raise error(self._t("Kontot finns inte"))
        self.accounts = [a for a in self.accounts if a["account"] != account]
        self.calendars = [c for c in self.calendars if c["account"] != account]
        self._tokens.pop(account, None)
        await self._save()

    # ------------------------------------------------------------------ reading
    async def async_events(self, entity: str, start: dt.datetime, end: dt.datetime) -> list[dict[str, Any]]:
        """Events as Home Assistant's calendar API gives them (the panel reads these)."""
        cal, acc = self._cal(entity)
        if acc["kind"] == "google":
            return await self._g_events(acc, cal, start, end)
        return await self._d_events(acc, cal, start, end)

    async def async_platform_events(self, entity: str, start: dt.datetime, end: dt.datetime) -> list[dict[str, Any]]:
        """Events as Home Assistant's calendar.get_events gives them (the display's schedule reads these)."""
        out = []
        for e in await self.async_events(entity, start, end):
            out.append({"summary": e["summary"], "description": e.get("description"), "location": e.get("location"),
                        "start": e["start"].get("dateTime") or e["start"].get("date"),
                        "end": e["end"].get("dateTime") or e["end"].get("date")})
        return out

    async def async_create(self, entity: str, event: dict[str, Any]) -> None:
        cal, acc = self._cal(entity)
        if not cal.get("writable"):
            raise error(self._t("Den här kalendern går inte att ändra"))
        start, end = _when(event["dtstart"]), _when(event["dtend"])
        if acc["kind"] == "google":
            await self._g_create(acc, cal, event, start, end)
        else:
            await self._d_create(acc, cal, event, start, end)

    async def async_delete(self, entity: str, uid: str, recurrence_id: str | None, recurrence_range: str | None) -> None:
        cal, acc = self._cal(entity)
        if not cal.get("writable"):
            raise error(self._t("Den här kalendern går inte att ändra"))
        future = (recurrence_range or "").upper() == "THISANDFUTURE"
        if acc["kind"] == "google":
            await self._g_delete(acc, cal, uid, recurrence_id, future)
        else:
            await self._d_delete(acc, uid, recurrence_id, future)

    # ------------------------------------------------------------------ Google
    async def async_google_start(self, client_id: str, client_secret: str) -> dict[str, Any]:
        r = await self.http.request("POST", GOOGLE_DEVICE, headers={"Content-Type": "application/x-www-form-urlencoded"},
                                    data=urlencode({"client_id": client_id, "scope": GOOGLE_SCOPE}))
        if r.status != 200:
            raise error(self._t("Google svarade: {err}", err=_g_error(r)))
        d = r.json()
        flow = uuid.uuid4().hex[:12]
        self._flows[flow] = {"status": "pending", "error": None, "client_id": client_id, "client_secret": client_secret,
                             "device_code": d["device_code"], "interval": int(d.get("interval", 5)),
                             "expires": time.monotonic() + int(d.get("expires_in", 1800))}
        self._flows[flow]["task"] = self.p.create_task(self._g_poll(flow))
        return {"flow": flow, "user_code": d["user_code"], "verification_url": d.get("verification_url") or d.get("verification_uri"),
                "expires_in": int(d.get("expires_in", 1800))}

    def google_status(self, flow: str) -> dict[str, Any]:
        f = self._flows.get(flow)
        if f is None:
            return {"status": "error", "error": self._t("Inloggningen gick ut. Börja om.")}
        return {"status": f["status"], "error": f["error"]}

    async def _g_poll(self, flow: str) -> None:
        f = self._flows[flow]
        try:
            while time.monotonic() < f["expires"]:
                await asyncio.sleep(f["interval"])
                r = await self.http.request("POST", GOOGLE_TOKEN, headers={"Content-Type": "application/x-www-form-urlencoded"}, data=urlencode({
                    "client_id": f["client_id"], "client_secret": f["client_secret"], "device_code": f["device_code"],
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code"}))
                d = r.json() or {}
                if r.status == 200 and d.get("refresh_token"):
                    await self._g_add(f, d)
                    f["status"] = "done"
                    return
                err = d.get("error")
                if err == "authorization_pending":
                    continue
                if err == "slow_down":
                    f["interval"] += 5
                    continue
                f["status"], f["error"] = "error", self._t("Google svarade: {err}", err=_g_error(r))
                return
            f["status"], f["error"] = "error", self._t("Inloggningen gick ut. Börja om.")
        except BildschemaError as err:
            f["status"], f["error"] = "error", str(err)
        except Exception as err:  # noqa: BLE001 – shown in the panel
            _LOGGER.exception("Bildschema: Google sign-in failed")
            f["status"], f["error"] = "error", str(err)

    async def _g_add(self, f: dict[str, Any], tokens: dict[str, Any]) -> None:
        account = "g_" + uuid.uuid4().hex[:8]
        acc = {"account": account, "kind": "google", "name": "Google", "client_id": f["client_id"],
               "client_secret": f["client_secret"], "refresh_token": tokens["refresh_token"]}
        self._tokens[account] = (tokens["access_token"], time.monotonic() + int(tokens.get("expires_in", 3600)) - 60)
        self.accounts.append(acc)
        try:
            items = await self._g_get(acc, "/users/me/calendarList?minAccessRole=reader")
            found = []
            for it in items.get("items", []):
                if it.get("primary"):
                    acc["name"] = it.get("id", "Google")
                found.append((it["id"], it.get("summaryOverride") or it.get("summary") or it["id"], it.get("accessRole") in ("owner", "writer")))
            self._add_calendars(account, found)
        finally:
            await self._save()

    async def _g_token(self, acc: dict[str, Any]) -> str:
        token = self._tokens.get(acc["account"])
        if token and token[1] > time.monotonic():
            return token[0]
        r = await self.http.request("POST", GOOGLE_TOKEN, headers={"Content-Type": "application/x-www-form-urlencoded"}, data=urlencode({
            "client_id": acc["client_id"], "client_secret": acc["client_secret"], "refresh_token": acc["refresh_token"],
            "grant_type": "refresh_token"}))
        if r.status != 200:
            raise error(self._t("Inloggningen hos Google gick ut eller nekades – ta bort kontot och lägg till det igen ({err})", err=_g_error(r)))
        d = r.json()
        self._tokens[acc["account"]] = (d["access_token"], time.monotonic() + int(d.get("expires_in", 3600)) - 60)
        return d["access_token"]

    async def _g_call(self, acc: dict[str, Any], method: str, path: str, body: Any = None) -> Response:
        import json  # noqa: PLC0415

        token = await self._g_token(acc)
        headers = {"Authorization": f"Bearer {token}"}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body)
        r = await self.http.request(method, GOOGLE_API + path, headers=headers, data=data)
        if r.status >= 400 and not (method == "DELETE" and r.status == 410):  # 410: already deleted
            raise error(self._t("Google svarade: {err}", err=_g_error(r)))
        return r

    async def _g_get(self, acc: dict[str, Any], path: str) -> Any:
        return (await self._g_call(acc, "GET", path)).json()

    async def _g_events(self, acc, cal, start: dt.datetime, end: dt.datetime) -> list[dict[str, Any]]:
        out, page = [], None
        base = f"/calendars/{quote(cal['remote'], safe='')}/events"
        while True:
            q = {"timeMin": start.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
                 "timeMax": end.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
                 "singleEvents": "true", "orderBy": "startTime", "maxResults": "2500"}
            if page:
                q["pageToken"] = page
            d = await self._g_get(acc, f"{base}?{urlencode(q)}")
            for it in d.get("items", []):
                if it.get("status") == "cancelled":
                    continue
                series = it.get("recurringEventId")
                rule = await self._g_rule(acc, cal, series) if series else None
                out.append({"summary": it.get("summary") or "", "start": _g_side(it.get("start", {})), "end": _g_side(it.get("end", {})),
                            "description": it.get("description"), "location": it.get("location"),
                            "uid": series or it["id"], "recurrence_id": it["id"] if series else None, "rrule": rule})
            page = d.get("nextPageToken")
            if not page:
                return out

    async def _g_rule(self, acc, cal, series: str) -> str | None:
        key = (cal["remote"], series)
        hit = self._masters.get(key)
        if hit and hit[1] > time.monotonic():
            return hit[0]
        try:
            master = await self._g_get(acc, f"/calendars/{quote(cal['remote'], safe='')}/events/{quote(series, safe='')}")
            rule = next((r.removeprefix("RRULE:") for r in master.get("recurrence", []) if r.startswith("RRULE:")), None)
        except BildschemaError:
            rule = None
        self._masters[key] = (rule, time.monotonic() + 600)
        return rule

    async def _g_create(self, acc, cal, event, start: dt.datetime, end: dt.datetime) -> None:
        zone = self.p.time_zone
        body: dict[str, Any] = {"summary": event.get("summary", ""),
                                "start": {"dateTime": start.isoformat(), "timeZone": zone},
                                "end": {"dateTime": end.isoformat(), "timeZone": zone},
                                # No notifications: Google would otherwise add the calendar's default ones (e.g. 10 min before).
                                "reminders": {"useDefault": False, "overrides": []}}
        if event.get("description"):
            body["description"] = event["description"]
        if event.get("rrule"):
            body["recurrence"] = ["RRULE:" + event["rrule"].removeprefix("RRULE:")]
        await self._g_call(acc, "POST", f"/calendars/{quote(cal['remote'], safe='')}/events", body)

    async def _g_delete(self, acc, cal, uid: str, recurrence_id: str | None, future: bool) -> None:
        base = f"/calendars/{quote(cal['remote'], safe='')}/events/"
        if not recurrence_id:
            await self._g_call(acc, "DELETE", base + quote(uid, safe=""))
            return
        if not future:
            await self._g_call(acc, "DELETE", base + quote(recurrence_id, safe=""))
            return
        inst = await self._g_get(acc, base + quote(recurrence_id, safe=""))
        master = await self._g_get(acc, base + quote(uid, safe=""))
        orig = inst.get("originalStartTime") or inst.get("start") or {}
        first = master.get("start") or {}
        if orig.get("dateTime"):
            o = _when(orig["dateTime"])
            if first.get("dateTime") and o <= _when(first["dateTime"]):
                await self._g_call(acc, "DELETE", base + quote(uid, safe=""))
                return
            until = (o - dt.timedelta(seconds=1)).astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        else:
            o = dt.date.fromisoformat(orig["date"])
            if first.get("date") and o <= dt.date.fromisoformat(first["date"]):
                await self._g_call(acc, "DELETE", base + quote(uid, safe=""))
                return
            until = (o - dt.timedelta(days=1)).strftime("%Y%m%d")
        rules = []
        for r in master.get("recurrence", []):
            if r.startswith("RRULE:"):
                parts = [x for x in r.removeprefix("RRULE:").split(";") if x and not x.upper().startswith(("UNTIL=", "COUNT="))]
                r = "RRULE:" + ";".join(parts + [f"UNTIL={until}"])
            rules.append(r)
        await self._g_call(acc, "PATCH", base + quote(uid, safe=""), {"recurrence": rules})
        self._masters.pop((cal["remote"], uid), None)

    # ------------------------------------------------------------------ CalDAV
    async def _dav(self, acc, method: str, url: str, body: str | None = None, depth: str | None = None,
                   headers: dict[str, str] | None = None) -> Response:
        hdrs = dict(headers or {})
        if body is not None and "Content-Type" not in hdrs:
            hdrs["Content-Type"] = "application/xml; charset=utf-8"
        if depth is not None:
            hdrs["Depth"] = depth
        r = await self.http.request(method, url, headers=hdrs, data=body.encode() if isinstance(body, str) else body,
                                    auth=(acc["username"], acc["password"]))
        if r.status in (401, 403):
            raise error(self._t("Fel användarnamn eller lösenord (för iCloud behövs ett appspecifikt lösenord)"))
        return r

    async def async_caldav_add(self, url: str, username: str, password: str) -> dict[str, Any]:
        url = PRESETS.get(url, url).strip()
        if not re.match(r"^https?://", url):
            url = "https://" + url
        acc = {"account": "d_" + uuid.uuid4().hex[:8], "kind": "caldav", "name": username, "url": url,
               "username": username, "password": password}
        try:
            found = await self._d_discover(acc)
        except BildschemaError:
            raise
        except Exception as err:  # noqa: BLE001 – network errors are shown to the user
            raise error(self._t("Kunde inte nå kalenderservern: {err}", err=err)) from err
        if not found:
            raise error(self._t("Inga kalendrar hittades hos {name}", name=urlparse(url).hostname or url))
        host = urlparse(url).hostname or ""
        acc["name"] = f"{username} ({host})"
        self.accounts.append(acc)
        self._add_calendars(acc["account"], found)
        await self._save()
        return self.export()

    async def _propfind(self, acc, url: str, props: str, depth: str) -> list[tuple[str, ET.Element]]:
        body = f'<?xml version="1.0" encoding="utf-8"?><d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop>{props}</d:prop></d:propfind>'
        r = await self._dav(acc, "PROPFIND", url, body, depth)
        if r.status != 207:
            return []
        return [(urljoin(r.url or url, href), prop) for href, prop in _multistatus(r.body)]

    async def _d_discover(self, acc) -> list[tuple[str, str, bool]]:
        url = acc["url"]
        principal = None
        for start in (url, urljoin(url, "/.well-known/caldav")):
            for href, prop in await self._propfind(acc, start, "<d:current-user-principal/>", "0"):
                el = prop.find(f"{DAV}current-user-principal/{DAV}href")
                if el is not None and el.text:
                    principal = urljoin(href, el.text.strip())
                    break
            if principal:
                break
        homes: list[str] = []
        if principal:
            for href, prop in await self._propfind(acc, principal, "<c:calendar-home-set/>", "0"):
                homes += [urljoin(href, h.text.strip()) for h in prop.findall(f"{CAL}calendar-home-set/{DAV}href") if h.text]
        homes = homes or [url]
        found: list[tuple[str, str, bool]] = []
        props = "<d:resourcetype/><d:displayname/><c:supported-calendar-component-set/><d:current-user-privilege-set/>"
        for home in homes:
            for href, prop in await self._propfind(acc, home, props, "1"):
                rt = prop.find(f"{DAV}resourcetype")
                if rt is None or rt.find(f"{CAL}calendar") is None:
                    continue
                comps = prop.find(f"{CAL}supported-calendar-component-set")
                if comps is not None and len(comps) and not any(c.get("name", "").upper() == "VEVENT" for c in comps):
                    continue  # e.g. only reminders/tasks
                name = (prop.findtext(f"{DAV}displayname") or "").strip() or href.rstrip("/").rsplit("/", 1)[-1]
                privs = prop.find(f"{DAV}current-user-privilege-set")
                writable = True
                if privs is not None and len(privs):
                    names = {p.tag for priv in privs.findall(f"{DAV}privilege") for p in priv}
                    writable = bool(names & {f"{DAV}write", f"{DAV}write-content", f"{DAV}all"})
                if href not in [f[0] for f in found]:
                    found.append((href, name, writable))
        return found

    async def _d_events(self, acc, cal, start: dt.datetime, end: dt.datetime) -> list[dict[str, Any]]:
        fmt = "%Y%m%dT%H%M%SZ"
        body = ('<?xml version="1.0" encoding="utf-8"?><c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">'
                "<d:prop><d:getetag/><c:calendar-data/></d:prop><c:filter><c:comp-filter name=\"VCALENDAR\"><c:comp-filter name=\"VEVENT\">"
                f'<c:time-range start="{start.astimezone(dt.timezone.utc).strftime(fmt)}" end="{end.astimezone(dt.timezone.utc).strftime(fmt)}"/>'
                "</c:comp-filter></c:comp-filter></c:filter></c:calendar-query>")
        r = await self._dav(acc, "REPORT", cal["remote"], body, "1")
        if r.status != 207:
            raise error(self._t("Kalenderservern svarade {status}", status=r.status))
        local = dtu.get_default_time_zone()
        out = []
        for href, prop in _multistatus(r.body):
            data = prop.findtext(f"{CAL}calendar-data")
            if not data:
                continue
            try:
                for occ in ical.occurrences(ical.parse(data), start, end, local):
                    e = ical.to_ha(occ)
                    e["uid"] = urljoin(cal["remote"], href)  # deleting needs the object's address
                    out.append(e)
            except Exception:  # noqa: BLE001 – one odd event must not hide the others
                _LOGGER.warning("Bildschema: could not read an event in %s", href, exc_info=True)
        out.sort(key=lambda e: e["start"].get("dateTime") or e["start"].get("date"))
        return out

    async def _d_create(self, acc, cal, event, start: dt.datetime, end: dt.datetime) -> None:
        uid = f"{uuid.uuid4()}@bildschema"
        text = ical.new_event(uid, event.get("summary", ""), start, end, self.p.time_zone, event.get("rrule"), event.get("description") or "")
        url = urljoin(cal["remote"].rstrip("/") + "/", f"{uid.split('@')[0]}.ics")
        r = await self._dav(acc, "PUT", url, text, headers={"Content-Type": "text/calendar; charset=utf-8", "If-None-Match": "*"})
        if r.status not in (200, 201, 204):
            raise error(self._t("Kalenderservern svarade {status}", status=r.status))

    async def _d_delete(self, acc, href: str, recurrence_id: str | None, future: bool) -> None:
        r = await self._dav(acc, "GET", href)
        if r.status == 404:
            return
        if r.status != 200:
            raise error(self._t("Kalenderservern svarade {status}", status=r.status))
        etag = r.headers.get("etag")
        match = {"If-Match": etag} if etag else {}
        if recurrence_id:
            cal = ical.parse(r.text)
            uid = next((e.value("UID") for e in cal.children if e.name == "VEVENT"), "")
            original = ical.parse_iso(recurrence_id)
            local = dtu.get_default_time_zone()
            keep = ical.end_before(cal, uid, original, local) if future else (ical.remove_occurrence(cal, uid, original, local) or True)
            if keep:
                w = await self._dav(acc, "PUT", href, cal.text(), headers={"Content-Type": "text/calendar; charset=utf-8", **match})
                if w.status not in (200, 201, 204):
                    raise error(self._t("Kalenderservern svarade {status}", status=w.status))
                return
        d = await self._dav(acc, "DELETE", href, headers=match)
        if d.status not in (200, 204, 404):
            raise error(self._t("Kalenderservern svarade {status}", status=d.status))


def _multistatus(body: bytes) -> list[tuple[str, ET.Element]]:
    """(href, prop) for each response's successful properties."""
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return []
    out = []
    for resp in root.findall(f"{DAV}response"):
        href = (resp.findtext(f"{DAV}href") or "").strip()
        merged = ET.Element(f"{DAV}prop")
        for ps in resp.findall(f"{DAV}propstat"):
            status = ps.findtext(f"{DAV}status") or ""
            if " 200" in status and (prop := ps.find(f"{DAV}prop")) is not None:
                merged.extend(list(prop))
        out.append((href, merged))
    return out


def _g_side(side: dict[str, Any]) -> dict[str, str]:
    return {"dateTime": side["dateTime"]} if side.get("dateTime") else {"date": side.get("date", "")}


def _g_error(r: Response) -> str:
    try:
        d = r.json() or {}
    except ValueError:
        return f"HTTP {r.status}"
    err = d.get("error")
    if isinstance(err, dict):
        return err.get("message") or f"HTTP {r.status}"
    return " – ".join(x for x in (err, d.get("error_description")) if x) or f"HTTP {r.status}"


# ---------------------------------------------------------------------- the panel's commands
def _hub(p) -> Calendars:
    return p.objects["calendars"]


@api.command("bildschema/calendars")
async def calendars_list(p, caller, msg):
    return _hub(p).export()


@api.command("bildschema/cal_states")
async def cal_states(p, caller, msg):
    return {"states": _hub(p).states()}


@api.command("bildschema/cal_events", {vol.Required("entity_id"): str, vol.Required("start"): str, vol.Required("end"): str})
async def cal_events(p, caller, msg):
    return {"events": await _hub(p).async_events(msg["entity_id"], _when(msg["start"]), _when(msg["end"]))}


@api.command("bildschema/cal_create", {vol.Required("entity_id"): str, vol.Required("event"): dict})
async def cal_create(p, caller, msg):
    await _hub(p).async_create(msg["entity_id"], msg["event"])
    return {"ok": True}


@api.command("bildschema/cal_delete", {vol.Required("entity_id"): str, vol.Required("uid"): str,
                                       vol.Optional("recurrence_id"): vol.Any(None, str), vol.Optional("recurrence_range"): vol.Any(None, str)})
async def cal_delete(p, caller, msg):
    await _hub(p).async_delete(msg["entity_id"], msg["uid"], msg.get("recurrence_id"), msg.get("recurrence_range"))
    return {"ok": True}


@api.command("bildschema/cal_google_start", {vol.Required("client_id"): str, vol.Required("client_secret"): str})
async def cal_google_start(p, caller, msg):
    return await _hub(p).async_google_start(msg["client_id"].strip(), msg["client_secret"].strip())


@api.command("bildschema/cal_google_poll", {vol.Required("flow"): str})
async def cal_google_poll(p, caller, msg):
    return {**_hub(p).google_status(msg["flow"]), **_hub(p).export()}


@api.command("bildschema/cal_caldav_add", {vol.Required("url"): str, vol.Required("username"): str, vol.Required("password"): str})
async def cal_caldav_add(p, caller, msg):
    return await _hub(p).async_caldav_add(msg["url"], msg["username"].strip(), msg["password"])


@api.command("bildschema/cal_toggle", {vol.Required("entity_id"): str, vol.Required("enabled"): bool})
async def cal_toggle(p, caller, msg):
    await _hub(p).async_toggle(msg["entity_id"], msg["enabled"])
    return _hub(p).export()


@api.command("bildschema/cal_account_remove", {vol.Required("account"): str})
async def cal_account_remove(p, caller, msg):
    await _hub(p).async_remove_account(msg["account"])
    return _hub(p).export()
