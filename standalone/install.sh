#!/bin/bash
# Bildschema without Home Assistant – installation and update.
#   Install:  curl -fsSL https://raw.githubusercontent.com/karlandreasa/ha-bildschema/main/standalone/install.sh | sudo bash
#   Update:   sudo bildschema update   (only Bildschema)
# For Raspberry Pi OS Lite 64-bit (Trixie) and Debian 13 – can be the first thing run after the first boot:
# the first installation waits for the clock and for apt, updates the whole system, picks the local time zone
# (if it is still the default) and restarts the computer at the end if the update needs it.
# Program in /opt/bildschema, data in /var/lib/bildschema, the service runs as the user "bildschema" (not root).
# Nothing is opened to the internet.
# SERVAND.se
set -euo pipefail

REPO="karlandreasa/ha-bildschema"
APP=/opt/bildschema/app
VENV=/opt/bildschema/venv
BIN=/opt/bildschema/bin
DATA=/var/lib/bildschema
# Music Assistant's AirPlay program (GPL-3.0, https://github.com/music-assistant/airplay-cli): built by them for
# 64-bit Linux on ARM (Raspberry Pi 3 and newer) and x86-64; the files are checked against these sums.
AIRPLAY_VERSION="v0.5.9"
AIRPLAY_SHA_aarch64="37fcc7dc59e4878f465afd2520923baefeb2c9b761c29f4d7fe5b2815bb3b354"
AIRPLAY_SHA_x86_64="affa85c5b3edff370f7c08f921d6a3095444acbc10579a3d12713e3b1ebe0425"
UPDATE=0
[ "${1:-}" = "--update" ] && UPDATE=1
# --image: builds Bildschema OS (in pi-gen's chroot): no questions, nothing started, the first administrator is made
# on the web page (or through code.txt on the boot partition), port 80 too, the time zone at the first start.
IMAGE=0
[ "${1:-}" = "--image" ] && IMAGE=1
# BILDSCHEMA_SOURCE=<folder with the repository> installs from there instead of GitHub (for testing).
SOURCE="${BILDSCHEMA_SOURCE:-}"

case "${LC_ALL:-${LANG:-}}" in sv*) SV=1 ;; *) SV=0 ;; esac
say() { if [ $SV = 1 ]; then echo "$1"; else echo "$2"; fi; }
die() { say "Fel: $1" "Error: $2" >&2; exit 1; }

[ "$(id -u)" = 0 ] || die "kör med sudo." "run with sudo."
command -v apt-get >/dev/null || die "det här skriptet är för Raspberry Pi OS och Debian." "this script is for Raspberry Pi OS and Debian."

LOG=/var/log/bildschema-install.log
: > "$LOG"
export DEBIAN_FRONTEND=noninteractive
# Waits for apt if the system is already updating itself (common just after the first boot).
APT=(apt-get -y -q -o DPkg::Lock::Timeout=900 -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold)
# Says so if another installation is running (apt then waits for it, up to 15 minutes).
apt_wait_note() {
  if pgrep -x 'apt|apt-get|dpkg|unattended-upgr|packagekitd' >/dev/null 2>&1; then
    say "   Väntar på att systemet blir klart med en annan installation …" "   Waiting for the system to finish another installation …"
  fi
}
# Runs apt with one line that is updated: how far it has come and which package (everything else goes to $LOG).
apt_progress() {
  local rc=0 line kind pkg pct text
  apt_wait_note
  while IFS= read -r line; do
    kind=${line%%:*}
    case "$kind" in
      pmstatus|dlstatus)
        IFS=: read -r _ pkg pct text <<<"$line"
        pct=${pct%%.*}
        if [ "$kind" = dlstatus ]; then text=$(say "hämtar" "downloading"); fi
        [ -t 1 ] && printf '\r\033[K   %3s %%  %s' "$pct" "${text:0:70}"
        ;;
      __rc) rc=${line#__rc:} ;;
    esac
  done < <({ r=0; "${APT[@]}" -o APT::Status-Fd=3 "$@" 3>&1 1>>"$LOG" 2>&1 || r=$?; echo "__rc:$r"; })
  [ -t 1 ] && printf '\r\033[K'
  return "$rc"
}
apt_run() {
  apt_progress "$@" || { tail -n 15 "$LOG" >&2; die "apt misslyckades (se $LOG)." "apt failed (see $LOG)."; }
}
apt_update() {
  for _ in $(seq 1 30); do
    apt_progress update && return 0
    sleep 10
  done
  tail -n 15 "$LOG" >&2
  die "paketlistorna kunde inte hämtas – finns det nätverk? (se $LOG)" "the package lists could not be fetched – is there a network? (see $LOG)"
}
has_users() {
  python3 - "$DATA/.storage/bildschema.users" <<'PY' 2>/dev/null
import json, sys
sys.exit(0 if json.load(open(sys.argv[1]))["data"]["users"] else 1)
PY
}
# What decides whether a restart is needed after the update.
boot_packages() {
  dpkg-query -W -f '${Package} ${Version}\n' 'linux-image*' 'raspi-firmware' 'raspberrypi-kernel' 'libc6' 'systemd' 2>/dev/null || true
}

