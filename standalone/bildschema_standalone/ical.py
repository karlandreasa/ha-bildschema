"""Just enough iCalendar (RFC 5545) for CalDAV: read events (with repeats, exceptions and moved occurrences),
write new ones, and change repeats when one occurrence – or it and the following – is deleted."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dateutil import rrule as du_rrule

UTC = dt.timezone.utc


# ---------------------------------------------------------------------- reading and writing text
@dataclass
class Prop:
    name: str
    params: dict[str, str]
    value: str

    def line(self) -> str:
        params = "".join(f";{k}={v}" for k, v in self.params.items())
        return f"{self.name}{params}:{self.value}"


@dataclass
class Component:
    name: str
    props: list[Prop] = field(default_factory=list)
    children: list[Component] = field(default_factory=list)

    def get(self, name: str) -> Prop | None:
        return next((p for p in self.props if p.name == name), None)

    def all(self, name: str) -> list[Prop]:
        return [p for p in self.props if p.name == name]

    def value(self, name: str, default: str = "") -> str:
        p = self.get(name)
        return p.value if p else default

    def set(self, name: str, value: str, params: dict[str, str] | None = None) -> None:
        self.props = [p for p in self.props if p.name != name] + [Prop(name, params or {}, value)]

    def lines(self) -> list[str]:
        out = [f"BEGIN:{self.name}"] + [p.line() for p in self.props]
        for child in self.children:
            out += child.lines()
        return out + [f"END:{self.name}"]

    def text(self) -> str:
        return "".join(_fold(line) + "\r\n" for line in self.lines())


def _fold(line: str) -> str:
    """Lines longer than 75 bytes are folded (continued on the next line after a space)."""
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode()) > (75 if not out else 74):
            out.append(cur)
            cur = ""
        cur += ch
    out.append(cur)
    return "\r\n ".join(out)


def _split_param(text: str) -> tuple[str, str]:
    k, _, v = text.partition("=")
    return k.upper(), v.strip('"')


def parse(text: str) -> Component:
    """The whole calendar object (VCALENDAR)."""
    lines = re.sub(r"\r?\n[ \t]", "", text.replace("\r\n", "\n")).split("\n")
    root = Component("ROOT")
    stack = [root]
    for raw in lines:
        if not raw.strip():
            continue
        # name;param=value;param="a:b":value – a colon inside quotes is not the separator
        head, value, quoted = "", None, False
        for i, ch in enumerate(raw):
            if ch == '"':
                quoted = not quoted
            elif ch == ":" and not quoted:
                head, value = raw[:i], raw[i + 1:]
                break
        if value is None:
            continue
        parts = re.findall(r'(?:[^;"]|"[^"]*")+', head)
        name = parts[0].upper() if parts else ""
        params = dict(_split_param(p) for p in parts[1:])
        if name == "BEGIN":
            comp = Component(value.strip().upper())
            stack[-1].children.append(comp)
            stack.append(comp)
        elif name == "END":
            if len(stack) > 1:
                stack.pop()
        else:
            stack[-1].props.append(Prop(name, params, value))
    cal = next((c for c in root.children if c.name == "VCALENDAR"), None)
    if cal is None:
        raise ValueError("no VCALENDAR")
    return cal


def unescape(value: str) -> str:
    return re.sub(r"\\([\\;,nN])", lambda m: "\n" if m.group(1) in "nN" else m.group(1), value)


def escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


# ---------------------------------------------------------------------- times
def _zone(tzid: str | None, local: dt.tzinfo) -> dt.tzinfo:
    if not tzid:
        return local
    try:
        return ZoneInfo(tzid.strip("/"))
    except (ZoneInfoNotFoundError, ValueError):
        return local  # e.g. Windows names: the computer's own zone is the best guess


def parse_time(prop: Prop, local: dt.tzinfo) -> dt.date | dt.datetime:
    """DTSTART and friends: a date (all day) or an aware date and time."""
    value = prop.value.strip()
    if prop.params.get("VALUE") == "DATE" or re.fullmatch(r"\d{8}", value):
        return dt.datetime.strptime(value[:8], "%Y%m%d").date()
    when = dt.datetime.strptime(value[:15], "%Y%m%dT%H%M%S")
    if value.endswith("Z"):
        return when.replace(tzinfo=UTC)
    return when.replace(tzinfo=_zone(prop.params.get("TZID"), local))


def _duration(text: str) -> dt.timedelta:
    m = re.fullmatch(r"([+-])?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", text.strip())
    if not m:
        return dt.timedelta(0)
    sign = -1 if m.group(1) == "-" else 1
    w, d, h, mi, s = (int(x or 0) for x in m.groups()[1:])
    return sign * dt.timedelta(weeks=w, days=d, hours=h, minutes=mi, seconds=s)


def format_time(when: dt.date | dt.datetime, like: Prop | None = None) -> tuple[str, dict[str, str]]:
    """A value written the same way as `like` (date, UTC or with TZID)."""
    if not isinstance(when, dt.datetime):
        return when.strftime("%Y%m%d"), {"VALUE": "DATE"}
    if like is not None and "TZID" in like.params:
        zone = _zone(like.params["TZID"], UTC)
        return when.astimezone(zone).strftime("%Y%m%dT%H%M%S"), {"TZID": like.params["TZID"]}
    return when.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ"), {}


def _key(when: dt.date | dt.datetime) -> str:
    """Comparable key of an occurrence's original start."""
    if isinstance(when, dt.datetime):
        return when.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    return when.strftime("%Y%m%d")


