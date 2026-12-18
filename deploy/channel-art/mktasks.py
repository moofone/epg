import json,sys,pathlib
here=pathlib.Path(__file__).parent
def complete(p):
    try: return len(json.load(open(p))) >= len(json.load(open(here/'batches'/p.name)))
    except Exception: return False
done={p.stem for p in (here/'results').glob('*.json') if complete(p)}
todo=[p.stem for p in sorted((here/'batches').glob('*.json')) if p.stem not in done][:int(sys.argv[1]) if len(sys.argv)>1 else 16]
ROOT = str(pathlib.Path(__file__).resolve().parent)
print(json.dumps([{'agent':'orchestrator','model':'muse-code/muse-ember-1.1','cwd':'~/dev/git/wt/Plozz/channel-art-exhaust','label':'art-'+n,'task':f'Research task (not code); do it yourself, never delegate. Do not modify this checkout. Follow {ROOT}/BRIEF.md exactly for batch NN={n} (input ROOT/batches/{n}.json, output ROOT/results/{n}.json, files in ROOT/staging/). Do not stop until results/{n}.json is complete.'} for n in todo]))
