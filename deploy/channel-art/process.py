#!/usr/bin/env python3
"""Validate subagent results, rasterise/verify logos, and build deploy-plan.json.

Plan: icons {stationID: sha.png}, aliases [(stationID, alias)], artworkStations {id: {names, png}},
assets {sha.png: local path}. Nothing is written to the server here."""
import json, re, hashlib, struct, subprocess, pathlib, collections, unicodedata, xml.etree.ElementTree as ET
here = pathlib.Path(__file__).parent
out = here / 'assets'; out.mkdir(exist_ok=True)
guide = json.load(open(here / 'ref' / 'guide-channels.json'))
items = {b['brandID']: b for b in json.load(open(here / 'brand-items.json'))}
inv = json.load(open(here / 'inventory.json'))
def fold(s):
    s = unicodedata.normalize('NFKC', s or '')
    return re.sub(r'[^a-z0-9]+', '', s.casefold().replace('&', 'and').replace('+', 'plus'))

def rasterise(path):
    raw = path.read_bytes()
    if b'<svg' in raw[:4096]:
        svg = ET.fromstring(raw)
        assert svg.tag.endswith('svg'), 'not svg'
        assert not re.search(br'<(?:\w+:)?(?:script|image|foreignObject)\b|<!ENTITY', raw, re.I), 'unsafe svg'
        assert not any(n.endswith('href') and not v.startswith('#') for e in svg.iter() for n, v in e.attrib.items()), 'external href'
        tmp = out / 'tmp.png'
        subprocess.run(['rsvg-convert', '-a', '-w', '1536', '-h', '1536', '-o', str(tmp)], input=raw, check=True, timeout=20, capture_output=True)
        data = tmp.read_bytes(); tmp.unlink()
    elif raw.startswith(b'\x89PNG\r\n\x1a\n'):
        data = raw
    else:
        raise AssertionError('not svg/png')
    w, h = struct.unpack('>II', data[16:24])
    alpha = data[25] in (4, 6) or b'tRNS' in data[:65536]
    assert 1000 < len(data) < 3000000, 'size %d' % len(data)
    assert w >= 702 or h >= 248, 'not crisp %dx%d' % (w, h)  # LiveTVLogoQuality.isCrisp(.hero)
    assert alpha, 'no transparency'
    name = hashlib.sha256(data).hexdigest() + '.png'
    (out / name).write_bytes(data)
    return name, w, h

def camel(s):
    return ''.join(w[:1].upper() + w[1:] for w in re.findall(r'[A-Za-z0-9]+', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode())) or 'Channel'

ART = 'http://192.168.2.192:3000/channel-art/'
SIZES = json.load(open(pathlib.Path(__file__).resolve().parent / 'ref' / 'harness' / 'data' / 'sizes.json'))
def crisp(wh): return bool(wh) and (wh[0] >= 702 or wh[1] >= 248)
GAZ = json.load(open(here / 'ref' / 'gazetteer.json'))
PLACES = set(GAZ['canadaCities']) | set(GAZ['canadaRegions'])
def words(n):
    n = re.sub(r'\b(?:HD|SD|FHD|UHD|4K|HDTV|RAW|EAST|WEST)\b', ' ', unicodedata.normalize('NFKD', n or '').encode('ascii', 'ignore').decode(), flags=re.I)
    return [w.casefold() for w in re.findall(r"[A-Za-z0-9']+", n)]
def edition(n, guide=False):
    """Approximation of LiveTVRegionalArtwork.edition: '<brand> <Canadian city/region>'."""
    w = words(re.sub(r'\([^)]*\)', lambda m: ' ' + m[0][1:-1] + ' ', n))
    if len(w) < 2 or len(w[0]) < 3 or not w[0].isalpha(): return None
    brand, rest = w[0], w[1:]
    if guide and rest and len(rest[0]) == 4 and rest[0].startswith('c'): rest = rest[1:]
    if guide and len(rest) >= 2 and len(rest[-1]) == 2: rest = rest[:-1]
    if rest and re.fullmatch(r'c[a-z]{2,3}(?:dt|tv)?', rest[-1]): rest = rest[:-1]  # trailing call sign in our labels
    place = ' '.join(rest)
    return (brand, place) if place in PLACES else None
