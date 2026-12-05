#!/bin/sh
# Fails if the core copy in the integration differs from core/bildschema_core (run before every commit/release).
cd "$(dirname "$0")/.."
if diff -r -q -x __pycache__ -x README_COPY.md core/bildschema_core custom_components/bildschema/core; then
  echo "core: copy is up to date"
else
  echo "core: the copy is OUT OF DATE – run dev/sync_core.sh" >&2
  exit 1
fi
