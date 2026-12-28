"""The toy bear was too tall for two cabs: its ears and headset went through the buggy's roof and the helicopter's glass.
It also takes off the dizzy spiral eyes, which are only for a crash and are hidden in the old engine.
python tools/fitbear.py            after getmodel.mjs made models/buggy.json, heli.json or tractor.json. Safe to run twice."""
import base64, gzip, json; from pathlib import Path
R = Path(__file__).resolve().parents[1] / 'models'; from math import sin, cos
#         seat position          size   how far the arms reach down and in, so the paws stay on the wheel or stick
FIT = {'buggy': ((-.040, 0, .034), .70, .16, .30), 'heli': ((.058, 0, -.074), .82, None, None), 'tractor': (None, None, None, None)}
def quat(ry, rz): a, b, c, d = sin(ry / 2), cos(ry / 2), sin(rz / 2), cos(rz / 2); return [a * c, a * d, b * c, b * d]   # turn about y, then z, xyzw
for n, (p, s, ry, rz) in FIT.items():
    f = R / (n + '.json'); g = R / (n + '.json.gz')
    if not (f.exists() or g.exists()): continue
    d = json.loads(f.read_bytes() if f.exists() else gzip.decompress(g.read_bytes())); N = d['nodes']; i = next(k for k, x in enumerate(N) if x['name'] == 'ted'); kids = lambda k: [j for j, x in enumerate(N) if x['par'] == k]
    if p: N[i]['trs'] = [list(p), [0, 0, 0, 1], [s] * 3]
    head = next(k for k in kids(i) if 'pos' not in N[k] and abs(N[k]['trs'][0][1]) < .01); eyes = [k for k in kids(head) if 'pos' not in N[k]][1]; st = [eyes]   # head > [open eyes, dizzy eyes]
    while st: k = st.pop(); st += kids(k); [N[k].pop(z, None) for z in ('pos', 'nor', 'uv', 'idx', 'col')]
    if ry is not None:
        for x in N:
            if x['par'] == i and 'pos' not in x and abs(x['trs'][0][1]) > .04: x['trs'][1] = quat(ry, -rz if x['trs'][0][1] > 0 else rz)
    o = json.dumps(d, separators=(',', ':')).encode()
    if f.exists(): f.write_bytes(o)
    if g.exists(): g.write_bytes(gzip.compress(o, 9, mtime=0))
    print(n, 'bear fitted')