# The first administrator is asked for at once, so the rest can run without anyone watching.
ADMIN_USER=""
if [ $IMAGE = 0 ] && ! has_users; then
  [ -r /dev/tty ] || die "ingen terminal att fråga i – kör skriptet i en terminal." "no terminal to ask in – run the script in a terminal."
  say "== Skapa administratören (loggar in på Bildschemas webbsida)" "== Create the administrator (logs in on Bildschema's web page)"
  while true; do
    read -r -p "$(say "Användarnamn: " "User name: ")" ADMIN_USER </dev/tty
    read -r -s -p "$(say "Lösenord (minst 4 tecken): " "Password (at least 4 characters): ")" ADMIN_PASS </dev/tty; echo
    read -r -s -p "$(say "Lösenord igen: " "Password again: ")" ADMIN_PASS2 </dev/tty; echo
    if [ -z "$ADMIN_USER" ] || [ "${#ADMIN_PASS}" -lt 4 ]; then say "Ange ett användarnamn och minst 4 tecken." "Give a user name and at least 4 characters."; continue; fi
    if [ "$ADMIN_PASS" != "$ADMIN_PASS2" ]; then say "Lösenorden är olika, försök igen." "The passwords differ, try again."; continue; fi
    break
  done
  unset ADMIN_PASS2
fi

REBOOT=0
if [ $UPDATE = 0 ] && [ $IMAGE = 0 ]; then
  # A Raspberry Pi has no clock of its own: apt refuses packages while the time is wrong.
  if command -v timedatectl >/dev/null && [ "$(timedatectl show -p NTP --value 2>/dev/null)" = yes ] \
     && [ "$(timedatectl show -p NTPSynchronized --value 2>/dev/null)" != yes ]; then
    say "== Väntar på att klockan ställs …" "== Waiting for the clock to be set …"
    for _ in $(seq 1 90); do
      [ "$(timedatectl show -p NTPSynchronized --value 2>/dev/null)" = yes ] && break
      sleep 2
    done
  fi
  say "== Uppdaterar hela systemet (kan ta en stund) …" "== Updating the whole system (may take a while) …"
  apt_update
  BEFORE=$(boot_packages)
  apt_run full-upgrade
  if [ "$BEFORE" != "$(boot_packages)" ] || [ -f /run/reboot-required ]; then REBOOT=1; fi
fi

say "== Bildschema: installerar paket …" "== Bildschema: installing packages …"
[ $UPDATE = 1 ] || [ $IMAGE = 1 ] && apt_update
apt_run install python3 python3-venv python3-aiohttp python3-voluptuous python3-cryptography python3-dateutil python3-pil ffmpeg qrencode \
  curl ca-certificates sudo tzdata console-setup libcap2-bin \
  cage cog wlr-randr cec-utils v4l-utils
[ $IMAGE = 1 ] && apt_run install unattended-upgrades

say "== Hämtar Bildschema …" "== Downloading Bildschema …"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
if [ -n "$SOURCE" ]; then
  cp -r "$SOURCE" "$TMP/src"
else
  curl -fsSL "https://codeload.github.com/$REPO/tar.gz/refs/heads/main" | tar xz -C "$TMP"
  mv "$TMP"/ha-bildschema-* "$TMP/src"
fi
[ -f "$TMP/src/core/bildschema_core/const.py" ] && [ -d "$TMP/src/standalone/bildschema_standalone" ] \
  || die "nedladdningen saknar filer." "the download is missing files."

