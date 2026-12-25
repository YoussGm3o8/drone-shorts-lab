"""Every drop of runs/odds_<w><k> on one clock -> data/odds_<w><k>.json (t=0 is the moment the motor quits, 50 Hz)"""
import sys, json; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / 'lib10')); import logtrack as L, numpy as np
tag = sys.argv[1]; out = []
for f in sorted((R / 'runs' / tag / 'logs').glob('0*.BIN')):
    D = L.read(str(f), extra=('RCOU',)); T = L.track(D); m = D['MSG']; hit = [t for t, x in m if 'Hit ground' in x]
    if not hit: print(f.name, 'no hit'); continue
    rc = D['RCOU']; w = np.vstack([rc[f'C{i}'] for i in (1, 2, 3, 4)]); tt = np.arange(hit[0] - 9, hit[0], .02); P = T.pos(tt); 
    rel = [t for t, x in m if 'arachute' in x and 'eleased' in x]
    # the motor quits: attitude leaves level
    q = T.rot(tt); tilt = np.degrees(np.arccos(np.clip(q.as_matrix()[:, 2, 2], -1, 1))); k = np.argmax(tilt > 4); tf = tt[k] - .12
    t2 = tf + np.arange(-3, 9, .02); t2 = t2[t2 < T.t[-1]]; r = lambda a, n: [round(float(x), n) for x in np.asarray(a).ravel()]
    out.append(dict(t0=-3, dt=.02, p=r(T.pos(t2), 3), q=r(T.rot(t2).as_quat(), 4), ch={f'm{i}': r(np.interp(t2, rc['t'], rc[f'C{i}']), 0) for i in (1, 2, 3, 4)}, hit=round(hit[0] - tf, 3), rel=round(rel[0] - tf, 3) if rel else None, v=[x for t, x in m if 'Hit ground' in x][0], marks=[]))
    print(f.name, 'hit', out[-1]['hit'], 'rel', out[-1]['rel'], out[-1]['v'], 'h', round(float(T.pos(np.array([tf]))[0][2]), 2), 'xy', T.pos(np.array([tf]))[0][:2].round(2))
json.dump(out, open(R / 'data' / f'{tag}.json', 'w'), separators=(',', ':'))
