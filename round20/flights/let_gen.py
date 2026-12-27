"""26 drones, one for each letter: the motors sit along the strokes, 6 inch props. ArduMorph works out mixer, gains and filters for each one.
python let_gen.py -> data/let/specs.pkl"""
import math, pickle, sys
from am import *
# strokes in a box 0..4 wide, 0..6 high (x right, y up). m = motor places along them
L = {
 'A': [[(0,0),(2,6),(4,0)],[(.8,2.2),(3.2,2.2)]], 'B': [[(0,0),(0,6),(2.6,6),(3.7,5.2),(3.7,3.9),(2.6,3.1),(0,3.1)],[(2.6,3.1),(4,2.3),(4,.9),(2.8,0),(0,0)]],
 'C': [[(4,5),(2.9,6),(1.1,6),(0,4.8),(0,1.2),(1.1,0),(2.9,0),(4,1)]], 'D': [[(0,0),(0,6),(2.2,6),(4,4.4),(4,1.6),(2.2,0),(0,0)]],
 'E': [[(4,6),(0,6),(0,0),(4,0)],[(0,3),(3.2,3)]], 'F': [[(4,6),(0,6),(0,0)],[(0,3.1),(3.2,3.1)]],
 'G': [[(4,5),(2.9,6),(1.1,6),(0,4.8),(0,1.2),(1.1,0),(2.9,0),(4,1),(4,2.7),(2.4,2.7)]], 'H': [[(0,0),(0,6)],[(4,0),(4,6)],[(0,3),(4,3)]],
 'I': [[(2,0),(2,6)]], 'J': [[(3.6,6),(3.6,1.4),(2.5,0),(1.1,0),(0,1.2)]], 'K': [[(0,0),(0,6)],[(4,6),(0,2.4)],[(1.4,3.6),(4,0)]],
 'L': [[(0,6),(0,0),(3.8,0)]], 'M': [[(0,0),(0,6),(2.3,2.6),(4.6,6),(4.6,0)]], 'N': [[(0,0),(0,6),(4,0),(4,6)]],
 'O': [[(1.2,0),(0,1.3),(0,4.7),(1.2,6),(3,6),(4.2,4.7),(4.2,1.3),(3,0),(1.2,0)]], 'P': [[(0,0),(0,6),(2.7,6),(4,5.2),(4,3.7),(2.7,2.8),(0,2.8)]],
 'Q': [[(1.2,0),(0,1.3),(0,4.7),(1.2,6),(3,6),(4.2,4.7),(4.2,1.3),(3,0),(1.2,0)],[(2.6,1.7),(4.5,-.5)]], 'R': [[(0,0),(0,6),(2.7,6),(4,5.2),(4,3.8),(2.7,3),(0,3)],[(2,3),(4,0)]],
 'S': [[(4,5.1),(2.9,6),(1.1,6),(0,5.1),(0,3.9),(1.1,3.1),(2.9,2.9),(4,2.1),(4,.9),(2.9,0),(1.1,0),(0,.9)]], 'T': [[(0,6),(4.2,6)],[(2.1,6),(2.1,0)]],
 'U': [[(0,6),(0,1.4),(1.2,0),(2.9,0),(4.1,1.4),(4.1,6)]], 'V': [[(0,6),(2.1,0),(4.2,6)]], 'W': [[(0,6),(1.3,0),(2.7,4),(4.1,0),(5.4,6)]],
 'X': [[(0,0),(4,6)],[(0,6),(4,0)]], 'Y': [[(0,6),(2.1,3),(4.2,6)],[(2.1,3),(2.1,0)]], 'Z': [[(0,6),(4,6),(0,0),(4,0)]],
 '1': [[(2,0),(2,6)],[(.6,6),(3.4,6)],[(.6,0),(3.4,0)]]}   # '1' = the I with serifs
