#!/bin/sh
# Copies the core (core/bildschema_core, the source) into the integration (HACS only installs
# custom_components/bildschema). Run after every change in core/ – never edit the copy.
set -e
cd "$(dirname "$0")/.."
DEST=custom_components/bildschema/core
rm -rf "$DEST"
mkdir -p "$DEST"
cp -R core/bildschema_core/. "$DEST/"
find "$DEST" -name __pycache__ -type d -prune -exec rm -rf {} +
printf '# COPY of core/bildschema_core – edit the source and run dev/sync_core.sh\n' > "$DEST/README_COPY.md"
