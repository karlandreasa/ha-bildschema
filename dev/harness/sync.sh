#!/bin/sh
# Copies the current panel, display page and card into the harness (run before the tests).
cd "$(dirname "$0")"
F=../../custom_components/bildschema/frontend
cp $F/bildschema-panel.js panel.js
mkdir -p bildschema_static
cp $F/display.html $F/bildschema-agenda-card.js bildschema_static/
