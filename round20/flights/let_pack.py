"""All letter flights in one file for the page: layout from the spec, 50 Hz tracks from 'go' on."""
import json, pickle, sys, math, numpy as np
from let_gen import L, R, U, motors
S = {o[0]: o for o in pickle.load(open(R/'data/let/specs.pkl', 'rb'))}; S['I'] = pickle.load(open(R/'data/let/I.pkl', 'rb')); out = {}
for c, o in S.items():
    f = json.load(open(R/f'data/let/{c}.json')); go = next(m[0] for m in f['marks'] if m[1] == 'go'); s = round((go - f['t0'])/.02); n = len(f['p'])//3 - s; d = o[1]; M = motors(L[c], 7 if c == 'I' else 12); mx = np.array(M).mean(0)
    P = np.array(f['p']).reshape(-1, 3)[s:]; P[:, :2] -= P[0, :2]; q = np.array(f['q']).reshape(-1, 4)[s:]; k = 2; lift = int(np.argmax(P[:, 2] > .02))
    out[c] = dict(lift=lift*.02, st=[[[round(((x - mx[0])*U), 4), round((y - mx[1])*U, 4)] for x, y in st] for st in L[c]], m=[[round(m['position_m'][0], 4), round(-m['position_m'][1], 4), 0, 1 if m['spin'] == 'ccw' else -1] for m in d['motors']], kg=round(d['mass']['min_kg'], 2),
        p=np.round(P[::k]*1000).astype(int).ravel().tolist(), q=np.round(q[::k]*10000).astype(int).ravel().tolist(), r=[np.round(np.array(f['ch'][f'm{j+1}'])[s::10]).astype(int).tolist() for j in range(len(d['motors']))], marks=[[round(t-go, 2), x] for t, x in f['marks']])
    up = 1-2*(q[:, 0]**2+q[:, 1]**2); print(c, 'lift %.2f' % (lift*.02), 'peak %.2f' % P[:, 2].max(), 'min up %.2f' % up[:1600].min(), 'drift %.2f' % np.abs(P[300:900, :2]).max(), 'n', len(d['motors']), 'share', *(np.round(np.array([np.mean(np.array(f['ch'][f'm{j+1}'])[s+350:s+430])**2 for j in range(len(d['motors']))])/sum(np.mean(np.array(f['ch'][f'm{j+1}'])[s+350:s+430])**2 for j in range(len(d['motors'])))*100).astype(int)) if c != 'I' else '')
json.dump(out, open(R/'data/let.json', 'w'), separators=(',', ':'))
