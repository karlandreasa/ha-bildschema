"""HTTPS for embedding (e.g. in DAKboard) without exposing anything to the internet.

A free DuckDNS name points at Home Assistant's *local* address, and the official DuckDNS app
fetches a Let's Encrypt certificate for it with a DNS check (no open ports). Bildschema sets
all of it up from the panel and keeps the address up to date if HA's local address changes.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import timedelta
import ipaddress
import logging
import re
import time
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval

from .const import DEFAULT_HTTPS_PORT, DUCKDNS_SLUG, TLS_CERT, TLS_KEY
from .i18n import tr
from .manager import BildschemaManager
from .server import DisplayServer, cert_info

_LOGGER = logging.getLogger(__name__)

DUCKDNS_API = "https://www.duckdns.org/update"
CERT_WAIT_SECONDS = 15 * 60
SYNC_INTERVAL = timedelta(minutes=10)
SUB_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
TOKEN_RE = re.compile(r"^[0-9a-fA-F-]{20,64}$")

STEPS = ["check", "point", "install", "configure", "start", "cert", "https"]


def normalize_domain(name: str) -> str:
    """'andreas', 'andreas.duckdns.org' or 'https://andreas.duckdns.org/' -> 'andreas.duckdns.org'."""
    name = (name or "").strip().lower()
    name = re.sub(r"^[a-z]+://", "", name).split("/")[0].split(":")[0]
    if name.endswith(".duckdns.org"):
        name = name[: -len(".duckdns.org")]
    if not SUB_RE.match(name):
        raise ValueError(name)
    return f"{name}.duckdns.org"


class TlsHelper:
    def __init__(self, hass: HomeAssistant, manager: BildschemaManager, server: DisplayServer) -> None:
        self.hass = hass
        self.manager = manager
        self.server = server
        self.job: dict[str, Any] | None = None
        self._task: asyncio.Task | None = None
        self._unsub: Callable[[], None] | None = None
        self._addons = None

    # ------------------------------------------------------------------ helpers
    @property
    def supervisor(self) -> bool:
        return "hassio" in self.hass.config.components

    def _manager(self):
        if self._addons is None:
            from homeassistant.components.hassio import AddonManager  # noqa: PLC0415 - only on HA OS/Supervised

            self._addons = AddonManager(self.hass, _LOGGER, "Duck DNS", DUCKDNS_SLUG)
        return self._addons

    async def _local_ip(self) -> str | None:
        try:
            from homeassistant.components.network import async_get_source_ip  # noqa: PLC0415

            ip = await async_get_source_ip(self.hass)
        except Exception:  # noqa: BLE001
            return None
        try:
            return ip if ipaddress.ip_address(ip).version == 4 else None
        except ValueError:
            return None

    async def _duckdns(self, domain: str, token: str, **params: str) -> str:
        session = async_get_clientsession(self.hass)
        query = {"domains": domain.split(".")[0], "token": token, **params}
        try:
            async with session.get(DUCKDNS_API, params=query, timeout=aiohttp.ClientTimeout(total=20)) as resp:
                text = (await resp.text()).strip()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise HomeAssistantError(tr(self.hass, "DuckDNS svarar inte ({err}). Försök igen om en stund.", err=err)) from err
        if not text.startswith("OK"):
            raise HomeAssistantError(tr(self.hass, "DuckDNS godkände inte namnet och token. Kontrollera att namnet finns under \"domains\" på duckdns.org och att token är rätt kopierad."))
        return text

    async def _resolve(self, domain: str) -> list[str]:
        try:
            infos = await self.hass.loop.getaddrinfo(domain, None)
        except OSError:
            return []
        return sorted({i[4][0] for i in infos})

    # ------------------------------------------------------------------ status
    async def async_status(self) -> dict[str, Any]:
        s = self.manager.settings
        domain = s.get("tls_domain")
        out: dict[str, Any] = {
            "supervisor": self.supervisor,
            "domain": domain,
            "managed": bool(s.get("tls_managed")),
            "local_ip": await self._local_ip(),
            "job": self.job,
            "https": dict(self.manager.server_status.get("https") or {}),
            "https_port": s.get("https_port", DEFAULT_HTTPS_PORT),
            "https_on": bool(s.get("https")),
        }
        if self.supervisor:
            try:
                info = await self._manager().async_get_addon_info()
                opts = info.options or {}
                le = opts.get("lets_encrypt") or {}
                out["addon"] = {
                    "state": info.state.value,
                    "version": info.version,
                    "domains": [d for d in (opts.get("domains") or []) if d],
                    "ipv4": opts.get("ipv4"),
                    "accept_terms": bool(le.get("accept_terms")),
                    "certfile": le.get("certfile"),
                    "has_token": bool(opts.get("token")),
                }
            except Exception as err:  # noqa: BLE001
                out["addon"] = {"state": "error", "error": str(err)}
        cert = s.get("cert_file") or TLS_CERT
        try:
            out["cert"] = await self.hass.async_add_executor_job(cert_info, cert)
            out["cert"]["file"] = cert
        except FileNotFoundError:
            out["cert"] = {"file": cert, "missing": True}
        except Exception as err:  # noqa: BLE001
            out["cert"] = {"file": cert, "error": str(err)}
        if domain:
            out["resolves_to"] = await self._resolve(domain)
        return out

    # ------------------------------------------------------------------ set up
    def async_start_setup(self, name: str, token: str, replace: bool) -> None:
        if self._task and not self._task.done():
            raise HomeAssistantError(tr(self.hass, "Inställningen pågår redan."))
        if not self.supervisor:
            raise HomeAssistantError(tr(self.hass, "Den automatiska inställningen kräver Home Assistant OS (eller Supervised), där appar finns."))
        try:
            domain = normalize_domain(name)
        except ValueError as err:
            raise HomeAssistantError(tr(self.hass, "Namnet får bara innehålla a–z, 0–9 och bindestreck.")) from err
        token = token.strip()
        if not TOKEN_RE.match(token):
            raise HomeAssistantError(tr(self.hass, "Det där ser inte ut som en DuckDNS-token. Kopiera raden \"token\" överst på duckdns.org."))
        self.job = {"domain": domain, "running": True, "error": None, "started": time.time(), "steps": {k: "pending" for k in STEPS}, "detail": {}}
        self._task = self.hass.async_create_background_task(self._async_setup(domain, token, replace), "bildschema_tls_setup")

    def _step(self, step: str, state: str, detail: str | None = None) -> None:
        if self.job:
            self.job["steps"][step] = state
            if detail is not None:
                self.job["detail"][step] = detail

    async def _async_setup(self, domain: str, token: str, replace: bool) -> None:
        step = "check"
        try:
            addons = self._manager()
            from homeassistant.components.hassio import AddonState  # noqa: PLC0415

            # 1. Is the name ours, and is HA's local address known?
            self._step(step, "run")
            ip = await self._local_ip()
            if not ip:
                raise HomeAssistantError(tr(self.hass, "Hittar inte Home Assistants lokala adress (Inställningar → System → Nätverk)."))
            info = await addons.async_get_addon_info()
            current = [d for d in (info.options or {}).get("domains") or [] if d]
            if info.state != AddonState.NOT_INSTALLED and current and set(current) != {domain} and not replace:
                raise HomeAssistantError(
                    tr(self.hass, "DuckDNS-appen används redan för {names}. Kryssa i \"Ersätt\" om Bildschema får ta över den.", names=", ".join(current))
                )
            await self._duckdns(domain, token, ip=ip)  # checks name + token (and never points the name at the internet address)
            self._step(step, "ok")

            # 2. Point the name at HA's local address (and remove any IPv6 address, which would lead elsewhere).
            step = "point"
            self._step(step, "run")
            await self._duckdns(domain, token, clear="true")
            await self._duckdns(domain, token, ip=ip)
            self._step(step, "ok", f"{domain} → {ip}")

            # 3. Install the DuckDNS app.
            step = "install"
            self._step(step, "run")
            if info.state == AddonState.NOT_INSTALLED:
                if not info.available:
                    raise HomeAssistantError(tr(self.hass, "DuckDNS-appen finns inte att installera på den här datorn."))
                await addons.async_install_addon()
                self._step(step, "ok")
            else:
                self._step(step, "ok", tr(self.hass, "Fanns redan"))

            # 4. Configure it: our name, HA's local address, a certificate in files of our own.
            step = "configure"
            self._step(step, "run")
            await addons.async_set_addon_options(
                {
                    "domains": [domain],
                    "token": token,
                    "aliases": [],
                    "lets_encrypt": {"accept_terms": True, "algo": "rsa", "certfile": TLS_CERT.split("/")[-1], "keyfile": TLS_KEY.split("/")[-1]},
                    "seconds": 300,
                    "ipv4": ip,
                }
            )
            self._step(step, "ok")

            # 5. (Re)start it.
            step = "start"
            self._step(step, "run")
            info = await addons.async_get_addon_info()
            if info.state == AddonState.RUNNING:
                await addons.async_restart_addon()
            else:
                await addons.async_start_addon()
            self._step(step, "ok")

            # 6. Wait for Let's Encrypt (usually 1–3 minutes).
            step = "cert"
            self._step(step, "run")
            deadline = time.monotonic() + CERT_WAIT_SECONDS
            while True:
                try:
                    cert = await self.hass.async_add_executor_job(cert_info, TLS_CERT)
                    if domain in cert["names"] and await self.hass.async_add_executor_job(_exists, TLS_KEY):
                        break
                except Exception:  # noqa: BLE001 - not there yet
                    pass
                if time.monotonic() > deadline:
                    raise HomeAssistantError(
                        tr(self.hass, "Inget certifikat ännu. Titta i DuckDNS-appens logg. Bildschema fortsätter vänta och startar HTTPS så fort certifikatet finns.")
                    )
                await asyncio.sleep(5)
            self._step(step, "ok", tr(self.hass, "Gäller till {date}", date=cert["not_after"][:10]))

            # 7. Serve HTTPS with it.
            step = "https"
            self._step(step, "run")
            await self._async_enable(domain)
            tls = self.manager.server_status.get("https") or {}
            if not tls.get("running"):
                raise HomeAssistantError(tls.get("error") or tr(self.hass, "HTTPS startade inte."))
            self._step(step, "ok")
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Bildschema: HTTPS setup stopped at %s: %s", step, err)
            self._step(step, "err", str(err))
            if self.job:
                self.job["error"] = str(err)
            if step == "cert":
                # Turn HTTPS on anyway: the server starts it when the certificate shows up.
                await self._async_enable(domain)
        finally:
            if self.job:
                self.job["running"] = False

    async def _async_enable(self, domain: str) -> None:
        s = self.manager.settings
        s.update(https=True, cert_file=TLS_CERT, key_file=TLS_KEY, tls_domain=domain, tls_managed=True)
        s.setdefault("https_port", DEFAULT_HTTPS_PORT)
        if s.get("http", True) and int(s["https_port"]) == int(s["port"]):
            s["https_port"] = DEFAULT_HTTPS_PORT if int(s["port"]) != DEFAULT_HTTPS_PORT else DEFAULT_HTTPS_PORT + 1
        await self.manager.async_save()
        await self.server.async_apply()

    # ------------------------------------------------------------------ keep it working
    def start(self) -> None:
        self._unsub = async_track_time_interval(self.hass, self._async_sync, SYNC_INTERVAL)

    def stop(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None
        if self._task and not self._task.done():
            self._task.cancel()

    async def _async_sync(self, _now=None) -> None:
        """If HA's local address changes, point the DuckDNS app (and so the name) at the new one."""
        s = self.manager.settings
        if not (s.get("tls_managed") and self.supervisor) or (self._task and not self._task.done()):
            return
        try:
            ip = await self._local_ip()
            info = await self._manager().async_get_addon_info()
            opts = dict(info.options or {})
            if not ip or info.state.value == "not_installed" or not opts.get("ipv4") or opts["ipv4"] == ip:
                return
            if s.get("tls_domain") not in (opts.get("domains") or []):
                return  # someone else has taken over the app
            _LOGGER.info("Bildschema: Home Assistant's local address changed to %s, updating DuckDNS", ip)
            opts["ipv4"] = ip
            await self._manager().async_set_addon_options(opts)
            if info.state.value == "running":
                await self._manager().async_restart_addon()
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Bildschema: DuckDNS address check failed: %s", err)


def _exists(path: str) -> bool:
    import os  # noqa: PLC0415

    return os.path.isfile(path)
