"""Stand-ins for a CalDAV server (iCloud-like: discovery via principal and calendar home on another host) and
Google's OAuth device flow + Calendar API, as replacements for bildschema_standalone.calendars.Http.request."""
from __future__ import annotations

import json
import re
import uuid
from urllib.parse import parse_qs, urlparse, unquote

from bildschema_standalone.calendars import Response

DAVNS = 'xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"'


def _ms(*responses: str) -> bytes:
    return f'<?xml version="1.0"?><d:multistatus {DAVNS}>{"".join(responses)}</d:multistatus>'.encode()


def _resp(href: str, props: str) -> str:
    return f"<d:response><d:href>{href}</d:href><d:propstat><d:prop>{props}</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"


WEEKLY = """BEGIN:VCALENDAR\r
VERSION:2.0\r
BEGIN:VTIMEZONE\r
TZID:Europe/Stockholm\r
END:VTIMEZONE\r
BEGIN:VEVENT\r
UID:morgon-1\r
DTSTART;TZID=Europe/Stockholm:20261130T070000\r
DTEND;TZID=Europe/Stockholm:20261130T080000\r
RRULE:FREQ=WEEKLY;BYDAY=MO,WE\r
EXDATE;TZID=Europe/Stockholm:20261202T070000\r
SUMMARY:Morgon\\, skola\r
END:VEVENT\r
BEGIN:VEVENT\r
UID:morgon-1\r
RECURRENCE-ID;TZID=Europe/Stockholm:20261207T070000\r
DTSTART;TZID=Europe/Stockholm:20261207T073000\r
DTEND;TZID=Europe/Stockholm:20261207T083000\r
SUMMARY:Morgon (sen)\r
END:VEVENT\r
END:VCALENDAR\r
"""

ALLDAY = "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:lov\r\nDTSTART;VALUE=DATE:20261208\r\nDTEND;VALUE=DATE:20261210\r\nSUMMARY:Lov\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"


class FakeCalDav:
    """caldav.example.com: user anna / secret. Principal on caldav.example.com, calendars on p01.example.com."""

    def __init__(self) -> None:
        self.objects = {"https://p01.example.com/123/calendars/home/morgon.ics": [WEEKLY, '"e1"'],
                        "https://p01.example.com/123/calendars/home/lov.ics": [ALLDAY, '"e2"']}
        self.log: list[tuple[str, str]] = []

    async def request(self, method, url, *, headers=None, data=None, auth=None):
        self.log.append((method, url))
        headers = headers or {}
        if auth != ("anna", "secret"):
            return Response(401, {}, b"", url)
        u = urlparse(url)
        if method == "PROPFIND" and url.rstrip("/") == "https://caldav.example.com":
            return Response(207, {}, _ms(_resp("/", "<d:current-user-principal><d:href>/123/principal/</d:href></d:current-user-principal>")), url)
        if method == "PROPFIND" and u.path == "/123/principal/":
            return Response(207, {}, _ms(_resp("/123/principal/", "<c:calendar-home-set><d:href>https://p01.example.com/123/calendars/</d:href></c:calendar-home-set>")), url)
        if method == "PROPFIND" and url == "https://p01.example.com/123/calendars/":
            return Response(207, {}, _ms(
                _resp("/123/calendars/", "<d:resourcetype><d:collection/></d:resourcetype>"),
                _resp("/123/calendars/home/", "<d:resourcetype><d:collection/><c:calendar/></d:resourcetype><d:displayname>Hemma</d:displayname>"
                      "<c:supported-calendar-component-set><c:comp name=\"VEVENT\"/></c:supported-calendar-component-set>"
                      "<d:current-user-privilege-set><d:privilege><d:read/></d:privilege><d:privilege><d:write/></d:privilege></d:current-user-privilege-set>"),
                _resp("/123/calendars/tasks/", "<d:resourcetype><d:collection/><c:calendar/></d:resourcetype><d:displayname>Påminnelser</d:displayname>"
                      "<c:supported-calendar-component-set><c:comp name=\"VTODO\"/></c:supported-calendar-component-set>"),
                _resp("/123/calendars/bday/", "<d:resourcetype><d:collection/><c:calendar/></d:resourcetype><d:displayname>Födelsedagar</d:displayname>"
                      "<d:current-user-privilege-set><d:privilege><d:read/></d:privilege></d:current-user-privilege-set>")), url)
        if method == "REPORT":
            items = [_resp(unquote(urlparse(h).path), f"<d:getetag>{etag}</d:getetag><c:calendar-data>{body.replace('&', '&amp;').replace('<', '&lt;')}</c:calendar-data>")
                     for h, (body, etag) in self.objects.items() if h.startswith(url)]
            return Response(207, {}, _ms(*items), url)
        if method == "GET":
            if url not in self.objects:
                return Response(404, {}, b"", url)
            body, etag = self.objects[url]
            return Response(200, {"etag": etag}, body.encode(), url)
        if method == "PUT":
            text = data.decode() if isinstance(data, bytes) else data
            if headers.get("If-None-Match") == "*" and url in self.objects:
                return Response(412, {}, b"", url)
            if "If-Match" in headers and self.objects.get(url, [None, None])[1] != headers["If-Match"]:
                return Response(412, {}, b"", url)
            self.objects[url] = [text, f'"{uuid.uuid4().hex[:6]}"']
            return Response(201, {}, b"", url)
        if method == "DELETE":
            if "If-Match" in headers and self.objects.get(url, [None, None])[1] != headers["If-Match"]:
                return Response(412, {}, b"", url)
            self.objects.pop(url, None)
            return Response(204, {}, b"", url)
        return Response(404, {}, b"", url)


