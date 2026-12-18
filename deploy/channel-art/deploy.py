#!/usr/bin/env python3
"""Deploy deploy-plan.json to the proxmox iptv-org EPG (192.168.2.192:/opt/epg) and republish the guide.

Usage: deploy.py [--publish]. Without --publish the merge runs as a dry run (nothing replaced in public/)."""
import json, subprocess, sys, pathlib, time, hashlib, shlex
here = pathlib.Path(__file__).parent
H = 'root@192.168.2.192'
def ssh(cmd, **kw):
    return subprocess.run(['ssh', H, cmd], check=True, capture_output=True, text=True, **kw).stdout
plan = json.load(open(here / 'deploy-plan.json'))
ts = time.strftime('%Y%m%d%H%M%S')
publish = '--publish' in sys.argv
# 1. backups (once per deploy)
ssh(f'cd /opt/epg && for f in epg-icons.json aliases.tsv; do cp -p $f $f.bak-exhaust-{ts}; done; '
    f'[ -f epg-artwork-stations.json ] && cp -p epg-artwork-stations.json epg-artwork-stations.json.bak-exhaust-{ts}; '
    f'cp -p /usr/local/lib/epg-merge.py /usr/local/lib/epg-merge.py.bak-exhaust-{ts}; '
    f'cp -p public/guide.xml.gz public/guide.xml.gz.bak-exhaust-{ts}; true')
# 2. assets
pngs = set(plan['icons'].values()) | {s['png'] for s in plan['artworkStations'].values()}
have = set(ssh('ls /opt/epg/public/channel-art').split())
new = sorted(p for p in pngs if p not in have)
for p in new:
    data = (here / 'assets' / p).read_bytes()
    assert hashlib.sha256(data).hexdigest() + '.png' == p
if new:
    subprocess.run(['scp', '-q', *[str(here / 'assets' / p) for p in new], H + ':/opt/epg/public/channel-art/'], check=True)
    ssh('cd /opt/epg/public/channel-art && chmod 644 ' + ' '.join(new))
# 3. icons manifest + aliases + artwork stations
icons = json.loads(ssh('cat /opt/epg/epg-icons.json'))
icons.update(plan['icons'])
aliases = ssh('cat /opt/epg/aliases.tsv')
have_alias = {tuple(l.split('\t')[:2]) for l in aliases.splitlines() if '\t' in l}
add = [a for a in plan['aliases'] if tuple(a) not in have_alias]
if add and not aliases.endswith('\n'): aliases += '\n'
aliases += ''.join(f'{s}\t{a}\n' for s, a in add)
for name, text in [('epg-icons.json', json.dumps(icons, ensure_ascii=False, indent=2, sort_keys=True) + '\n'), ('aliases.tsv', aliases),
                   ('epg-artwork-stations.json', json.dumps(plan['artworkStations'], ensure_ascii=False, indent=2, sort_keys=True) + '\n')]:
    f = '/opt/epg/' + name
    subprocess.run(['ssh', H, f'cat > {f}.new && chmod 644 {f}.new && (chown --reference={f} {f}.new 2>/dev/null || chown epg:epg {f}.new) && mv {f}.new {f}'],
                   input=text, text=True, check=True)
subprocess.run(['scp', '-q', str(here / 'epg-merge.py'), H + ':/usr/local/lib/epg-merge.py.new'], check=True)
ssh('chmod 755 /usr/local/lib/epg-merge.py.new && mv /usr/local/lib/epg-merge.py.new /usr/local/lib/epg-merge.py')
print('assets uploaded', len(new), 'icons', len(icons), 'aliases added', len(add), 'artwork stations', len(plan['artworkStations']))
# 4. republish from the current guide: aliases, then icons/artwork stations
out = ssh('set -e; cd /opt/epg; stage=$(mktemp -d /opt/epg/.exhaust.XXXXXXXX); trap "rm -rf -- $stage" EXIT; '
          'cp public/guide.xml $stage/new.xml; NODE_OPTIONS=--max-old-space-size=2048 node add-aliases.js $stage/new.xml; '
          f'python3 /usr/local/lib/epg-merge.py {"--publish " if publish else ""}$stage/new.xml', timeout=3600)
print(out)
