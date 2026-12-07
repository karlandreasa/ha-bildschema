"""Finding devices in the home network, as Home Assistant does: mDNS (zeroconf) and SSDP.

  _googlecast._tcp        Chromecast, Google/Nest speakers, Google TV (cast)
  _sonos._tcp             Sonos
  _airplay._tcp/_raop._tcp AirPlay (HomePod, Apple TV, AirPlay speakers)
  _androidtvremote2._tcp  Android TV / Google TV (remote control)
  SSDP webOS second screen LG webOS TV
  SSDP Samsung remote     Samsung Tizen TV
"""

from __future__ import annotations

import asyncio
import logging
import re
import socket
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

_LOGGER = logging.getLogger(__name__)

MDNS_TYPES = {
    "_googlecast._tcp.local.": "cast",
    "_sonos._tcp.local.": "sonos",
    "_airplay._tcp.local.": "airplay",
    "_raop._tcp.local.": "raop",
    "_androidtvremote2._tcp.local.": "android",
}
SSDP_TARGETS = {
    "urn:lge-com:service:webos-second-screen:1": "webos",
    "urn:samsung.com:device:RemoteControlReceiver:1": "samsung",
}


@dataclass
class Found:
    platform: str           # webos, samsung, android, cast, sonos, airplay
    name: str
    host: str
    port: int | None = None
    uid: str = ""           # stable id from the device (UUID, MAC, serial …)
    model: str = ""
    txt: dict[str, str] = field(default_factory=dict)
    raop: dict[str, Any] = field(default_factory=dict)  # AirPlay: the _raop._tcp service (port, txt, name)

    @property
    def key(self) -> str:
        return f"{self.platform}:{self.uid or self.host}"

    def export(self) -> dict[str, Any]:
        return {"key": self.key, "platform": self.platform, "name": self.name, "host": self.host, "port": self.port,
                "model": self.model}


def _txt(props: dict[Any, Any]) -> dict[str, str]:
    out = {}
    for k, v in (props or {}).items():
        key = k.decode(errors="replace") if isinstance(k, bytes) else str(k)
        if v is None:
            out[key] = ""
        else:
            out[key] = v.decode(errors="replace") if isinstance(v, bytes) else str(v)
    return out


def from_mdns(kind: str, name: str, host: str, port: int | None, props: dict[Any, Any], server: str = "") -> Found | None:
    """A found mDNS service as a device (pure: tested without a network)."""
    txt = _txt(props)
    label = name.split("._", 1)[0]
    if kind == "cast":
        return Found("cast", txt.get("fn") or label, host, port or 8009, uid=txt.get("id", ""), model=txt.get("md", ""), txt=txt)
    if kind == "sonos":
        return Found("sonos", label, host, port, uid=label, txt=txt)
    if kind == "android":
        return Found("android", label, host, port or 6466, uid=txt.get("bt", "") or label, txt=txt)
    if kind == "airplay":
        return Found("airplay", label, host, port or 7000, uid=(txt.get("deviceid") or txt.get("pi") or label).lower(),
                     model=txt.get("model", ""), txt=txt)
    if kind == "raop":
        # "AABBCCDDEEFF@Name" – the AirPlay 1 service of the same device.
        mac, _, rname = label.partition("@")
        uid = ":".join(re.findall("..", mac.lower())) if re.fullmatch(r"[0-9A-Fa-f]{12}", mac) else label
        return Found("airplay", rname or label, host, None, uid=uid, model=txt.get("am", ""),
                     raop={"port": port or 5000, "name": name.removesuffix("._raop._tcp.local."), "txt": txt})
    return None


def merge_airplay(found: list[Found]) -> list[Found]:
    """An AirPlay device is announced twice (_airplay and _raop): one entry, with both."""
    out: dict[str, Found] = {}
    for f in found:
        if f.platform != "airplay":
            out[f.key] = f
            continue
        key = f"airplay:{f.uid}"
        if key in out:
            have = out[key]
            if f.raop:
                have.raop = f.raop
            if f.txt:
                have.txt, have.port, have.name, have.model = f.txt, f.port, f.name, f.model or have.model
        else:
            out[key] = f
    return list(out.values())


def parse_ssdp(data: bytes) -> dict[str, str]:
    headers = {}
    for line in data.decode(errors="replace").split("\r\n")[1:]:
        k, _, v = line.partition(":")
        if k:
            headers[k.strip().lower()] = v.strip()
    return headers


