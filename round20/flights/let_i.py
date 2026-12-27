"""The I: every motor in one line, so ArduMorph refuses it. Here the motors zigzag by 1 mm so the mixer has something to divide by; the plant then flies it with that 1 mm of leverage."""
import pickle
from let_gen import *
out = pickle.load(open(R/'data/let/specs.pkl', 'rb')); d = next(o for o in out if o[0] == 'I')[1]
M = motors(L['I'], 7); x = np.array([m[1] for m in M])*U; x -= x.mean(); n = len(x); o = np.argsort(x); kg = .16*n+.35; d['mass']['min_kg'] = kg; d['mass']['max_kg'] = kg*1.02; d['battery']['mass_kg'] = .22+.02*n
d['motors'] = [{'position_m': [float(x[i]), .001*(1 if k in (0, 3, 4) else -1) if True else 0, 0.], 'spin': 'ccw' if k % 2 else 'cw'} for k, i in enumerate(o)]
try:
    p = predict(parse_spec(d)); print('ok', p.vehicle.min.ka, p.vehicle.min.sat); print({k: v for k, v in p.values.items() if 'RAT_RLL' in k or 'ANG_RLL' in k}); print(p.script[:3000])
    pickle.dump(('I', d, p.vehicle, p.values, p.script, []), open(R/'data/let/I.pkl', 'wb'))
except Exception as e: print(type(e).__name__, e)
