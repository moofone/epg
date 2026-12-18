#!/usr/bin/env python3
"""Write sim-<corpus>.json for each provider corpus: the replay corpus with deploy-plan.json applied (icons, aliases, artwork stations)."""
import json, pathlib, struct
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from providers import CORPORA
here = pathlib.Path(__file__).parent
off = pathlib.Path.home() / 'dev/git/wt/Plozz/coverage72/.build/exhaust/offline'
ART = 'http://192.168.2.192:3000/channel-art/'
plan = json.load(open(here / 'deploy-plan.json'))
sizes = json.load(open(off / 'sizes.json'))
for n in CORPORA:
    c = json.load(open(off / (n + '.json')))
    # deploy.py replaces epg-artwork-stations.json wholesale: drop live @Art stations, then apply the plan's.
    for k in ('names', 'icons'):
        c[k] = {sid: v for sid, v in c[k].items() if not sid.endswith('@Art')}
    for sid, png in plan['icons'].items(): c['icons'][sid] = ART + png
    for sid, alias in plan['aliases']: c['names'].setdefault(sid, []).append(alias)
    for sid, st in plan['artworkStations'].items():
        c['names'][sid] = st['names']; c['icons'][sid] = ART + st['png']
    json.dump(c, open(off / ('sim-' + n + '.json'), 'w'))
for p in (here / 'assets').glob('*.png'):
    b = p.read_bytes()[:24]; sizes[ART + p.name] = list(struct.unpack('>II', b[16:24]))
json.dump(sizes, open(off / 'sizes.json', 'w'))
print('sim written', len(plan['icons']), len(plan['aliases']), len(plan['artworkStations']))
