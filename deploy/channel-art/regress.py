#!/usr/bin/env python3
"""Compare live vs sim replay: rows whose match changed or was lost, and picks lost."""
import json, pathlib
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from providers import PROVIDERS
off = pathlib.Path.home() / 'dev/git/wt/Plozz/coverage72/.build/exhaust/offline/'
bad = 0
for label, p in [(x['label'], x['prefix']) for x in PROVIDERS]:
    a, b = json.load(open(off / (p + 'exhaust-matches.json'))), json.load(open(off / ('sim-' + p + 'exhaust-matches.json')))
    pa, pb = json.load(open(off / (p + 'exhaust-after.json'))), json.load(open(off / ('sim-' + p + 'exhaust-after.json')))
    changed = [k for k in a if b.get(k) is None]
    lost = [k for k in pa if k not in pb]
    swapped = [k for k in pa if k in pb and pa[k] != pb[k]]
    print(label, 'matches', len(a), '->', len(b), 'changed/lost', len(changed), 'picks', len(pa), '->', len(pb), 'lost', len(lost), 'swapped', len(swapped))
    for k in (changed + lost + swapped)[:4]: print('  ', k, a.get(k), '->', b.get(k), '|', pa.get(k), '->', pb.get(k))
    bad += len(changed) + len(lost)
raise SystemExit(1 if bad else 0)