mkdir -p /opt/bildschema
rm -rf "$APP.new"
mkdir -p "$APP.new/core" "$APP.new/standalone"
cp -r "$TMP/src/core/bildschema_core" "$APP.new/core/"
cp -r "$TMP/src/standalone/bildschema_standalone" "$APP.new/standalone/"
find "$APP.new" -name __pycache__ -prune -exec rm -rf {} +
python3 -m compileall -q "$APP.new" >/dev/null || true
# Python libraries for TVs and speakers, in a separate environment that also sees Debian's packages.
say "== Installerar Python-bibliotek för tv och högtalare (kan ta en stund) …" "== Installing Python libraries for TVs and speakers (may take a while) …"
[ -x "$VENV/bin/python" ] || python3 -m venv --system-site-packages "$VENV" >>"$LOG" 2>&1 || die "Python-miljön kunde inte skapas (se $LOG)." "the Python environment could not be made (see $LOG)."
"$VENV/bin/pip" install -q --disable-pip-version-check --upgrade -r "$TMP/src/standalone/requirements.txt" >>"$LOG" 2>&1 \
  || { tail -n 15 "$LOG" >&2; die "Python-biblioteken kunde inte installeras (se $LOG)." "the Python libraries could not be installed (see $LOG)."; }

# AirPlay (1 and 2): Music Assistant's cliairplay, for this processor.
mkdir -p "$BIN"
ARCH=$(uname -m)
case "$ARCH" in aarch64|arm64) ARCH=aarch64 ;; x86_64|amd64) ARCH=x86_64 ;; *) ARCH="" ;; esac
if [ -n "$ARCH" ]; then
  WANT_SHA="AIRPLAY_SHA_$ARCH"; WANT_SHA="${!WANT_SHA}"
  if [ ! -x "$BIN/cliairplay" ] || [ "$(sha256sum "$BIN/cliairplay" | cut -d' ' -f1)" != "$WANT_SHA" ]; then
    say "== Hämtar AirPlay-programmet …" "== Downloading the AirPlay program …"
    if curl -fsSL -o "$TMP/cliairplay" "https://github.com/music-assistant/airplay-cli/releases/download/$AIRPLAY_VERSION/cliairplay-linux-$ARCH" \
       && [ "$(sha256sum "$TMP/cliairplay" | cut -d' ' -f1)" = "$WANT_SHA" ]; then
      install -m 0755 -o root -g root "$TMP/cliairplay" "$BIN/cliairplay"
    else
      say "   AirPlay-programmet kunde inte hämtas – AirPlay fungerar inte förrän nästa uppdatering." "   The AirPlay program could not be downloaded – AirPlay won't work until the next update."
    fi
  fi
  # AirPlay 2 timing (PTP) uses the ports 319/320: only that right, not root.
  [ -x "$BIN/cliairplay" ] && setcap cap_net_bind_service=+ep "$BIN/cliairplay" 2>>"$LOG" || true
else
  say "   AirPlay kräver 64-bitars system (ARM eller x86-64)." "   AirPlay needs a 64-bit system (ARM or x86-64)."
fi

install -m 0755 -o root -g root "$TMP/src/standalone/bildschema-system" /usr/local/sbin/bildschema-system
install -m 0755 -o root -g root "$TMP/src/standalone/bildschema" /usr/local/bin/bildschema
install -m 0644 -o root -g root "$TMP/src/standalone/bildschema.service" /etc/systemd/system/bildschema.service
# The computer's own screen (HDMI): on by default the first time, unless the computer has a desktop of its own or no graphics.
KIOSK_NEW=0; [ -f /etc/systemd/system/bildschema-kiosk.service ] || KIOSK_NEW=1
install -m 0755 -o root -g root "$TMP/src/standalone/bildschema-kiosk" /usr/local/bin/bildschema-kiosk
install -m 0644 -o root -g root "$TMP/src/standalone/bildschema-kiosk.service" /etc/systemd/system/bildschema-kiosk.service
install -m 0644 -o root -g root "$TMP/src/standalone/bildschema-kiosk.pam" /etc/pam.d/bildschema-kiosk
# No mouse pointer on the local screen: an invisible cursor theme for cage and cog (both draw the theme's pointer).
python3 - <<'PY'
import os, struct
d = "/usr/local/share/bildschema/cursors/bildschema-blank/cursors"
os.makedirs(d, exist_ok=True)
# Xcursor: file header + one 1x1 image that is fully transparent.
image = struct.pack("<9I", 36, 0xFFFD0002, 1, 1, 1, 1, 0, 0, 0) + struct.pack("<I", 0)
data = b"Xcur" + struct.pack("<3I", 16, 0x10000, 1) + struct.pack("<3I", 0xFFFD0002, 1, 28) + image
with open(os.path.join(d, "left_ptr"), "wb") as fh:
    fh.write(data)
