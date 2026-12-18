"""Provider corpora in the offline replay harness, configured locally (not committed).

ref/providers.json: [{"label": "provider-a", "corpus": "<corpus file stem>", "prefix": "<replay output prefix>"}, ...]
"corpus" is the harness corpus file (<corpus>.json, sim-<corpus>.json); "prefix" prefixes its replay outputs
(<prefix>exhaust-after.json, <prefix>exhaust-matches.json, ...). The first provider normally has prefix ''.
"""
import json, pathlib
_cfg = pathlib.Path(__file__).parent / 'ref' / 'providers.json'
PROVIDERS = json.load(open(_cfg)) if _cfg.exists() else [dict(label='provider-a', corpus='data', prefix='')]
CORPORA = [p['corpus'] for p in PROVIDERS]
PREFIXES = [p['prefix'] for p in PROVIDERS]
