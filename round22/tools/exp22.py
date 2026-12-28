"""runs/<tag>/phys.npy, balls.npy or world.npz -> data/<name>.json, 50 or 100 frames a second. NED metres, quaternion w x y z (body to earth), rotor speeds in turns a second (ArduPilot motor order)."""
import json, numpy as np, sys; from pathlib import Path
R = lambda a, k: [round(float(x), k) for x in np.asarray(a).ravel()]
def one(tag, name, t0, t1, cols, hz=50):
    Q = np.load(f'runs/{tag}/phys.npy'); t = np.arange(t0, min(t1, Q[-1, 0]), 1/hz); i = np.clip(np.searchsorted(Q[:, 0], t), 0, len(Q)-1); q = Q[i]
    o = dict(t0=0, dt=1/hz, n=len(t), p=R(q[:, 1:4], 4), q=R(q[:, 4:8], 5), v=R(q[:, 8:11], 3), rps=R(q[:, 30:34], 1), ch={k: R(q[:, 34+c], d) for k, (c, d) in cols.items()}); return Q, o, t
def save(name, o): json.dump(o, open(f'data/{name}.json', 'w'), separators=(',', ':')); print(name, o['n'], 'frames', Path(f'data/{name}.json').stat().st_size//1000, 'kB', o.get('ev'))
def train(tag, name):
    Q = np.load(f'runs/{tag}/phys.npy'); a = Q[np.where(Q[:, 34] > -900)[0][0], 0]; Q, o, t = one(tag, name, a-2, a+9, dict(x=(0, 3), gap=(2, 3), hit=(3, 0))); h = np.where(Q[:, 37] > 0)[0]
    if len(h) and h[0] and 'c' not in tag: o['ev'] = dict(train=2., hit=round(float(Q[h[0], 0]-a+2), 3))
    else: o['ev'] = dict(train=2.)
    save(name, o)
def strap(tag, name):
    Q = np.load(f'runs/{tag}/phys.npy'); st = Q[:, 37]; f = lambda s: Q[np.where(st == s)[0][0], 0]; a = f(1)-1; Q, o, t = one(tag, name, a, f(3)+4, dict(bn=(0, 4), be=(1, 4), bd=(2, 4), st=(3, 0), rf=(4, 4), rr=(5, 4), T=(6, 1), plug=(7, 2)), 100); o['ev'] = {k: round(float(f(s)-a), 3) for k, s in (('loose', 1), ('off', 2), ('out', 3))}; save(name, o)
def balls(tag, name, n, t1):
    B = np.load(f'runs/{tag}/balls.npy'); NB = 170; X = B[:, 2:2+3*NB].reshape(len(B), NB, 3); L = B[:, 2+3*NB:]; a = B[np.where(L.max(1) > 0)[0][0], 0]-.5; Q, o, t = one(tag, name, a, a+t1, dict(hits=(0, 0)), 100); i = np.clip(np.searchsorted(B[:, 0], t), 0, len(B)-1); m = n+(1 if n == 100 else 0); o['balls'] = m; o['b'] = R(X[i][:, :m], 3); o['live'] = ''.join(str(int(x)) for x in L[i][:, :m].ravel())
    near = np.load(f'runs/{tag}/near.npy')[:n]; h = np.where(Q[:, 34] > 0)[0]; o['ev'] = dict(near=R(near, 3), hit=round(float(Q[h[0], 0]-a), 3) if len(h) else None); save(name, o)
def swarm(tag, name):
    Z = np.load(f'runs/{tag}/world.npz'); I = json.load(open(f'runs/{tag}/info.json')); rec = Z['rec']; n = int(Z['n']); a = I['toff']-1.5; t = np.arange(a, min(a+11.5, rec[-1, 0]), 1/50); i = np.clip(np.searchsorted(rec[:, 0], t), 0, len(rec)-1); r = rec[i]; ev = Z['ev']; ev = ev[(ev[:, 0] > a) & (ev[:, 0] < a+11.5)]; ev[:, 0] -= a
    o = dict(t0=0, dt=.02, n=len(t), drones=n, p=R(r[:, 1:1+3*n], 3), q=R(r[:, 1+3*n:1+7*n], 4), rps=R(r[:, 1+7*n:1+11*n], 0), dead=''.join(str(int(x)) for x in r[:, 1+11*n:].ravel()), hits=[R(e, 3) for e in ev], ev=dict(off=1.5, touches=len(ev))); save(name, o)
train('tr_a', 'train_stock'); train('tr_b', 'train_speed'); train('tr_c', 'train_lean'); strap('st_b', 'strap'); balls('bb_1', 'balls_1', 1, 3.5); balls('bb_5', 'balls_5', 5, 3.5); balls('bb_20', 'balls_20', 20, 4.5); balls('bb_100', 'balls_100', 100, 21)
swarm('do_p3', 'domino_far'); swarm('do_p2', 'domino_mid'); swarm('do_p1', 'domino_close')
