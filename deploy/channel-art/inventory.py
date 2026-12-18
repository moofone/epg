#!/usr/bin/env python3
"""Inventory every CA/US provider row without displayed artwork in the coverage72 replay (every provider in ref/providers.json)."""
import json, re, collections, pathlib, unicodedata
import sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from providers import PROVIDERS
here = pathlib.Path(__file__).parent
src = pathlib.Path.home() / 'dev/git/wt/Plozz/coverage72/.build/exhaust/offline'
get = lambda n: json.load(open(src / (n + '.json')))
cats = get('fallback')
rows, brands = [], collections.OrderedDict()
EVENT = re.compile(r'\b(vs\.?|v\.|@)\s|\[[^\]]*\|', re.I)
def fold(s):
    s = unicodedata.normalize('NFKC', s)
    return re.sub(r'[^a-z0-9+&]+', ' ', s.casefold()).strip()
for ds, p, provider in [(x['corpus'], x['prefix'], x['label']) for x in PROVIDERS]:
    data = get(ds); after = get(p + 'exhaust-after'); info = {x[0]: x for x in get(p + 'info')}
    titles = get(p + 'titles'); cands = get(p + 'candidates'); epg = get('epgids') if p else {}
    for i, c, n in data['rows']:
        if c not in ('CA', 'US') or i in after: continue
        x = info[i]
        kind = 'show-loop' if i in titles else 'event' if EVENT.search(n) else 'channel'
        r = dict(provider=provider, row=i, country=c, name=n, group=cats.get(i, ''), kind=kind,
                 key=x[1], station=x[5] or None, bundledLogo=x[6] or None, curatedQID=x[8] or None,
                 tmdbCandidates=cands.get(i, []), epgID=epg.get(i), loopTitle=titles.get(i))
        rows.append(r)
        bk = (c, fold(x[1]) or fold(n))
        b = brands.setdefault(bk, dict(country=c, key=x[1], kind=kind, names=[], providers=set(), stations=set(), groups=set(), rows=0))
        b['rows'] += 1; b['providers'].add(provider)
        if len(b['names']) < 4 and n not in b['names']: b['names'].append(n)
        if r['station']: b['stations'].add(r['station'])
        if r['epgID']: b['stations'].add('epg:' + r['epgID'])
        if r['group']: b['groups'].add(r['group'])
        if kind == 'channel': b['kind'] = 'channel'
for b in brands.values():
    for k in ('providers', 'stations', 'groups'): b[k] = sorted(b[k])
json.dump(rows, open(here / 'inventory.json', 'w'), indent=0, ensure_ascii=False)
bl = list(brands.values())
json.dump(bl, open(here / 'brands.json', 'w'), indent=0, ensure_ascii=False)
print('rows', len(rows), collections.Counter((r['provider'], r['country']) for r in rows))
print('kinds', collections.Counter((r['country'], r['kind']) for r in rows))
print('brands', len(bl), collections.Counter((b['country'], b['kind']) for b in bl))