# ---------------------------------------------------------------------- occurrences
@dataclass
class Occurrence:
    uid: str
    summary: str
    description: str
    location: str
    start: dt.date | dt.datetime
    end: dt.date | dt.datetime
    recurrence_id: str | None  # original start (ISO) of a repeated event's occurrence
    rrule: str | None


def _until_fix(rule: str, start: dt.date | dt.datetime) -> str:
    """dateutil wants UNTIL in the same form as the start (with or without time zone)."""
    m = re.search(r"UNTIL=([0-9TZ]+)", rule)
    if not m:
        return rule
    value = m.group(1)
    if isinstance(start, dt.datetime):
        if len(value) == 8:
            value += "T235959Z"
        elif not value.endswith("Z"):
            value = dt.datetime.strptime(value[:15], "%Y%m%dT%H%M%S").replace(tzinfo=start.tzinfo).astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    else:
        value = value[:8]
    return rule.replace(m.group(0), "UNTIL=" + value)


def occurrences(cal: Component, start: dt.datetime, end: dt.datetime, local: dt.tzinfo) -> list[Occurrence]:
    """The events between start and end, repeats expanded."""
    events = [c for c in cal.children if c.name == "VEVENT"]
    masters = [e for e in events if not e.get("RECURRENCE-ID")]
    overrides: dict[tuple[str, str], Component] = {}
    for e in events:
        if (rid := e.get("RECURRENCE-ID")) is not None:
            overrides[(e.value("UID"), _key(parse_time(rid, local)))] = e
    out: list[Occurrence] = []

    def as_dt(value: dt.date | dt.datetime) -> dt.datetime:
        return value if isinstance(value, dt.datetime) else dt.datetime.combine(value, dt.time(), tzinfo=local)

    def add(e: Component, s: dt.date | dt.datetime, rid: str | None, rule: str | None) -> None:
        if e.value("STATUS").upper() == "CANCELLED":
            return
        dtstart = parse_time(e.get("DTSTART"), local)
        if (p := e.get("DTEND")) is not None:
            length = _length(dtstart, parse_time(p, local))
        elif (p := e.get("DURATION")) is not None:
            length = _duration(p.value)
        else:
            length = dt.timedelta(days=1) if not isinstance(dtstart, dt.datetime) else dt.timedelta(0)
        if e.get("RECURRENCE-ID") is not None:
            s = dtstart  # a moved occurrence keeps its own start
        e_end = (s + length) if isinstance(s, dt.datetime) else s + dt.timedelta(days=max(1, length.days))
        if as_dt(e_end) <= start or as_dt(s) >= end:
            return
        out.append(Occurrence(e.value("UID"), unescape(e.value("SUMMARY")), unescape(e.value("DESCRIPTION")),
                              unescape(e.value("LOCATION")), s, e_end, rid, rule))

    for e in masters:
        if e.get("DTSTART") is None:
            continue
        dtstart = parse_time(e.get("DTSTART"), local)
        rule = e.value("RRULE") or None
        uid = e.value("UID")
        if not rule and not e.all("RDATE"):
            add(e, dtstart, None, None)
            continue
        rs = du_rrule.rruleset()
        anchor = as_dt(dtstart)
        if rule:
            rs.rrule(du_rrule.rrulestr(_until_fix(rule, anchor), dtstart=anchor))
        for p in e.all("RDATE"):
            for v in p.value.split(","):
                rs.rdate(as_dt(parse_time(Prop("RDATE", p.params, v), local)))
        excluded = set()
        for p in e.all("EXDATE"):
            for v in p.value.split(","):
                excluded.add(_key(parse_time(Prop("EXDATE", p.params, v), local)))
        span = _length(dtstart, parse_time(e.get("DTEND"), local)) if e.get("DTEND") else dt.timedelta(days=1)
        for occ in rs.between(start - span - dt.timedelta(days=1), end, inc=True):
            original: dt.date | dt.datetime = occ if isinstance(dtstart, dt.datetime) else occ.date()
            key = _key(original)
            if key in excluded:
                continue
            rid = original.isoformat()
            if (ov := overrides.pop((uid, key), None)) is not None:
                add(ov, original, rid, rule)
            else:
                add(e, original, rid, rule)
    # Moved occurrences whose original time is outside the range, or without their master here.
    for (uid, key), ov in overrides.items():
        original = parse_time(ov.get("RECURRENCE-ID"), local)
        add(ov, original, original.isoformat(), None)
    return out


