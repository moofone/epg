#!/usr/bin/env python3
"""Split researchable brands (channels + events) into batches with guide/iptv-org hints."""
import json, re, pathlib, collections, unicodedata
here = pathlib.Path(__file__).parent
ref = here / 'ref'
SIZE = 20
def fold(s):
    s = unicodedata.normalize('NFKC', s or '')
    return re.sub(r'[^a-z0-9]+', ' ', s.casefold().replace('&', ' and ').replace('+', ' plus ')).strip()
brands = [b for b in json.load(open(here / 'brands.json')) if b['kind'] != 'show-loop']
guide = json.load(open(ref / 'guide-channels.json'))
gidx = collections.defaultdict(set)
for sid, g in guide.items():
    for n in g['names'] + [sid.split('.')[0]]:
        gidx[fold(n)].add(sid)
chans = json.load(open(ref / 'api_channels.json'))
logos = collections.defaultdict(list)
for l in json.load(open(ref / 'api_logos.json')):
    logos[l['channel']].append(l)
cidx = collections.defaultdict(set)
for c in chans:
    if c.get('country') not in ('US', 'CA'): continue
    for n in [c['name']] + (c.get('alt_names') or []):
        cidx[fold(n)].add(c['id'])
cby = {c['id']: c for c in chans}
gpad = [(' ' + k + ' ', v) for k, v in gidx.items()]
cpad = [(' ' + k + ' ', v) for k, v in cidx.items()]
def hints(b):
    keys = {fold(b['key'])} | {fold(re.sub(r'^\W*(CA|US)\W*(EN|FR)?\s*[:|]\s*', '', n, flags=re.I)) for n in b['names']}
    keys = {k for k in keys if k}
    words = set(w for k in keys for w in k.split() if len(w) > 2)
    gs, cs = set(), set()
    for k in keys:
        gs |= gidx.get(k, set()); cs |= cidx.get(k, set())
    # loose: all key words contained
    if not gs:
        fk = ' ' + fold(b['key']) + ' '
        for k, ids in gpad:
            if fk.strip() and fk in k: gs |= ids
            if len(gs) > 12: break
    if not cs:
        fk = ' ' + fold(b['key']) + ' '
        for k, ids in cpad:
            if fk.strip() and fk in k: cs |= ids
            if len(cs) > 12: break
    g = [dict(id=s, names=guide[s]['names'][:4], hasIcon=bool(guide[s]['icon'])) for s in sorted(gs)[:12]]
    c = [dict(id=i, name=cby[i]['name'], closed=cby[i].get('closed'), website=cby[i].get('website'),
              logos=[dict(url=l['url'], w=l.get('width'), h=l.get('height'), fmt=l.get('format'), feed=l.get('feed')) for l in logos[i]][:4])
         for i in sorted(cs)[:12]]
    return g, c
items = []
for n, b in enumerate(sorted(brands, key=lambda b: (b['kind'] == 'event', b['country'], fold(b['key'])))):
    g, c = hints(b)
    items.append(dict(brandID='B%04d' % n, country=b['country'], kind=b['kind'], key=b['key'], rowNames=b['names'],
                      rows=b['rows'], providers=b['providers'], providerGroups=b['groups'][:4],
                      providerHints=[s for s in b['stations']][:6], guideStationCandidates=g, iptvOrgCandidates=c))
json.dump(items, open(here / 'brand-items.json', 'w'), ensure_ascii=False, indent=1)
for old in (here / 'batches').glob('*.json'): old.unlink()
for i in range(0, len(items), SIZE):
    json.dump(items[i:i + SIZE], open(here / 'batches' / ('%02d.json' % (i // SIZE)), 'w'), ensure_ascii=False, indent=1)
print('items', len(items), 'batches', (len(items) + SIZE - 1) // SIZE,
      'withGuide', sum(bool(x['guideStationCandidates']) for x in items), 'withOrg', sum(bool(x['iptvOrgCandidates']) for x in items))
