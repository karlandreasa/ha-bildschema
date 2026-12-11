#!/bin/sh
# Copies the current panel, display page and card into the harness (run before the tests).
cd "$(dirname "$0")"
F=../../core/bildschema_core/web
cp $F/bildschema-panel.js panel.js
mkdir -p bildschema_static
cp $F/display.html $F/bildschema-agenda-card.js $F/bildschema-remote.js $F/aquarium.js bildschema_static/
