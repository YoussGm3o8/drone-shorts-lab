"""runs/trk_plane + runs/trk_ant -> data/tracker.json: the plane's track with the antenna's own pointing angles on the same clock (offset found from positions)."""
import json, sys, numpy as np; from pathlib import Path; R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / 'tools')); sys.argv = ['x', '100000']
from ant_err import T, a, b, el, err, off
import export; o = export.export('tracker', 28, None, ['ARSP.Airspeed=as', 'RCOU.C1=ail', 'RCOU.C2=ele', 'RCOU.C4=rud', 'RCOU.C3=thr'], src='trk_plane')
t = o['t0'] + .02 * np.arange(len(o['p']) // 3); f = lambda y: [round(float(v), 2) for v in np.interp(t, T, y)]; u = lambda y: np.degrees(np.unwrap(np.radians(y)))
o['ch'] |= dict(ayaw=f(u(a[:, 2])), apit=f(a[:, 4]), err=f(err)); o['home'] = [0, 150, 0]; json.dump(o, open(R / 'data/tracker.json', 'w'), separators=(',', ':')); print(len(t), 'max err', max(o['ch']['err']))
