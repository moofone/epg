#!/usr/bin/env python3
"""Refresh the offline replay corpus (station names/icons + channel-art sizes) from the live proxmox guide."""
import json, subprocess, pathlib
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from providers import CORPORA
here = pathlib.Path(__file__).parent
off = pathlib.Path.home() / 'dev/git/wt/Plozz/coverage72/.build/exhaust/offline'
remote = r'''
import xml.etree.ElementTree as ET, json, struct, os
out = {}
for _, e in ET.iterparse('/opt/epg/public/guide.xml'):
    if e.tag == 'channel':
        i = e.find('icon')
        out[e.get('id')] = {'names': [n.text for n in e.findall('display-name') if n.text], 'icon': i.get('src') if i is not None else None}
        e.clear()
    elif e.tag == 'programme':
        break
sizes = {}
d = '/opt/epg/public/channel-art'
for f in os.listdir(d):
    if f.endswith('.png') and not f.startswith('.'):
        with open(os.path.join(d, f), 'rb') as h: b = h.read(24)
        if b.startswith(b'\x89PNG'): sizes['http://192.168.2.192:3000/channel-art/' + f] = list(struct.unpack('>II', b[16:24]))
print(json.dumps({'guide': out, 'sizes': sizes}))
'''
raw = subprocess.run(['ssh', 'root@192.168.2.192', 'python3', '-'], input=remote.encode(), capture_output=True, check=True).stdout
d = json.loads(raw)
guide = d['guide']
json.dump(guide, open(here / 'ref' / 'guide-channels.live.json', 'w'))  # never overwrite the pre-exhaust baseline that process.py plans from
names = {k: v['names'] for k, v in guide.items()}
icons = {k: v['icon'] for k, v in guide.items() if v['icon']}
for n in CORPORA:
    c = json.load(open(off / (n + '.json')))
    c['names'], c['icons'] = names, icons
    json.dump(c, open(off / (n + '.json'), 'w'))
json.dump(d['sizes'], open(off / 'sizes.json', 'w'))
print('stations', len(names), 'icons', len(icons), 'channel-art sizes', len(d['sizes']))
