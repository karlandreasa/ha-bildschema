"""Remote access with Tailscale (Settings → The computer → Remote access): installed from Tailscale's own
package source by the root helper, which also makes the service's user Tailscale's "operator" – so connecting,
logging in and disconnecting need no root. Nothing is opened to the internet (no Funnel, no Serve)."""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
from typing import Any

from bildschema_core import api
from bildschema_core.errors import error
from bildschema_core.i18n import tr

from .system import _helper

_LOGGER = logging.getLogger(__name__)
_JOB: dict[str, Any] = {"running": False, "error": None}


async def _ts(*args: str, timeout: float = 20) -> tuple[int, str]:
    exe = shutil.which("tailscale")
    if not exe:
        return 127, ""
    proc = await asyncio.create_subprocess_exec(exe, *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
    except TimeoutError:
        proc.kill()
        return 124, ""
    return proc.returncode or 0, out.decode(errors="replace")


async def status(p) -> dict[str, Any]:
    if not shutil.which("tailscale"):
        return {"installed": False, "installing": _JOB["running"], "error": _JOB["error"]}
    code, out = await _ts("status", "--json")
    try:
        data = json.loads(out)
    except ValueError:
        return {"installed": True, "state": "Unknown", "error": out.strip()[-300:] or None}
    me = data.get("Self") or {}
    ips = data.get("TailscaleIPs") or me.get("TailscaleIPs") or []
    port = (p.objects["manager"].settings.get("port") if p.objects.get("manager") else None) or 8124
    ip4 = next((i for i in ips if "." in i), ips[0] if ips else None)
    dns = (me.get("DNSName") or "").rstrip(".")
    return {"installed": True, "state": data.get("BackendState"), "auth_url": data.get("AuthURL") or None,
            "name": me.get("HostName"), "dns": dns or None, "ips": ips,
            "address": f"http://{dns or ip4}:{port}/" if (dns or ip4) and data.get("BackendState") == "Running" else None,
            "error": None}


async def _install(p) -> None:
    _JOB.update(running=True, error=None)
    try:
        await _helper(p, "tailscale-install", timeout=900)
    except Exception as err:  # noqa: BLE001 – shown in the panel
        _JOB["error"] = str(err)
    finally:
        _JOB["running"] = False


@api.command("bildschema/ts_status")
async def ts_status(p, caller, msg):
    return await status(p)


@api.command("bildschema/ts_install")
async def ts_install(p, caller, msg):
    if not _JOB["running"] and not shutil.which("tailscale"):
        p.create_task(_install(p))
        await asyncio.sleep(0.2)
    return await status(p)


@api.command("bildschema/ts_up")
async def ts_up(p, caller, msg):
    """Connect; if not logged in, Tailscale gives a link to log in with (shown with a QR code)."""
    if not shutil.which("tailscale"):
        raise error(tr(p.language, "Tailscale är inte installerat"))
    # --timeout: come back at once; Tailscale keeps waiting for the login in the background.
    code, out = await _ts("up", "--timeout=3s", timeout=15)
    st = await status(p)
    if code not in (0, 1) and not st.get("auth_url") and st.get("state") != "Running":
        raise error(tr(p.language, "Tailscale svarade: {err}", err=out.strip()[-300:] or code))
    for _ in range(10):
        if st.get("auth_url") or st.get("state") == "Running":
            break
        await asyncio.sleep(0.5)
        st = await status(p)
    return st


@api.command("bildschema/ts_down")
async def ts_down(p, caller, msg):
    code, out = await _ts("down")
    if code:
        raise error(tr(p.language, "Tailscale svarade: {err}", err=out.strip()[-300:] or code))
    return await status(p)
