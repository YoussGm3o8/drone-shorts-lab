"""100 multirotors with the motors in random places: 4 to 9 motors anywhere in a circle, random propellers (3 to 24 in), spins shuffled.
The sizing laws are ArduMorph's own surrogate.sample_spec; only the motor layout is new. Drones that ArduMorph refuses are thrown away and counted."""
import json, math, sys, pickle
from multiprocessing import Pool
from am import *
from ardumorph import surrogate
def layout(r, d):
    n = int(r.choice([4, 5, 6, 7, 8, 9], p=[.26, .2, .2, .14, .12, .08])); R0 = d*(.62*math.sqrt(n)+.25)
    for _ in range(4000):
        P = []
        for _ in range(400):
            a, q = r.uniform(0, 2*math.pi), R0*math.sqrt(r.uniform(.02, 1)); p = np.array([q*math.cos(a), q*math.sin(a)])
            if all(np.hypot(*(p-o)) > 1.12*d for o in P): P.append(p)
            if len(P) == n: break
        if len(P) == n: break
        R0 *= 1.01
    P = np.array(P); P -= P.mean(0); s = ['ccw', 'cw']*(n//2) + (['ccw'] if n % 2 else []); r.shuffle(s); return P, s
def one(seed):
    r = np.random.default_rng(777000+seed)
    while True:
        d = surrogate.sample_spec(r); D = d['prop']['diameter_in']
        if 3 <= D <= 24: break
    P, s = layout(r, D*.0254); n0 = len(d['motors']); k = len(P)/n0
    d['motors'] = [{'position_m': [float(p[0]), float(p[1]), float(r.uniform(-.06, .06)*D*.0254*2)], 'spin': str(q)} for p, q in zip(P, s)]
    m = d['mass']; m['min_kg'] *= k; m['max_kg'] = m['min_kg']*1.02; d['battery']['mass_kg'] *= k; arm = float(np.hypot(*P.T).mean()); m['body_size_m'] = [arm*.55, arm*.4, arm*.18]; m['payload_position_m'] = [0, 0, .1*arm]; m['payload_size_m'] = [.1*arm]*3
    d['battery']['position_m'] = [float(r.uniform(-.08, .08)*arm), 0., 0.]; b = np.array([3, 1.2, 1.]); d['battery']['size_m'] = (b*(d['battery']['mass_kg']/2000/3.6)**(1/3)).tolist()
    d['name'] = f'r{seed}'
    try: p = predict(parse_spec(d))
    except Exception as e: return seed, d, None, None, None, type(e).__name__ + ': ' + str(e)[:160]
    return seed, d, p.vehicle, p.values, p.script, [w for w in getattr(p, 'warnings', [])]
if __name__ == '__main__':
    N = int(sys.argv[1]); 
    with Pool(4) as po: out = po.map(one, range(N), chunksize=1)
    ok = [o for o in out if o[2] is not None]; bad = [o for o in out if o[2] is None]; print(len(ok), 'ok', len(bad), 'refused')
    for b in bad: print(b[0], len(b[1]['motors']), round(b[1]['prop']['diameter_in'], 1), b[5])
    pickle.dump(out, open(R/'data/rnd/specs.pkl', 'wb'))