markets = collections.defaultdict(lambda: collections.defaultdict(set))
for k, g in guide.items():
    if k.split('@')[0].lower().endswith('.ca') and (g['icon'] or '').startswith(ART):
        for n in g['names']:
            e = edition(n, guide=True)
            if e: markets[e[0]][g['icon'].rsplit('/', 1)[1]].add(e[1])
def networkIcon(cc, names):
    # A new Canadian '<brand> <city>' label must reuse the brand's single market icon, or the app's regional
    # inference (LiveTVRegionalArtwork.canadianIcon) for every other city of that brand becomes ambiguous.
    if cc != 'ca': return None
    for n in names:
        e = edition(n or '', guide=True)
        if e and len(markets.get(e[0], {})) == 1:
            png = next(iter(markets[e[0]]))
            if crisp(SIZES.get(ART + png)): return png
    return None
EXCLUDE = set(json.load(open(here / 'exclude.json'))) if (here / 'exclude.json').exists() else set()
plan = dict(icons={}, aliases=[], artworkStations={}, brands={})
stats = collections.Counter(); rejects = []
latest = {}
for f in sorted((here / 'results').glob('*.json')):  # digits sort before R: a retry replaces the first answer
    for r in json.load(open(f)):
        if f.stem[0] == 'S' and r.get('country') != 'US': continue  # round 2 is US only
        prev = latest.get(r.get('brandID'))
        if prev and r.get('verdict') != 'found' and prev.get('verdict') == 'found' and f.stem[0] in 'RS':
            prev.setdefault('notes', ''); continue  # an unsuccessful retry keeps the original (still gated)
        latest[r.get('brandID')] = r
if True:
    for r in latest.values():
        b = items.get(r.get('brandID'))
        if not b: stats['unknown-brand'] += 1; continue
        if b['brandID'] in EXCLUDE:
            stats['excluded'] += 1; plan['brands'][b['brandID']] = dict(status='excluded'); continue
        if r.get('verdict') != 'found':
            stats['verdict:' + str(r.get('verdict'))] += 1
            plan['brands'][b['brandID']] = dict(status=r.get('verdict'), notes=r.get('notes')); continue
        if any(re.match(r'^CA:\s*[^:|]+:\s', n) for n in b['rowNames']):
            # 'CA: <CITY>: UNIVISION 14 KDTV-DT' is a California affiliate the app files under Canada;
            # a Canadian artwork label for it perturbs the Canadian regional index. Leave to the matcher.
            stats['california-affiliate'] += 1
            plan['brands'][b['brandID']] = dict(status='california-affiliate', notes=r.get('channelName')); continue
        sf = r.get('stagedFile')
        p = here / sf if sf else None
        if not p or not p.exists():
            stats['missing-file'] += 1; rejects.append((b['brandID'], 'missing file')); continue
        try:
            png, w, h = rasterise(p)
        except Exception as e:
            stats['invalid-file'] += 1; rejects.append((b['brandID'], str(e)[:80]))
            plan['brands'][b['brandID']] = dict(status='invalid', notes=str(e)[:200]); continue
        cc = b['country'].lower()
        alias = b['key'].strip()
        sid = r.get('guideStationID')
        if sid not in guide:
            org = r.get('iptvOrgID') or ''
            same = sorted(k for k in guide if org and k.split('@')[0].lower() == org.lower())
            sid = same[0] if same else None
        if sid and not sid.split('@')[0].lower().endswith('.' + cc):
            sid = None  # title index is per country: a station of another country cannot serve this row
        keys = {fold(alias), fold(r.get('channelName'))} - {''}
        named = [k for k, g in guide.items() if k.split('@')[0].lower().endswith('.' + cc) and keys & {fold(n) for n in g['names']}]
        if not sid and named: sid = named[0]
        if sid:
            group = sorted(set(named) | {sid})
            art = sorted({guide[k]['icon'].rsplit('/', 1)[1] for k in group
                          if (guide[k]['icon'] or '').startswith(ART) and crisp(SIZES.get(guide[k]['icon']))})
            if len(art) == 1: png = art[0]  # keep the station's existing local master; unify the same-name stations on it
            png = networkIcon(cc, [alias, r.get('channelName')] + guide[sid]['names']) or png
            stems = {k.split('@')[0] for k in group}
            group = sorted(set(group) | {k for k in guide if k.split('@')[0] in stems})  # sibling feeds of the same channel
            for k in group: plan['icons'][k] = png
            if fold(alias) not in {fold(n) for n in guide[sid]['names']}:
                plan['aliases'].append([sid, alias])
            stats['existing-station'] += 1
        else:
            base = (r.get('iptvOrgID') or '').split('@')[0]
            stem = base.rsplit('.', 1)[0] if base else camel(r.get('channelName') or alias)
            sid = '%s.%s@Art' % (stem, cc)
            shared = networkIcon(cc, [alias, r.get('channelName')])
            used = {g['icon'].rsplit('/', 1)[1] for g in guide.values() if (g['icon'] or '').startswith(ART)}
            if shared or png in used:
                png = shared or png
                # Reusing a network's market icon: an opaque stem, so the station does not declare its own brand for
                # that image (three self-declared brands mark an image a placeholder in LiveTVGuideMatcher.channelIcons).
                sid = 'Art%s.%s@Art' % (png[:12], cc)
            st = plan['artworkStations'].setdefault(sid, dict(names=[], png=png))
            for n in [r.get('channelName'), alias]:
                if n and fold(n) not in {fold(x) for x in st['names']}: st['names'].append(n)
            stats['artwork-station'] += 1
        plan['brands'][b['brandID']] = dict(status='found', station=sid, png=png, w=w, h=h, alias=alias,
                                            url=r.get('logoURL'), confidence=r.get('confidence'), channelName=r.get('channelName'))
