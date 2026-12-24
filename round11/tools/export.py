"""runs/<tag>/flight.BIN -> data/<tag>.json (50 Hz track the browser can read).
python tools/export.py <tag> [t0 t1] [--ch TYPE.FIELD=name ...]"""
import sys, json; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R.parent / 'round9/lib9'))
import logtrack as L, numpy as np
def export(tag, t0=None, t1=None, ch=(), src=None, dt=.02):
    types = {c.split('=')[0].split('.')[0] for c in ch}
    D = L.read(str(R / 'runs' / (src or tag) / 'flight.BIN'), extra=tuple(types)); T = L.track(D)
    t0 = T.t[0] if t0 is None else t0; t1 = T.t[-1] if t1 is None else min(t1, T.t[-1]); tt = np.arange(t0, t1, dt)
    q = T.rot(tt).as_quat(); r = lambda a, k: [round(float(x), k) for x in np.asarray(a).ravel()]
    m = [(t, x) for t, x in D.get('MSG', [])] + [(t, f'MODE {x}') for t, x in D.get('MODE', [])]
    o = dict(t0=float(t0), dt=dt, p=r(T.pos(tt), 3), q=r(q, 4), ch={}, marks=[[round(t, 3), x] for t, x in sorted(m) if t0 - 5 <= t <= t1])
    for c in ch:
        a, n = c.split('='); ty, f = a.split('.'); o['ch'][n] = r(np.interp(tt, D[ty]['t'], D[ty][f]), 3)
    (R / 'data').mkdir(exist_ok=True); json.dump(o, open(R / 'data' / f'{tag}.json', 'w'), separators=(',', ':')); print(tag, round(t0, 1), round(t1, 1), len(tt)); return o
if __name__ == '__main__':
    a = sys.argv[1:]; ch = []
    if '--ch' in a: i = a.index('--ch'); ch = a[i + 1:]; a = a[:i]
    export(a[0], *map(float, a[1:3]), ch=ch)
