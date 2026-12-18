#!/usr/bin/env python3
"""Build retry batches batches/R<n>.json for brands whose logo failed a gate (not crisp, unsafe, shared)."""
import json, pathlib
here = pathlib.Path(__file__).parent
plan = json.load(open(here / 'deploy-plan.json'))
items = {b['brandID']: b for b in json.load(open(here / 'brand-items.json'))}
prev = {r['brandID']: r for f in (here / 'results').glob('[0-9]*.json') for r in json.load(open(f))}
done = {r['brandID'] for f in (here / 'results').glob('R*.json') for r in json.load(open(f))}
done |= {r['brandID'] for f in (here / 'batches').glob('R*.json') for r in json.load(open(f))}  # already queued
todo = []
for bid, p in plan['brands'].items():
    if p['status'] in ('invalid', 'shared-logo') and bid not in done:
        b = dict(items[bid]); r = prev.get(bid, {})
        b['retry'] = dict(reason=p.get('notes') or p['status'], previousChannel=r.get('channelName'),
                          previousLogoURL=r.get('logoURL'), previousNotes=r.get('notes'))
        todo.append(b)
n0 = len(list((here / 'batches').glob('R*.json')))
for i in range(0, len(todo), 15):
    json.dump(todo[i:i + 15], open(here / 'batches' / ('R%02d.json' % (n0 + i // 15)), 'w'), indent=1, ensure_ascii=False)
print('retry items', len(todo), 'batches', (len(todo) + 14) // 15)
