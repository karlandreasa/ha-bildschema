"""Commands for a Raspberry Pi (or any Linux computer with Chromium) used as a screen over SSH, and
Wake-on-LAN – shared by Home Assistant and the standalone version."""

from __future__ import annotations

import re
import shlex
import socket

from .errors import error

# A separate Chromium profile; also how the kiosk browser is found again to close it.
# Written so the literal text "bildschema-chromium" never appears in the command itself,
# otherwise pkill would also match (and kill) the shell running the command.
PROFILE = '$HOME/.bildschema""-chromium'
SHELL_ENV = (
    'export DISPLAY="${DISPLAY:-:0}"; '
    'export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"; '
    'if [ -z "$WAYLAND_DISPLAY" ]; then for s in "$XDG_RUNTIME_DIR"/wayland-*; do case "$s" in *.lock) ;; *) [ -S "$s" ] && export WAYLAND_DISPLAY="$(basename "$s")";; esac; done; fi; '
)
CEC_ON = "(echo 'on 0' | cec-client -s -d 1 || cec-ctl --to 0 --image-view-on) >/dev/null 2>&1; "
CEC_OFF = "(echo 'standby 0' | cec-client -s -d 1 || cec-ctl --to 0 --standby) >/dev/null 2>&1; "
SCREEN_ON = (
    "(command -v wlr-randr >/dev/null && wlr-randr | grep -o '^[^ ]\\+' | while read o; do wlr-randr --output \"$o\" --on; done; "
    "xset dpms force on; xset s off; xset -dpms; vcgencmd display_power 1) >/dev/null 2>&1; "
)
SCREEN_OFF = (
    "(command -v wlr-randr >/dev/null && wlr-randr | grep -o '^[^ ]\\+' | while read o; do wlr-randr --output \"$o\" --off; done; "
    "xset dpms force off; vcgencmd display_power 0) >/dev/null 2>&1; "
)
CLOSE_BROWSER = "pkill -f -- '[b]ildschema[-]chromium' >/dev/null 2>&1; "


def _browser_cmd(url: str) -> str:
    flags = " ".join(
        [
            "--kiosk", "--noerrdialogs", "--disable-infobars", "--no-first-run", "--disable-session-crashed-bubble",
            "--disable-features=Translate", "--overscroll-history-navigation=0", "--password-store=basic",
            "--check-for-update-interval=31536000", "--autoplay-policy=no-user-gesture-required",
            f"--user-data-dir={PROFILE}",
        ]
    )
    return (
        'B="$(command -v chromium-browser || command -v chromium)"; '
        'if [ -z "$B" ]; then echo "chromium not found" >&2; exit 3; fi; '
        f"{CLOSE_BROWSER}sleep 1; "
        f'setsid nohup "$B" {flags} {shlex.quote(url)} >/dev/null 2>&1 < /dev/null & '
        "sleep 2; exit 0"
    )


def send_wol(mac: str) -> None:
    """Wake-on-LAN magic packet (broadcast)."""
    clean = re.sub(r"[^0-9A-Fa-f]", "", mac or "")
    if len(clean) != 12:
        raise error(f"Invalid MAC address: {mac}")
    packet = bytes.fromhex("FF" * 6 + clean * 16)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for port in (9, 7):
            sock.sendto(packet, ("255.255.255.255", port))
