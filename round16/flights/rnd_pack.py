"""Packs the 200 random-drone flights into one small file for the page: 25 Hz, millimetres, quaternions * 10000, plus each drone's layout."""
import json, math, pickle, sys, numpy as np
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R/'flights')); L = [o for o in pickle.load(open(R/'data/rnd/specs.pkl', 'rb')) if o[2] is not None][:100]
def ok(o):  # flying: near the 4 m it was told, level, in place, for the last seconds
    p = np.array(o['p']).reshape(-1, 3); q = np.array(o['q']).reshape(-1, 4); n = len(p)//2; k = slice(int(20/.02), int(26.4/.02)); u = 1 - 2*(q[:, 0]**2 + q[:, 1]**2)
    return bool(abs(p[k, 2] - 4).max() < .8 and u[k].min() > .9 and np.abs(p[k, :2] - p[k, :2].mean(0)).max() < 1.5 and np.abs(p[k, :2]).max() < 4)
out = []
for i, o in enumerate(L):
    d = o[1]; e = {'prop': round(d['prop']['diameter_in']*.0254/2, 4), 'blades': d['prop'].get('blades', 2), 'kg': round(d['mass']['min_kg'], 3), 'm': [[round(x, 4) for x in m['position_m']] + [1 if m['spin'] == 'ccw' else -1] for m in d['motors']], 'body': d['mass']['body_size_m'], 'bat': [d['battery']['position_m'], d['battery']['size_m']]}
    for k in ('am', 'stock'):
        f = json.load(open(R/f'data/rnd/{k}{i:03d}.json')); g = next(m[0] for m in f['marks'] if m[1] == 'go'); s = max(0, round((g - f['t0'])/.02)); p = np.array(f['p']).reshape(-1, 3)[s::2][:675]; q = np.array(f['q']).reshape(-1, 4)[s::2][:675]
        p[:, :2] -= p[0, :2]; e[k] = {'p': np.round(p*1000).astype(int).ravel().tolist(), 'q': np.round(q*10000).astype(int).ravel().tolist(), 'ok': ok(f), 'r': [np.round(np.array(f['ch'][f'm{j+1}'])[s::8][:169]).astype(int).tolist() for j in range(len(d['motors']))]}
    out.append(e)
json.dump(out, open(R/'data/rnd.json', 'w'), separators=(',', ':'))
for k in ('am', 'stock'): print(k, sum(e[k]['ok'] for e in out), [i for i, e in enumerate(out) if not e[k]['ok']], {len(e[k]['p']) for e in out})
S = [max(math.hypot(*m[:2]) for m in e['m']) + e['prop'] for e in out]; print('radius with props', sorted(round(s, 2) for s in S)[::9], max(S)); print('blades', {e['blades'] for e in out}); print('z range', min(m[2] for e in out for m in e['m']), max(m[2] for e in out for m in e['m'])); print([(i, len(e['m']), round(S[i], 2)) for i, e in enumerate(out)][:0])
r = np.array([max(max(x) for x in e['am']['r']) for e in out]); print('rotor', r.min(), r.max())
