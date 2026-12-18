#!/usr/bin/env python3
"""Residual CA/US rows still without artwork after the live replay, classified by research outcome."""
import collections, glob, json, pathlib
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from providers import PROVIDERS
here = pathlib.Path(__file__).parent
off = pathlib.Path.home() / 'dev/git/wt/Plozz/coverage72/.build/exhaust/offline'
inv = json.load(open(here / 'inventory.json'))
after = {x['label']: json.load(open(off / (x['prefix'] + 'exhaust-after.json'))) for x in PROVIDERS}
brand = {(b['country'], b['key']): b['brandID'] for b in json.load(open(here / 'brand-items.json'))}
res = {r['brandID']: r for f in sorted(glob.glob(str(here / 'results/*.json'))) for r in json.load(open(f))}
plan = json.load(open(here / 'deploy-plan.json'))['brands']
c, ex = collections.Counter(), collections.defaultdict(list)
fixed = collections.Counter()
for r in inv:
    pv = r['provider']; cc = r['country']
    if r['row'] in after[pv]: fixed[(pv, cc)] += 1; continue
    bid = brand.get((cc, r['key']))
    if r['kind'] == 'show-loop': why = 'show-loop (excluded by design)'
    elif not bid: why = 'not researched'
    else:
        v = res.get(bid, {}).get('verdict', 'no result'); st = plan.get(bid, {}).get('status')
        why = v if v != 'found' else f'found but {st or "unplanned"}'
        if v == 'found' and st in ('found', None): why = 'found+deployed, matcher still rejects'
    c[(cc, why)] += 1
    if len(ex[(cc, why)]) < 6: ex[(cc, why)].append(r['name'])
print('fixed rows by provider/country:', dict(fixed), 'total', sum(fixed.values()))
for (cc, why), n in sorted(c.items(), key=lambda x: (x[0][0], -x[1])):
    print(f'{cc} {n:5d} {why}: ' + '; '.join(ex[(cc, why)]))