class FakeGoogle:
    """Device flow (approved after `approve()`), one primary calendar with a repeated and a single event."""

    def __init__(self) -> None:
        self.approved = False
        self.log: list[tuple[str, str, object]] = []
        self.events = {
            "single1": {"id": "single1", "summary": "Tandläkare", "start": {"dateTime": "2026-12-08T15:00:00+01:00"}, "end": {"dateTime": "2026-12-08T16:00:00+01:00"}},
            "rep": {"id": "rep", "summary": "Morgon", "start": {"dateTime": "2026-11-30T07:00:00+01:00"}, "end": {"dateTime": "2026-11-30T08:00:00+01:00"},
                    "recurrence": ["RRULE:FREQ=DAILY"]},
        }

    def approve(self) -> None:
        self.approved = True

    async def request(self, method, url, *, headers=None, data=None, auth=None):
        body = data.decode() if isinstance(data, bytes) else data
        self.log.append((method, url, body))
        if url.endswith("/device/code"):
            return Response(200, {}, json.dumps({"device_code": "dev1", "user_code": "ABCD-EFGH", "verification_url": "https://www.google.com/device",
                                                 "expires_in": 1800, "interval": 1}).encode(), url)
        if url.endswith("/token"):
            form = {k: v[0] for k, v in parse_qs(body).items()}
            if form.get("grant_type") == "refresh_token":
                return Response(200, {}, json.dumps({"access_token": "at2", "expires_in": 3600}).encode(), url)
            if not self.approved:
                return Response(428, {}, json.dumps({"error": "authorization_pending"}).encode(), url)
            return Response(200, {}, json.dumps({"access_token": "at1", "refresh_token": "rt1", "expires_in": 3600}).encode(), url)
        if (headers or {}).get("Authorization", "")[:7] != "Bearer ":
            return Response(401, {}, b"{}", url)
        path = urlparse(url).path.removeprefix("/calendar/v3")
        if path == "/users/me/calendarList":
            return Response(200, {}, json.dumps({"items": [{"id": "anna@gmail.com", "summary": "anna@gmail.com", "primary": True, "accessRole": "owner"},
                                                           {"id": "sv.swedish#holiday@group.v.calendar.google.com", "summary": "Helgdagar", "accessRole": "reader"}]}).encode(), url)
        m = re.match(r"^/calendars/([^/]+)/events(?:/([^/?]+))?$", path)
        if m:
            eid = unquote(m.group(2)) if m.group(2) else None
            if method == "GET" and not eid:
                items = [self.events["single1"]] + [
                    {"id": f"rep_2026120{d}T060000Z", "recurringEventId": "rep", "summary": "Morgon",
                     "start": {"dateTime": f"2026-12-0{d}T07:00:00+01:00"}, "end": {"dateTime": f"2026-12-0{d}T08:00:00+01:00"},
                     "originalStartTime": {"dateTime": f"2026-12-0{d}T07:00:00+01:00"}} for d in (7, 8, 9)]
                return Response(200, {}, json.dumps({"items": items}).encode(), url)
            if method == "GET":
                if eid in self.events:
                    return Response(200, {}, json.dumps(self.events[eid]).encode(), url)
                if eid.startswith("rep_"):
                    d = eid[10:12]
                    return Response(200, {}, json.dumps({"id": eid, "recurringEventId": "rep", "originalStartTime": {"dateTime": f"2026-12-{d}T07:00:00+01:00"}}).encode(), url)
                return Response(404, {}, b"{}", url)
            if method == "POST":
                ev = json.loads(body)
                ev["id"] = "new" + str(len(self.events))
                self.events[ev["id"]] = ev
                return Response(200, {}, json.dumps(ev).encode(), url)
            if method == "PATCH":
                self.events[eid].update(json.loads(body))
                return Response(200, {}, json.dumps(self.events[eid]).encode(), url)
            if method == "DELETE":
                self.events.pop(eid, None)
                return Response(204, {}, b"", url)
        return Response(404, {}, b"{}", url)
