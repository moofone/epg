#!/usr/bin/env python3
"""look.py "Wikipedia title" [...]: print logo candidates (wikidata P154 + enwiki original page image)."""
import json, sys, time, urllib.parse, urllib.request
UA = {'User-Agent': 'ChannelArtworkAudit/1.0 (https://github.com/moofone/database)'}
def get(url):
    for i in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))
        except Exception as e:
            if '429' in str(e): time.sleep(30)
            else: time.sleep(1)
    return {}
def commons(fn, host='commons.wikimedia.org'):
    q = get(f'https://{host}/w/api.php?action=query&format=json&prop=imageinfo&iiprop=url|size&titles=' + urllib.parse.quote(fn if fn.startswith('File:') else 'File:' + fn))
    for p in q.get('query', {}).get('pages', {}).values():
        for ii in p.get('imageinfo', []): return ii['url'].split('?')[0], ii.get('width'), ii.get('height')
    return None
for title in sys.argv[1:]:
    q = get('https://en.wikipedia.org/w/api.php?action=query&format=json&redirects=1&prop=pageimages|pageprops|images&piprop=original&imlimit=50&titles=' + urllib.parse.quote(title))
    for p in q.get('query', {}).get('pages', {}).values():
        print('##', title, '->', p.get('title'), p.get('pageprops', {}).get('wikibase_item'))
        o = p.get('original')
        if o: print('  pageimage', o['source'].split('?')[0], o.get('width'), o.get('height'))
        for im in p.get('images', []):
            t = im['title']
            if any(k in t.lower() for k in ('logo', 'wordmark', '.svg')) and 'commons-logo' not in t.lower() and 'wiki' not in t.lower()[:12]:
                print('  image', commons(t, 'en.wikipedia.org') or t)
        qid = p.get('pageprops', {}).get('wikibase_item')
        if qid:
            e = get(f'https://www.wikidata.org/wiki/Special:EntityData/{qid}.json').get('entities', {}).get(qid, {})
            for c in e.get('claims', {}).get('P154', []):
                fn = c['mainsnak'].get('datavalue', {}).get('value')
                if fn: print('  P154', commons(fn), 'rank', c.get('rank'))
    time.sleep(1)