U = .20; PROP = 6; D = PROP*.0254; GAP = 1.10*D
def pts(st):   # places every 1 cm along a stroke, corners first
    P = []
    for a, b in zip(st, st[1:]):
        n = max(1, int(math.dist(a, b)*U/.01))
        for i in range(n+1): P.append((a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n))
    return P
def motors(strokes, nmax=12):
    """ends and corners first, then the biggest hole each time, never closer than GAP"""
    al = [p for s in strokes for p in pts(s)]; key = [s[0] for s in strokes] + [s[-1] for s in strokes] + [p for s in strokes for p in s[1:-1]]; M = []
    d = lambda p, q: math.dist(p, q)*U
    for p in key:
        if len(M) < nmax and all(d(p, q) >= GAP for q in M): M.append(p)
    while len(M) < nmax:
        p = max(al, key=lambda p: min(d(p, q) for q in M)); 
        if min(d(p, q) for q in M) < GAP: break
        M.append(p)
    for _ in range(200):   # spread them out evenly along the strokes
        for i in range(len(M)):
            if M[i] in key[:2*len(strokes)]: continue
            o = M[:i]+M[i+1:]; near = [p for p in al if math.dist(p, M[i]) < .16]; M[i] = max(near, key=lambda p: sorted(math.dist(p, q) for q in o)[0] + .3*sorted(math.dist(p, q) for q in o)[1])
    return M
def spins(P):
    'alternate along the nearest-neighbour graph and choose the split with the least yaw torque and the most yaw authority'
    n = len(P); best = None; r = np.random.default_rng(1)
    for _ in range(4000):
        s = np.array([1]*(n//2) + [-1]*(n-n//2)); r.shuffle(s); A = np.c_[P, np.ones(n)]; c = np.linalg.lstsq(A, s, rcond=None)[0]; res = s - A @ c; q = float(res @ res) - 3*abs(float(s.sum()))*(n % 2 == 0)
        if best is None or q > best[0]+1e-9: best = (q, s.copy())
    return best[1]
def one(ch):
    M = np.array(motors(L[ch]))*U; m0 = M.mean(0); P = np.c_[M[:, 1]-m0[1], M[:, 0]-m0[0]]   # x forward = up the letter, y right
    s = spins(P); n = len(P); kg = .16*n + .35
    d = {'name': 'letter_'+ch, 'mass': {'min_kg': kg, 'max_kg': kg*1.02, 'body_size_m': [.5, .3, .05], 'payload_position_m': [0, 0, .03], 'payload_size_m': [.05, .05, .03]},
         'battery': {'cells': 4, 'mass_kg': .22+.02*n, 'position_m': [0., 0., .03], 'size_m': [.12, .045, .04]}, 'motor': {'kv': 1700, 'stator_diameter_mm': 23, 'stator_height_mm': 6}, 'prop': {'diameter_in': PROP, 'pitch_in': 4, 'blades': 2}, 'esc': {'telemetry': False},
         'motors': [{'position_m': [round(float(p[0]), 4), round(float(p[1]), 4), 0.], 'spin': 'ccw' if k > 0 else 'cw'} for p, k in zip(P, s)]}
    try: p = predict(parse_spec(d))
    except Exception as e: return ch, d, None, None, None, f'{type(e).__name__}: {e}'
    return ch, d, p.vehicle, p.values, p.script, list(getattr(p, 'warnings', []))
if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool(3) as po: out = po.map(one, list(L), chunksize=1)
    (R/'data/let').mkdir(parents=True, exist_ok=True); pickle.dump(out, open(R/'data/let/specs.pkl', 'wb'))
    for o in out:
        v = o[2]; P = np.array([m['position_m'][:2] for m in o[1]['motors']]); print(o[0], len(P), 'min gap %.2f D' % (min(math.dist(a, b) for i, a in enumerate(P) for b in P[:i])/D), 'ka', None if v is None else [round(float(x), 1) for x in v.min.ka], o[5] if v is None else '; '.join(str(w)[:140] for w in o[5]))