for name in ("default", "arrow", "pointer", "hand2", "text", "xterm", "watch", "wait", "progress", "left_arrow", "top_left_arrow"):
    link = os.path.join(d, name)
    if not os.path.lexists(link):
        os.symlink("left_ptr", link)
with open(os.path.join(os.path.dirname(d), "index.theme"), "w") as fh:
    fh.write("[Icon Theme]\nName=bildschema-blank\n")
# cog asks for the theme "default" (it doesn't read XCURSOR_THEME): the same invisible one.
default = "/usr/local/share/bildschema/cursors/default"
if not os.path.lexists(default):
    os.symlink("bildschema-blank", default)
PY
VERSION=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' "$TMP/src/core/bildschema_core/const.py")

# The service's own user, which may run only the helper above as root.
if ! id bildschema >/dev/null 2>&1; then
  useradd --system --home-dir "$DATA" --shell /usr/sbin/nologin bildschema
fi
# The local screen's own user (the browser doesn't run as the user with Bildschema's data). Bildschema's user may
# use its Wayland socket (turn the outputs off/on) and HDMI-CEC (the group video).
if ! id bildschema-kiosk >/dev/null 2>&1; then
  useradd --system --create-home --home-dir /var/lib/bildschema-kiosk --shell /usr/sbin/nologin bildschema-kiosk
fi
for g in video render input audio; do
  getent group "$g" >/dev/null && usermod -aG "$g" bildschema-kiosk
done
usermod -aG bildschema-kiosk bildschema
for g in video audio; do getent group "$g" >/dev/null && usermod -aG "$g" bildschema; done
mkdir -p "$DATA"
chown -R bildschema:bildschema "$DATA"
chmod 750 "$DATA"
echo "bildschema ALL=(root) NOPASSWD: /usr/local/sbin/bildschema-system" > "$TMP/sudoers"
visudo -cqf "$TMP/sudoers" || die "sudo-regeln blev fel." "the sudo rule is wrong."
install -m 0440 -o root -g root "$TMP/sudoers" /etc/sudoers.d/bildschema

systemctl stop bildschema 2>/dev/null || true
rm -rf "$APP.old"
[ -d "$APP" ] && mv "$APP" "$APP.old"
mv "$APP.new" "$APP"
rm -rf "$APP.old"

run_as() { runuser -u bildschema -- env PYTHONPATH="$APP/core:$APP/standalone" "$VENV/bin/python" -m bildschema_standalone "$@" --data "$DATA"; }
LANGCODE=en; [ $SV = 1 ] && LANGCODE=sv
[ $IMAGE = 0 ] && run_as setup --language "$LANGCODE"

if [ $IMAGE = 1 ]; then
  # Bildschema OS: code.txt (the first administrator / reserve login), port 80, the time zone at the first start,
  # security updates by themselves, and the local screen on.
  BOOTDIR=/boot/firmware; [ -d "$BOOTDIR" ] || BOOTDIR=/boot
  [ -f "$BOOTDIR/code.txt" ] || printf 'användare=\r\nlösenord=\r\n' > "$BOOTDIR/code.txt"
  mkdir -p /etc/systemd/system/bildschema.service.d
  printf '[Service]\nEnvironment=BILDSCHEMA_CODE_FILE=%s/code.txt\nEnvironment=BILDSCHEMA_EXTRA_PORT=80\nAmbientCapabilities=CAP_NET_BIND_SERVICE\n' "$BOOTDIR" \
    > /etc/systemd/system/bildschema.service.d/bildschema-os.conf
  install -m 0755 -o root -g root "$TMP/src/standalone/bildschema-firstboot" /usr/local/sbin/bildschema-firstboot
  install -m 0644 -o root -g root "$TMP/src/standalone/bildschema-firstboot.service" /etc/systemd/system/bildschema-firstboot.service
  printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' > /etc/apt/apt.conf.d/20auto-upgrades
  systemctl enable bildschema bildschema-kiosk bildschema-firstboot >/dev/null 2>&1
  echo "Bildschema $(sed -n 's/^VERSION = "\(.*\)"/\1/p' "$TMP/src/core/bildschema_core/const.py") (Bildschema OS) installed."
  exit 0
fi

if [ -n "$ADMIN_USER" ] && [ "$(run_as users)" = "0" ]; then
  printf '%s\n%s\n' "$ADMIN_USER" "$ADMIN_PASS" | run_as adduser --admin \
    || die "administratören kunde inte skapas." "the administrator could not be created."
fi
unset ADMIN_PASS