def from_ssdp(headers: dict[str, str], description: str | None) -> Found | None:
    st = headers.get("st") or headers.get("nt") or ""
    kind = SSDP_TARGETS.get(st)
    if not kind:
        return None
    host = urlparse(headers.get("location", "")).hostname or ""
    name, model, uid = "", "", headers.get("usn", "").split("::")[0].removeprefix("uuid:")
    if description:
        try:
            root = ET.fromstring(description)
            dev = next((e for e in root.iter() if e.tag.endswith("device")), None)
            if dev is not None:
                for child in dev:
                    tag = child.tag.rsplit("}", 1)[-1]
                    if tag == "friendlyName":
                        name = (child.text or "").strip()
                    elif tag == "modelName":
                        model = (child.text or "").strip()
                    elif tag == "UDN" and child.text:
                        uid = child.text.strip().removeprefix("uuid:")
        except ET.ParseError:
            pass
    default = "LG webOS TV" if kind == "webos" else "Samsung TV"
    return Found(kind, name or default, host, None, uid=uid or host, model=model)


async def _ssdp(seconds: float) -> list[tuple[dict[str, str], str | None]]:
    loop = asyncio.get_running_loop()
    replies: dict[str, dict[str, str]] = {}

    class Proto(asyncio.DatagramProtocol):
        def datagram_received(self, data, addr):  # noqa: ANN001
            h = parse_ssdp(data)
            if (h.get("st") or h.get("nt")) in SSDP_TARGETS and h.get("location"):
                replies[h.get("usn") or h["location"]] = h

    transport, _ = await loop.create_datagram_endpoint(Proto, local_addr=("0.0.0.0", 0), family=socket.AF_INET)
    try:
        for _ in range(2):
            for st in SSDP_TARGETS:
                msg = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\n"
                       f"MX: 2\r\nST: {st}\r\n\r\n").encode()
                transport.sendto(msg, ("239.255.255.250", 1900))
            await asyncio.sleep(seconds / 2)
    finally:
        transport.close()
    out = []
    import aiohttp  # noqa: PLC0415

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=4)) as session:
        for h in replies.values():
            desc = None
            try:
                async with session.get(h["location"]) as resp:
                    desc = await resp.text()
            except Exception:  # noqa: BLE001 – the name is a nicety
                pass
            out.append((h, desc))
    return out


async def _mdns(seconds: float) -> list[Found]:
    from zeroconf import IPVersion  # noqa: PLC0415
    from zeroconf.asyncio import AsyncServiceBrowser, AsyncServiceInfo, AsyncZeroconf  # noqa: PLC0415

    zc = AsyncZeroconf(ip_version=IPVersion.V4Only)
    names: set[tuple[str, str]] = set()

    def on_change(zeroconf, service_type, name, state_change):  # noqa: ANN001, ARG001
        names.add((service_type, name))

    browser = AsyncServiceBrowser(zc.zeroconf, list(MDNS_TYPES), handlers=[on_change])
    try:
        await asyncio.sleep(seconds)
        out = []
        for stype, name in names:
            info = AsyncServiceInfo(stype, name)
            if not await info.async_request(zc.zeroconf, 3000):
                continue
            addrs = info.parsed_addresses(IPVersion.V4Only)
            if not addrs:
                continue
            f = from_mdns(MDNS_TYPES[stype], name, addrs[0], info.port, info.properties, info.server or "")
            if f:
                out.append(f)
        return out
    finally:
        await browser.async_cancel()
        await zc.async_close()


async def async_discover(seconds: float = 5.0) -> list[Found]:
    """Everything found within a few seconds (errors in one method don't stop the other)."""
    mdns, ssdp = await asyncio.gather(_mdns(seconds), _ssdp(seconds), return_exceptions=True)
    found: list[Found] = []
    if isinstance(mdns, BaseException):
        _LOGGER.warning("Bildschema: mDNS search failed: %s", mdns)
    else:
        found += mdns
    if isinstance(ssdp, BaseException):
        _LOGGER.warning("Bildschema: SSDP search failed: %s", ssdp)
    else:
        found += [f for h, d in ssdp if (f := from_ssdp(h, d))]
    found = merge_airplay(found)
    # Sonos also announces AirPlay; Google TV both cast and Android TV remote: keep both, they do different things.
    return sorted(found, key=lambda f: (f.platform, f.name.lower()))
