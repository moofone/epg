#!/usr/bin/env python3
"""Second pass: Wikipedia search for unidentifiable / no_logo_found brands; print crisp logo candidates."""
import glob, json, re, sys, time, urllib.parse, pathlib
sys.argv = ['x']; exec(open(pathlib.Path(__file__).parent / 'look.py').read().split('for title in sys.argv')[0])
ROOT = pathlib.Path(__file__).resolve().parent.parent
items = {x['brandID']: x for f in glob.glob(str(ROOT / 'batches/*.json')) for x in json.load(open(f))}
res = {r['brandID']: r for f in sorted(glob.glob(str(ROOT / 'results/*.json'))) for r in json.load(open(f))}
skip = ('NFL Network', 'FloSports', 'excluded', 'parent logo')
todo = [b for b, r in res.items() if r['verdict'] in ('unidentifiable', 'no_logo_found') and not any(s in (r.get('channelName') or '') + (r.get('notes') or '') for s in skip)]
out = {}
def clean(n):
    n = re.sub(r'^(US|CA)(\s*(EN|FR))?\s*[:|]\s*', '', n)
    n = re.sub(r'[ᴴᴰᴿᴬᵂᵁ³⁸⁴⁰ᴾ]+|\b(HD|SD|4K|FHD|UHD|RAW|3840P)\b|\(.*?\)|[®]', ' ', n)
    return re.sub(r'\s+', ' ', n).strip()
for b in sorted(todo):
    r = res[b]; q = r.get('channelName') or clean(items[b]['rowNames'][0])
    s = get('https://en.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=3&srsearch=' + urllib.parse.quote(q + ' television channel network'))
    cands = []
    for hit in s.get('query', {}).get('search', [])[:3]:
        t = hit['title']
        p = get('https://en.wikipedia.org/w/api.php?action=query&format=json&redirects=1&prop=pageimages|images&piprop=original&imlimit=50&titles=' + urllib.parse.quote(t))
        for pg in p.get('query', {}).get('pages', {}).values():
            files = [i['title'] for i in pg.get('images', []) if re.search(r'logo|\.svg', i['title'], re.I) and not re.search(r'commons-logo|wiki|ambox|question|symbol|flag|oojs|edit|padlock|shackle|icon|blank|crystal|disambig|text_document|lock', i['title'], re.I)]
            o = pg.get('original')
            if o and re.search(r'logo|\.svg', o['source'], re.I): cands.append((t, o['source'].split('?')[0], o.get('width'), o.get('height')))
            for fn in files[:4]:
                c = commons(fn, 'en.wikipedia.org')
                if c: cands.append((t,) + c)
        time.sleep(0.5)
    good = [c for c in cands if c[1].lower().endswith('.svg') or ((c[2] or 0) >= 702 or (c[3] or 0) >= 248) and c[1].lower().endswith('.png')]
    out[b] = dict(q=q, row=items[b]['rowNames'][0], verdict=r['verdict'], cands=list(dict.fromkeys(map(tuple, good)))[:6])
    print(b, '|', items[b]['rowNames'][0][:50], '|', q, '|', len(good), flush=True)
json.dump(out, open(ROOT / 'tools/pass2.json', 'w'), indent=1, ensure_ascii=False)
