#!/usr/bin/env python3
"""build.py SPEC.json : spec = {NN: [[bid, verdict, channelName, url|null, confidence, notes, guideStationID|null], ...]}"""
import json, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = json.load(open(sys.argv[1]))
for nn, rows in spec.items():
    batch = {b['brandID']: b for b in json.load(open(ROOT / 'batches' / f'{nn}.json'))}
    out, byid = [], {r[0]: r for r in rows}
    assert set(byid) == set(batch), (nn, set(batch) ^ set(byid))
    for bid in batch:
        _, verdict, name, url, conf, notes, gsid = byid[bid]
        r = dict(brandID=bid, verdict=verdict, channelName=name, country=batch[bid]['country'], wikidataQID=None,
                 guideStationID=gsid, iptvOrgID=None, logoURL=None, logoPage=None, stagedFile=None, format=None,
                 width=0, height=0, confidence=conf, notes=notes)
        if url:
            g = json.loads(subprocess.run([sys.executable, str(ROOT / 'tools' / 'grab.py'), bid, url], capture_output=True, text=True).stdout or '{}')
            if not g.get('ok'):
                print('FAIL', nn, bid, url, g.get('problems'), g.get('width'), g.get('height'))
                r.update(verdict='no_logo_found', notes=notes + f' | rejected {url}: {g.get("problems")} {g.get("width")}x{g.get("height")}')
                for f in (ROOT / 'staging').glob(bid + '.*'): f.unlink()
            else:
                r.update(logoURL=url, logoPage=url, stagedFile=g['stagedFile'], format=g['format'], width=g['width'], height=g['height'])
        out.append(r)
    (ROOT / 'results' / f'{nn}.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
    c = {}
    for r in out: c[r['verdict']] = c.get(r['verdict'], 0) + 1
    print(nn, c)
