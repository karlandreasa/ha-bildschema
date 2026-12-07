#!/usr/bin/env python3
"""Bildschema OS: the source of every package in the image (runs inside the image while it is built).

- Packages from Raspberry Pi's archive (archive.raspberrypi.com): their source packages are downloaded
  (apt-get source --download-only) – they are kept with the release, since that archive keeps no old versions.
- Packages from Debian: listed with their permanent address at snapshot.debian.org (Debian keeps every version).
- Python libraries in Bildschema's own environment: listed with their address at PyPI.
Usage: collect-sources.py <folder>"""

import glob
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

out = Path(sys.argv[1])
rpi_dir = out / "raspberrypi"
rpi_dir.mkdir(parents=True, exist_ok=True)

# Which archive each installed version came from, from apt's package lists.
origin: dict[tuple[str, str], set[str]] = {}
for path in glob.glob("/var/lib/apt/lists/*_Packages"):
    host = os.path.basename(path).split("_")[0]
    pkg = ver = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in [*fh, "\n"]:
            if line.startswith("Package: "):
                pkg = line[9:].strip()
            elif line.startswith("Version: "):
                ver = line[9:].strip()
            elif line == "\n":
                if pkg and ver:
                    origin.setdefault((pkg, ver), set()).add(host)
                pkg = ver = None

rows = subprocess.run(["dpkg-query", "-W", "-f", "${Package}\t${Version}\t${source:Package}\t${source:Version}\n"],
                      check=True, capture_output=True, text=True).stdout.splitlines()
rpi: set[tuple[str, str]] = set()
debian: set[tuple[str, str]] = set()
other: set[tuple[str, str, str]] = set()
for row in rows:
    pkg, ver, src, srcver = (row.split("\t") + ["", "", "", ""])[:4]
    src, srcver = src or pkg, srcver or ver
    hosts = origin.get((pkg, ver), set())
    if any("raspberrypi" in h for h in hosts):
        rpi.add((src, srcver))
    elif any("debian" in h for h in hosts):
        debian.add((src, srcver))
    else:
        other.add((pkg, ver, src))

# A temporary deb-src entry for Raspberry Pi's archive, made from the image's own entry (same key).
src_file = Path("/etc/apt/sources.list.d/zz-bildschema-src.sources")
made = []
for path in glob.glob("/etc/apt/sources.list.d/*.sources"):
    text = Path(path).read_text()
    if "raspberrypi" in text:
        made.append("\n".join(("Types: deb-src" if line.startswith("Types:") else line) for line in text.splitlines()))
for path in [*glob.glob("/etc/apt/sources.list.d/*.list"), "/etc/apt/sources.list"]:
    if os.path.exists(path):
        for line in Path(path).read_text().splitlines():
            if line.startswith("deb ") and "raspberrypi" in line:
                Path("/etc/apt/sources.list.d/zz-bildschema-src.list").write_text("deb-src " + line[4:] + "\n")
if made:
    src_file.write_text("\n\n".join(made) + "\n")
missing = []
try:
    subprocess.run(["apt-get", "update", "-q"], check=True)
    for src, srcver in sorted(rpi):
        res = subprocess.run(["apt-get", "source", "--download-only", "-q", f"{src}={srcver}"], cwd=rpi_dir, capture_output=True, text=True)
        if res.returncode:
            missing.append(f"{src} {srcver}: {(res.stderr or res.stdout).strip().splitlines()[-1:]}")
finally:
    for f in ("/etc/apt/sources.list.d/zz-bildschema-src.sources", "/etc/apt/sources.list.d/zz-bildschema-src.list"):
        if os.path.exists(f):
            os.remove(f)
    for f in glob.glob("/var/lib/apt/lists/*_Sources*"):
        os.remove(f)

(out / "raspberrypi.txt").write_text("".join(f"{s} {v}\n" for s, v in sorted(rpi)))
(out / "debian.txt").write_text("".join(f"{s} {v} https://snapshot.debian.org/package/{quote(s)}/{quote(v)}/\n" for s, v in sorted(debian)))
if other:
    (out / "other.txt").write_text("".join(f"{p} {v} (source {s})\n" for p, v, s in sorted(other)))
if missing:
    (out / "MISSING.txt").write_text("\n".join(missing) + "\n")
pip = "/opt/bildschema/venv/bin/pip"
if os.path.exists(pip):
    frozen = subprocess.run([pip, "list", "--local", "--format=freeze"], capture_output=True, text=True).stdout.splitlines()
    (out / "python.txt").write_text("".join(f"{x} https://pypi.org/project/{x.split('==')[0]}/{x.split('==')[-1]}/\n" for x in frozen if "==" in x))
(out / "README.txt").write_text(
    "Bildschema OS – källkod / source code\n\n"
    "raspberrypi/     Raspberry Pi's own packages in the image, as source packages (.dsc + archives).\n"
    "raspberrypi.txt  the same, as a list.\n"
    "debian.txt       Debian's packages in the image, each with its permanent address at snapshot.debian.org.\n"
    "python.txt       Python libraries in /opt/bildschema/venv, with their address at PyPI.\n"
    "airplay-cli-*    Music Assistant's AirPlay program (cliairplay), with its submodules.\n"
    "MISSING.txt      (if present) source packages that could not be downloaded.\n\n"
    "Bildschema itself: https://github.com/karlandreasa/ha-bildschema (the same release's source code).\n"
    "SERVAND.se\n")
print(f"sources: {len(rpi)} from Raspberry Pi, {len(debian)} from Debian, {len(other)} other, {len(missing)} missing")
