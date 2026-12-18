#!/bin/bash
# process -> simulate -> replay -> regress; on failure autofix + repeat (max 4).
set -u
cd "$(dirname "$0")"
for i in 1 2 3 4; do
  python3 process.py | head -2 && python3 simulate.py || exit 2
  tag=cyc$(date +%s)
  (cd ~/dev/git/wt/Plozz/coverage72 && ./.build/exhaust/test $tag > .build/exhaust/$tag.log 2>&1); rc=$?
  [ $rc -eq 0 ] || { echo "replay failed rc=$rc ($tag)"; exit 3; }
  grep "EXHAUST_PICK sim" ~/dev/git/wt/Plozz/coverage72/.build/exhaust/$tag.log
  if python3 regress.py > /tmp/regress.out; then cat /tmp/regress.out; echo CLEAN; exit 0; fi
  head -2 /tmp/regress.out; grep -E '^(sq|ph)-' /tmp/regress.out
  python3 autofix.py | grep -c exclude
done
exit 1
