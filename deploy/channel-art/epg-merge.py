#!/usr/bin/python3
"""Fill XMLTV gaps from exact station IDs only. Never shift or extend an interval."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from collections import defaultdict
import xml.etree.ElementTree as ET
import gzip, os, sys, tempfile, shutil, json, re, hashlib
from bisect import insort

public = Path('/opt/epg/public')
now = datetime.now(timezone.utc)
cutoff = (now - timedelta(hours=6)).strftime('%Y%m%d%H%M%S')
horizon = (now + timedelta(days=5)).strftime('%Y%m%d%H%M%S')
clock = now.strftime('%Y%m%d%H%M%S')

def records(path):
    for _, node in ET.iterparse(path):
        if node.tag == 'channel':
            yield node.get('id'), None, None, node
            node.clear()
        elif node.tag == 'programme':
            a, b = node.get('start',''), node.get('stop','')
            if len(a)==len(b)==20 and a[14:]==b[14:]==' +0000' and a[:14].isdigit() and b[:14].isdigit() and a<b:
                yield node.get('channel'), a[:14], b[:14], node
            node.clear()

def artwork_stations():
    # Artwork-only stations (no listings): {xmltv_id: {"names": [...], "png": "<sha256>.png"}}.
    # They give provider rows without any guide station a name to match and a local logo.
    path = public.parent / 'epg-artwork-stations.json'
    return json.loads(path.read_text()) if path.exists() else {}

def copy_with_icons(src,out):
    # Rewrite only the channel preamble. Do not parse/reserialize programme records.
    manifest = public.parent / 'epg-icons.json'
    if not manifest.exists():
        shutil.copyfileobj(src,out)
        return
    names=json.loads(manifest.read_text())
    art=artwork_stations()
    for key,entry in art.items(): names.setdefault(key,entry['png'])
    valid={}
    for name in set(names.values()):
        if not re.fullmatch('[a-f0-9]{64}\\.png',name):continue
        path=public/'channel-art'/name
        if not path.is_file() or path.stat().st_size>3000000:continue
        if hashlib.sha256(path.read_bytes()).hexdigest()==name[:-4]:
            valid[name]='http://192.168.2.192:3000/channel-art/'+name
    head=src.read(8388608)
    cut=head.find(b'<programme')
    if cut<0:cut=head.find(b'</tv>')
    if cut<0:raise ValueError('missing XMLTV programme boundary')
    def artwork_element(key,entry,url):
        ch=ET.Element('channel',{'id':key})
        for n in entry['names']:ET.SubElement(ch,'display-name').text=n
        ET.SubElement(ch,'icon',{'src':url})
        return ET.tostring(ch,encoding='utf-8')
    def replace(match):
        ch=ET.fromstring(match[0]);url=valid.get(names.get(ch.get('id')))
        if ch.get('id').endswith('@Art'):
            entry=art.get(ch.get('id'))
            return artwork_element(ch.get('id'),entry,url) if entry and url and entry.get('names') else b''
        if not url:return match[0]
        for icon in ch.findall('icon'):ch.remove(icon)
        ch.insert(len(ch.findall('display-name')),ET.Element('icon',{'src':url}))
        return ET.tostring(ch,encoding='utf-8')
    preamble=re.sub(rb'<channel\s[^>]*>.*?</channel>',replace,head[:cut],flags=re.S)
    present={m.decode() for m in re.findall(rb'<channel\s+id="([^"]*)"',preamble)}
    extra=b''
    for key,entry in sorted(art.items()):
        url=valid.get(entry['png'])
        if not key.endswith('@Art') or key in present or not url or not entry.get('names'):continue
        extra+=artwork_element(key,entry,url)+b'\n'
    if extra:
        at=preamble.rfind(b'</channel>')
        if at<0:raise ValueError('missing channel preamble')
        at+=len(b'</channel>');preamble=preamble[:at]+b'\n'+extra+preamble[at:]
    out.write(preamble)
    out.write(head[cut:]);shutil.copyfileobj(src,out)

def publish(base, extras):
    stations=set(); spans=defaultdict(list); added=defaultdict(int)
    for key,a,b,node in records(base):
        if a is None: stations.add(key)
        else: spans[key].append((a,b))
    configured={x.get('xmltv_id') for x in ET.parse(public/'channels.xml').getroot()}
    if not configured or {s for s in stations if not s.endswith('@Art')}!=configured: raise ValueError('station inventory mismatch')
    with tempfile.TemporaryDirectory(dir=public.parent) as tmp:
        xml=Path(tmp)/'guide.xml'; gz=Path(tmp)/'guide.xml.gz'
        with xml.open('wb') as out:
            with base.open('rb') as src:
                copy_with_icons(src,out)
            out.seek(-64,2); tail=out.tell()
            with base.open('rb') as src:
                src.seek(-64,2); end=src.read()
            if not end.rstrip().endswith(b'</tv>'): raise ValueError('invalid guide ending')
            out.seek(tail+end.rindex(b'</tv>')); out.truncate()
            for path in extras:
                for key,a,b,node in records(path):
                    if not a or key not in stations or b<=cutoff or b>horizon: continue
                    title=(node.findtext('title') or '').strip().lower()
                    if title in ('','no information','no program information','no data','no listing','to be announced','tba'): continue
                    if any(x<b and y>a for x,y in spans[key]): continue
                    try:
                        duration=datetime.strptime(b,'%Y%m%d%H%M%S')-datetime.strptime(a,'%Y%m%d%H%M%S')
                    except ValueError: continue
                    if duration>timedelta(hours=24): continue
                    insort(spans[key],(a,b)); added[key]+=1
                    node.tail=None; out.write(ET.tostring(node,encoding='utf-8')+b'\n')
            out.write(b'</tv>\n')
        current={k for k,v in spans.items() if any(a<=clock<b for a,b in v)}
        previous={k for k,a,b,n in records(public/'guide.xml') if a and a<=clock<b}
        if len(current)<max(1,int(len(previous)*0.95)): raise ValueError('current coverage regression')
        if xml.stat().st_size>1500000000: raise ValueError('guide too large')
        for _ in records(xml): pass
        with xml.open('rb') as src,gzip.open(gz,'wb',compresslevel=6) as out: shutil.copyfileobj(src,out)
        with gzip.open(gz,'rb') as src,xml.open('rb') as chk:
            while chunk:=src.read(1048576):
                if chk.read(len(chunk))!=chunk: raise ValueError('gzip mismatch')
            if chk.read(1): raise ValueError('gzip truncated')
        print('stations',len(stations),'current',len(current),'added programmes',sum(added.values()),'stations supplemented',len(added),'CBMT additions',added.get('CBMTDT.ca@SD',0),flush=True)
        for p in (xml,gz): p.chmod(0o644)
        if '--publish' in sys.argv:
            os.replace(xml, public/xml.name); os.replace(gz, public/gz.name)

if __name__=='__main__':
    files=[Path(s) for s in sys.argv[1:] if s!='--publish']
    publish(files[0],files[1:])
