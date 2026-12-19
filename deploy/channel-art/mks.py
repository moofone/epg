#!/usr/bin/env python3
"""Build round-2 batches batches/S<nn>.json: brands still no_logo_found, unidentifiable or gate-failed (invalid)."""
import json, pathlib, sys
here = pathlib.Path(__file__).parent
plan = json.load(open(here / 'deploy-plan.json'))
items = {b['brandID']: b for b in json.load(open(here / 'brand-items.json'))}
latest = {}
for f in sorted((here / 'results').glob('*.json')):
    for r in json.load(open(f)): latest.setdefault(r['brandID'], []).append(dict(file=f.stem, verdict=r.get('verdict'), channelName=r.get('channelName'), logoURL=r.get('logoURL'), notes=r.get('notes')))
todo = []
for bid, p in plan['brands'].items():
    if p['status'] in ('no_logo_found', 'unidentifiable', 'invalid'):
        b = dict(items[bid]); b['round2'] = dict(status=p['status'], gateReason=p.get('notes'), previousAnswers=latest.get(bid, []))
        todo.append(b)
todo.sort(key=lambda b: (b['country'], b['key']))
n = int(sys.argv[1]) if len(sys.argv) > 1 else 16
for i in range(n):
    chunk = todo[i::n]
    if chunk: json.dump(chunk, open(here / 'batches' / ('S%02d.json' % i), 'w'), indent=1, ensure_ascii=False)
print('round-2 brands', len(todo), 'rows', sum(b['rows'] for b in todo), 'batches', min(n, len(todo)))
