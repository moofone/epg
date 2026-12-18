#!/usr/bin/env python3
"""List found brands whose rows are still uncovered in the sim replay."""
import json, pathlib, collections
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from providers import PREFIXES
here = pathlib.Path(__file__).parent
off = pathlib.Path.home() / 'dev/git/wt/Plozz/coverage72/.build/exhaust/offline/'
after = {k: v for p in PREFIXES for k, v in json.load(open(off / ('sim-' + p + 'exhaust-after.json'))).items()}
plan = json.load(open(here / 'deploy-plan.json'))
items = {b['brandID']: b for b in json.load(open(here / 'brand-items.json'))}
rows = collections.defaultdict(list)
for r in json.load(open(here / 'inventory.json')): rows[(r['country'], r['kind'], r['key'])].append(r)
c = collections.Counter(); out = []
for bid, p in plan['brands'].items():
    if p['status'] != 'found': continue
    b = items[bid]
    for r in rows[(b['country'], b['kind'], b['key'])]:
        hit = r['row'] in after
        c[hit] += 1
        if not hit: out.append((bid, p['station'], r['name']))
print(c)
for x in out: print(*x, sep='\t')
