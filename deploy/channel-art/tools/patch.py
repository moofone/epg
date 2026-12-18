#!/usr/bin/env python3
"""patch.py SPEC.json : [[bid, channelName, url, confidence, notes], ...] -> upgrade results in place to found."""
import glob, json, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
for bid, name, url, conf, notes in json.load(open(sys.argv[1])):
    f = next(f for f in glob.glob(str(ROOT / 'results/*.json')) if any(r['brandID'] == bid for r in json.load(open(f))))
    rows = json.load(open(f)); r = next(r for r in rows if r['brandID'] == bid)
    g = json.loads(subprocess.run([sys.executable, str(ROOT / 'tools/grab.py'), bid, url], capture_output=True, text=True).stdout or '{}')
    if not g.get('ok'):
        print('FAIL', bid, url, g.get('problems')); continue
    r.update(verdict='found', channelName=name, logoURL=url, logoPage=url, stagedFile=g['stagedFile'], format=g['format'],
             width=g['width'], height=g['height'], confidence=conf, notes='pass2: ' + notes + ' | was: ' + (r.get('notes') or ''))
    pathlib.Path(f).write_text(json.dumps(rows, indent=1, ensure_ascii=False)); print('ok', bid, pathlib.Path(f).name)