# The local time zone, if the computer still has the default one (it can be changed under Settings → The computer).
if [ $UPDATE = 0 ]; then
  CUR=$(timedatectl show -p Timezone --value 2>/dev/null || cat /etc/timezone 2>/dev/null || true)
  case "$CUR" in
    ""|UTC|Etc/UTC|Etc/Universal|Europe/London)
      TZ_NEW=$(curl -fsS --max-time 8 https://ipapi.co/timezone 2>/dev/null || curl -fsS --max-time 8 "http://ip-api.com/line/?fields=timezone" 2>/dev/null || true)
      TZ_NEW=$(echo "$TZ_NEW" | head -n 1 | tr -d '\r ')
      if [ -n "$TZ_NEW" ] && [ "$TZ_NEW" != "$CUR" ] && /usr/local/sbin/bildschema-system timezone "$TZ_NEW" >>"$LOG" 2>&1; then
        say "== Tidszon: $TZ_NEW (ändras under Inställningar → Datorn)" "== Time zone: $TZ_NEW (change it under Settings → The computer)"
      fi
      ;;
  esac
fi

systemctl daemon-reload
systemctl enable bildschema >/dev/null 2>&1
if [ $KIOSK_NEW = 1 ] && ls /dev/dri/card* >/dev/null 2>&1 && ! systemctl is-enabled --quiet display-manager.service 2>/dev/null; then
  systemctl enable bildschema-kiosk >/dev/null 2>&1 || true
fi
systemctl restart bildschema
# The local screen takes over tty1. If someone is logged in there (perhaps running this script), it waits a minute
# (so that terminal and its QR code aren't cut off) – the screen then shows its own QR code to the login page.
KIOSK_LATER=0
if systemctl is-enabled --quiet bildschema-kiosk 2>/dev/null && [ $REBOOT = 0 ]; then
  if who 2>/dev/null | awk '$2 == "tty1" { found = 1 } END { exit !found }'; then
    systemd-run --on-active=60 --unit=bildschema-kiosk-start /usr/bin/systemctl restart bildschema-kiosk >>"$LOG" 2>&1 && KIOSK_LATER=1
  else
    systemctl restart bildschema-kiosk >/dev/null 2>&1 || true
  fi
fi

PORT=$(python3 - "$DATA/.storage/bildschema.data" <<'PY' 2>/dev/null || echo 8124
import json, sys
try:
    print(int(json.load(open(sys.argv[1]))["data"]["settings"]["port"]))
except Exception:
    print(8124)
PY
)
for _ in $(seq 1 40); do
  curl -fs "http://127.0.0.1:$PORT/ping" >/dev/null 2>&1 && break
  sleep 1
done
curl -fs "http://127.0.0.1:$PORT/ping" >/dev/null 2>&1 \
  || die "tjänsten svarar inte – se: journalctl -u bildschema" "the service doesn't answer – see: journalctl -u bildschema"

IP=$(hostname -I 2>/dev/null | awk '{print $1}')
URL="http://${IP:-$(hostname)}:$PORT/"
echo
if [ $UPDATE = 1 ]; then
  say "Bildschema $VERSION är uppdaterat." "Bildschema $VERSION is updated."
else
  say "Bildschema $VERSION är installerat. Öppna $URL och logga in som administratören:" \
      "Bildschema $VERSION is installed. Open $URL and log in as the administrator:"
fi
if [ $REBOOT = 1 ]; then
  # The update needs a restart. Bildschema starts by itself afterwards, at the same address.
  if systemd-run --on-active=60 --unit=bildschema-reboot /usr/bin/systemctl reboot >>"$LOG" 2>&1; then
    say "Datorn startar om om en minut för att uppdateringen ska bli klar – sedan startar Bildschema av sig självt." \
        "The computer restarts in a minute to finish the update – Bildschema then starts by itself."
  else
    say "Starta om datorn när det passar (sudo reboot) för att uppdateringen ska bli klar." \
        "Restart the computer when it suits you (sudo reboot) to finish the update."
  fi
fi
if [ $KIOSK_LATER = 1 ]; then
  say "Om en minut visas Bildschema på den här skärmen (stängs av under Inställningar → Datorn)." \
      "In a minute Bildschema is shown on this screen (turn it off under Settings → The computer)."
fi
# The QR code is the last thing written, so it stays on the screen.
case "$(locale charmap 2>/dev/null)" in
  UTF-8) qrencode -t ANSIUTF8 -m 2 "$URL" ;;
  *) qrencode -t ANSI -m 2 "$URL" ;;
esac
