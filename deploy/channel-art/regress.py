#!/usr/bin/env python3
"""Compare live vs sim replay: rows that lose an icon (fails) or swap icon, and rows gained, per country."""
import json, pathlib, re, collections
off = pathlib.Path(__file__).resolve().parent / 'ref' / 'harness' / 'data'
rows = {r[0]: r[1] for r in json.load(open(off / 'a-rows.json'))}
a, b = json.load(open(off / 'a-live-icons.json')), json.load(open(off / 'a-sim-icons.json'))
cc = lambda n: 'US' if re.match(r'US\W', n) else 'CA' if re.match(r'CA\W', n) else 'other'
lost = [k for k in a if k not in b]; swapped = [k for k in a if k in b and a[k] != b[k]]; gained = [k for k in b if k not in a]
for c in ('US', 'CA', 'other'):
    print(c, 'live', sum(cc(rows[k]) == c for k in a), 'sim', sum(cc(rows[k]) == c for k in b),
          'lost', sum(cc(rows[k]) == c for k in lost), 'swapped', sum(cc(rows[k]) == c for k in swapped),
          'gained', sum(cc(rows[k]) == c for k in gained))
for k in lost[:20]: print('  LOST', rows[k], a[k])
for k in swapped[:6]: print('  SWAP', rows[k], a[k].rsplit('/',1)[1][:14], '->', b[k].rsplit('/',1)[1][:14])
raise SystemExit(1 if lost else 0)
