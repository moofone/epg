#!/usr/bin/env python3
"""grab.py BID URL : download into staging/, validate (svg safety / png size+alpha); prints JSON facts."""
import json, os, re, subprocess, sys, urllib.request, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
bid, url = sys.argv[1], sys.argv[2]
if '/wikipedia/' in url and '/File:' in url: sys.exit('need upload URL')
ext = 'svg' if url.lower().split('?')[0].endswith('.svg') else 'png'
out = ROOT / 'staging' / f'{bid}.{ext}'
for old in (ROOT / 'staging').glob(bid + '.*'): old.unlink()
data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'ChannelArtworkAudit/1.0 (https://github.com/moofone/database)'}), timeout=60).read()
out.write_bytes(data)
kind = subprocess.run(['file', '-b', str(out)], capture_output=True, text=True).stdout
res = dict(stagedFile=f'staging/{out.name}', logoURL=url)
if 'SVG' in kind or data.lstrip()[:5] in (b'<?xml', b'<svg ') or b'<svg' in data[:2000]:
    if ext != 'svg': out.rename(out.with_suffix('.svg')); out = out.with_suffix('.svg'); res['stagedFile'] = f'staging/{out.name}'
    s = data.decode('utf-8', 'ignore')
    ents = re.findall(r'<!ENTITY\s+(\w+)\s+"([^"]*)"\s*>', s)
    if ents and len(ents) == s.count('<!ENTITY') and all(re.fullmatch(r'https?://[^"<>&\s]*', v) for _, v in ents):
        # Illustrator namespace-URI entities only: expand them and drop the internal DTD.
        for k, v in ents: s = s.replace('&' + k + ';', v)
        s = re.sub(r'<!DOCTYPE[^\[>]*\[.*?\]>', '', s, flags=re.S)
        out.write_text(s); res['sanitized'] = 'expanded namespace entities'
    bad = [k for k in ('<script', '<image', '<foreignObject', '<!ENTITY') if k.lower() in s.lower()] + re.findall(r'(?:xlink:)?href="(?:https?:|//)[^"]*"', s)
    res.update(format='SVG', width=0, height=0, ok=not bad, problems=bad[:3])
elif 'PNG' in kind:
    o = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', '-g', 'hasAlpha', str(out)], capture_output=True, text=True).stdout
    w = int(re.search(r'pixelWidth: (\d+)', o)[1]); h = int(re.search(r'pixelHeight: (\d+)', o)[1]); a = 'yes' in re.search(r'hasAlpha: (\w+)', o)[1]
    res.update(format='PNG', width=w, height=h, ok=(w >= 702 or h >= 248) and a, problems=[] if a else ['no alpha'])
else:
    out.unlink(); res.update(ok=False, problems=['not svg/png: ' + kind.strip()[:60]], stagedFile=None)
print(json.dumps(res))
