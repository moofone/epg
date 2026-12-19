#!/usr/bin/env python3
"""Replay the guide-artwork matcher on the live guide and on the live guide with deploy-plan.json applied.

Uses the offline replay harness in ref/harness (see README: Replay harness): provider rows + guide names/icons -> per-row icon.
Writes a-live-icons.json and a-sim-icons.json under ref/harness/data."""
import json, pathlib, struct, subprocess
here = pathlib.Path(__file__).parent
base = here / 'ref' / 'harness'
off = base / 'data'
ART = 'http://192.168.2.192:3000/channel-art/'
plan = json.load(open(here / 'deploy-plan.json'))
c = json.load(open(off / 'guide-live.json'))
for k in ('names', 'icons'):
    c[k] = {sid: v for sid, v in c[k].items() if not sid.endswith('@Art')}
for sid, png in plan['icons'].items(): c['icons'][sid] = ART + png
for sid, alias in plan['aliases']: c['names'].setdefault(sid, []).append(alias)
for sid, st in plan['artworkStations'].items():
    c['names'][sid] = st['names']; c['icons'][sid] = ART + st['png']
json.dump(c, open(off / 'guide-sim.json', 'w'))
sizes = json.load(open(off / 'sizes.json'))
for p in (here / 'assets').glob('*.png'):
    b = p.read_bytes()[:24]; sizes[ART + p.name] = list(struct.unpack('>II', b[16:24]))
json.dump(sizes, open(off / 'sizes.json', 'w'))
for tag in ('live', 'sim'):
    print(subprocess.run([str(base / 'replay'), str(off / 'a-rows.json'), str(off / f'guide-{tag}.json'), str(off / f'a-{tag}')],
                         capture_output=True, text=True, check=True).stdout.strip(), tag)
