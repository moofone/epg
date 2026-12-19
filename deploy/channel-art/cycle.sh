#!/bin/bash
# process -> simulate (replay live vs live+plan) -> regress; CLEAN when no row loses its guide icon.
set -u
cd "$(dirname "$0")"
python3 process.py | head -2 && python3 simulate.py || exit 2
if python3 regress.py > /tmp/regress.out; then cat /tmp/regress.out; echo CLEAN; exit 0; fi
cat /tmp/regress.out
exit 1
