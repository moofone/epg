#!/usr/bin/env python3
"""Add to exclude.json the plan brands whose image the sim replay newly rejects as a placeholder."""
import json, pathlib
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from providers import PREFIXES
here = pathlib.Path(__file__).parent
off = pathlib.Path.home() / 'dev/git/wt/Plozz/coverage72/.build/exhaust/offline/'
new = set()
for p in PREFIXES:
    new |= set(json.load(open(off / ('sim-' + p + 'exhaust-rejected.json')))) - set(json.load(open(off / (p + 'exhaust-rejected.json'))))
pngs = {u.rsplit('/', 1)[1] for u in new}
plan = json.load(open(here / 'deploy-plan.json'))
add = sorted(b for b, v in plan['brands'].items() if v.get('status') == 'found' and v.get('png') in pngs)
ex = set(json.load(open(here / 'exclude.json'))) if (here / 'exclude.json').exists() else set()
json.dump(sorted(ex | set(add)), open(here / 'exclude.json', 'w'))
for b in add: print('exclude', b, plan['brands'][b]['station'], plan['brands'][b]['alias'])
print('newly rejected', len(new))