def _length(a: dt.date | dt.datetime, b: dt.date | dt.datetime) -> dt.timedelta:
    if isinstance(a, dt.datetime) and isinstance(b, dt.datetime):
        return b - a
    if not isinstance(a, dt.datetime) and not isinstance(b, dt.datetime):
        return b - a
    return dt.timedelta(days=1)


# ---------------------------------------------------------------------- changes
def new_event(uid: str, summary: str, start: dt.datetime, end: dt.datetime, zone: str, rrule: str | None,
              description: str = "") -> str:
    """A calendar object with one event, the times in the given zone (so repeats follow summer time)."""
    tz = ZoneInfo(zone)
    ev = Component("VEVENT", [
        Prop("UID", {}, uid),
        Prop("DTSTAMP", {}, dt.datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")),
        Prop("DTSTART", {"TZID": zone}, start.astimezone(tz).strftime("%Y%m%dT%H%M%S")),
        Prop("DTEND", {"TZID": zone}, end.astimezone(tz).strftime("%Y%m%dT%H%M%S")),
        Prop("SUMMARY", {}, escape(summary)),
    ])
    if description:
        ev.props.append(Prop("DESCRIPTION", {}, escape(description)))
    if rrule:
        ev.props.append(Prop("RRULE", {}, rrule.removeprefix("RRULE:")))
    cal = Component("VCALENDAR", [Prop("VERSION", {}, "2.0"), Prop("PRODID", {}, "-//SERVAND.se//Bildschema//SV")],
                    [vtimezone(zone, start.year), ev])
    return cal.text()


def vtimezone(zone: str, year: int) -> Component:
    """The zone's rules (standard and summer time) as VTIMEZONE, worked out from the year's changes."""
    tz = ZoneInfo(zone)
    changes: list[tuple[dt.datetime, dt.timedelta, dt.timedelta, str]] = []
    t = dt.datetime(year, 1, 1, tzinfo=UTC)
    prev = t.astimezone(tz).utcoffset()
    while t.year == year:
        nxt = t + dt.timedelta(hours=1)
        off = nxt.astimezone(tz).utcoffset()
        if off != prev:
            local = nxt.astimezone(tz).replace(tzinfo=None)
            changes.append((local, prev, off, nxt.astimezone(tz).tzname() or ""))
            prev = off
        t = nxt
    vt = Component("VTIMEZONE", [Prop("TZID", {}, zone)])

    def fmt(off: dt.timedelta) -> str:
        sec = int(off.total_seconds())
        sign = "-" if sec < 0 else "+"
        sec = abs(sec)
        return f"{sign}{sec // 3600:02d}{sec % 3600 // 60:02d}"

    if not changes:
        off = dt.datetime(year, 1, 1, tzinfo=tz).utcoffset()
        vt.children.append(Component("STANDARD", [Prop("DTSTART", {}, "19700101T000000"), Prop("TZOFFSETFROM", {}, fmt(off)),
                                                   Prop("TZOFFSETTO", {}, fmt(off)), Prop("TZNAME", {}, dt.datetime(year, 1, 1, tzinfo=tz).tzname() or "")]))
        return vt
    days = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
    for local, before, after, name in changes:
        nth = (local.day - 1) // 7 + 1
        last = (local + dt.timedelta(days=7)).month != local.month
        byday = f"{'-1' if last else nth}{days[local.weekday()]}"
        kind = "DAYLIGHT" if after > before else "STANDARD"
        # The change happens at this local time in the old offset.
        start = (local - (after - before)).strftime("%Y%m%dT%H%M%S") if after > before else (local + (before - after)).strftime("%Y%m%dT%H%M%S")
        vt.children.append(Component(kind, [Prop("DTSTART", {}, start), Prop("TZOFFSETFROM", {}, fmt(before)), Prop("TZOFFSETTO", {}, fmt(after)),
                                            Prop("RRULE", {}, f"FREQ=YEARLY;BYMONTH={local.month};BYDAY={byday}"), Prop("TZNAME", {}, name)]))
    return vt


def _master(cal: Component, uid: str) -> Component:
    m = next((e for e in cal.children if e.name == "VEVENT" and e.value("UID") == uid and not e.get("RECURRENCE-ID")), None)
    if m is None:
        raise ValueError("event not found")
    return m


def remove_occurrence(cal: Component, uid: str, original: dt.date | dt.datetime, local: dt.tzinfo) -> None:
    """One occurrence of a repeated event is deleted (EXDATE, and a moved version of it is removed)."""
    m = _master(cal, uid)
    value, params = format_time(original, m.get("DTSTART"))
    m.props.append(Prop("EXDATE", params, value))
    key = _key(original)
    cal.children = [c for c in cal.children if not (c.name == "VEVENT" and c.value("UID") == uid and c.get("RECURRENCE-ID")
                                                    and _key(parse_time(c.get("RECURRENCE-ID"), local)) == key)]


def end_before(cal: Component, uid: str, original: dt.date | dt.datetime, local: dt.tzinfo) -> bool:
    """The occurrence and all after it are deleted. False if that is the whole series (delete the object)."""
    m = _master(cal, uid)
    first = parse_time(m.get("DTSTART"), local)
    if _key(original) <= _key(first):
        return False
    rule = m.value("RRULE")
    parts = [p for p in rule.split(";") if p and not p.upper().startswith(("UNTIL=", "COUNT="))]
    if isinstance(original, dt.datetime):
        until = (original - dt.timedelta(seconds=1)).astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    else:
        until = (original - dt.timedelta(days=1)).strftime("%Y%m%d")
    m.set("RRULE", ";".join(parts + [f"UNTIL={until}"]))
    key = _key(original)
    cal.children = [c for c in cal.children if not (c.name == "VEVENT" and c.value("UID") == uid and c.get("RECURRENCE-ID")
                                                    and _key(parse_time(c.get("RECURRENCE-ID"), local)) >= key)]
    return True


def to_ha(o: Occurrence) -> dict[str, Any]:
    """An occurrence as Home Assistant's calendar API returns it (what the panel reads)."""
    def side(v: dt.date | dt.datetime) -> dict[str, str]:
        return {"dateTime": v.isoformat()} if isinstance(v, dt.datetime) else {"date": v.isoformat()}

    return {"summary": o.summary, "start": side(o.start), "end": side(o.end), "description": o.description or None,
            "location": o.location or None, "uid": o.uid, "recurrence_id": o.recurrence_id, "rrule": o.rrule}


def parse_iso(value: str) -> dt.date | dt.datetime:
    return dt.date.fromisoformat(value) if len(value) == 10 else dt.datetime.fromisoformat(value)

