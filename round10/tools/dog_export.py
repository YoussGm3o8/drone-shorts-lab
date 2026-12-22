"""runs/<tag>/dog.json (what the physics saw, 50 Hz) -> data/dog.json, starting at a given second: python tools/dog_export.py dog3 48"""
import json, sys; from pathlib import Path
R = Path(__file__).resolve().parents[1]; d = json.load(open(R / 'runs' / sys.argv[1] / 'dog.json')); t0 = float(sys.argv[2])
rnd = lambda x: round(x, 4) if isinstance(x, float) else [rnd(y) for y in x] if isinstance(x, list) else x
d['rows'] = [[round(r[0] - t0, 3)] + [rnd(x) for x in r[1:]] for r in d['rows'] if r[0] >= t0 - 1e-6]
json.dump(d, open(sys.argv[3] if len(sys.argv) > 3 else R / 'data/dog.json', 'w'), separators=(',', ':')); print(len(d['rows']), 'rows')
