#!/bin/sh
# All checks before a commit: core copy, imports, syntax, Python tests. (UI tests: see dev/harness.)
cd "$(dirname "$0")/.."
fail=0
sh dev/check_core.sh || fail=1
python3 dev/check_imports.py || fail=1
for f in custom_components/bildschema/*.py core/bildschema_core/*.py; do python3 -m py_compile "$f" || fail=1; done
for f in core/bildschema_core/web/*.js; do node --check "$f" || fail=1; done
for f in standalone/bildschema_standalone/*.py standalone/bildschema_standalone/devices/*.py; do python3 -m py_compile "$f" || fail=1; done
for f in standalone/install.sh standalone/bildschema standalone/bildschema-system standalone/bildschema-kiosk standalone/bildschema-firstboot; do bash -n "$f" || fail=1; done
for f in dev/stubtests/*.py; do
  case "$f" in *fakeplatform.py|*fake_calendars.py|*fake_devices.py) continue ;; esac
  if timeout 120 python3 "$f" > /tmp/bildschema_test.out 2>&1; then echo "ok   $f"; else echo "FAIL $f"; tail -5 /tmp/bildschema_test.out; fail=1; fi
done
[ $fail = 0 ] && echo "ALL OK" || { echo "SOMETHING FAILED"; exit 1; }