# A png drawn for >= 3 distinct names in one country is treated as a placeholder by the app
# (LiveTVLogoPlaceholders.minimumBrandKeys): drop all but the two brands with the most rows.
rowsOf = collections.Counter()
for r in inv: rowsOf[(r['country'], r['kind'], r['key'])] += 1
users = collections.defaultdict(list)
for bid, p in plan['brands'].items():
    if p['status'] == 'found':
        b = items[bid]; users[(b['country'], p['png'])].append((rowsOf[(b['country'], b['kind'], b['key'])], fold(b['key']), bid))
for (cc, png), us in users.items():
    keys = {}
    for n, k, bid in sorted(us, reverse=True): keys.setdefault(k, []).append(bid)
    if len(keys) < 3: continue
    for k in list(keys)[2:]:
        for bid in keys[k]:
            p = plan['brands'][bid]; p['status'] = 'shared-logo'; stats['shared-logo'] += 1
            sid = p['station']
            if sid in plan['artworkStations']:
                st = plan['artworkStations'][sid]
                # drop every name this brand contributed (alias and channelName), or the station still declares it
                drop = {fold(p['alias']), fold(p.get('channelName') or '')} - {''}
                keep = {fold(q.get('alias') or '') for q in plan['brands'].values() if q['status'] == 'found' and q.get('station') == sid} | \
                       {fold(q.get('channelName') or '') for q in plan['brands'].values() if q['status'] == 'found' and q.get('station') == sid}
                st['names'] = [n for n in st['names'] if fold(n) not in drop - keep]
                if not st['names']: del plan['artworkStations'][sid]
            plan['aliases'] = [a for a in plan['aliases'] if not (a[0] == sid and fold(a[1]) == fold(p['alias']))]
json.dump(plan, open(here / 'deploy-plan.json', 'w'), indent=1, ensure_ascii=False)
print(dict(stats)); print('icons', len(plan['icons']), 'aliases', len(plan['aliases']), 'artworkStations', len(plan['artworkStations']))
for x in rejects[:40]: print('REJECT', *x)
