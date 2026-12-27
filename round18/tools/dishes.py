"""What happens to the plates: rigid dishes on a tablecloth that is pulled the way the drone pulled it (runs/<tag>/phys.npy).  python tools/dishes.py cloth0|cloth1 -> data/<tag>_dishes.json
x = the way the drone goes, table edge at x = 0, table top at z = .76 (the cloth is a 3 mm slab that slides out from under them)"""
import sys, json, numpy as np, pybullet as p; tag = sys.argv[1]; TOP, TL, OV, MU, H = .76, 2.4, .30, .22, .003
P = np.load(f'runs/{tag}/phys.npy'); t = P[:, 0]; pull = P[:, 41]; j = np.where(pull > .002)[0][0]; T0 = t[j]; f = lambda s: float(np.interp(T0+s, t, pull)); on = np.interp
off = t[np.where(P[:, 42] < .5)[0][0]]-T0; DUR = 3.2; hz = 1000; dt = 1/hz
p.connect(p.DIRECT); p.setGravity(0, 0, -9.80665); p.setTimeStep(dt); p.setPhysicsEngineParameter(numSolverIterations=80, enableConeFriction=1)
box = lambda h, m, pos: p.createMultiBody(m, p.createCollisionShape(p.GEOM_BOX, halfExtents=h), basePosition=pos)
g = box([20, 20, .5], 0, [0, 0, -.5]); p.changeDynamics(g, -1, lateralFriction=2.2, restitution=.35); tb = box([TL/2, .45, .02], 0, [-TL/2, 0, TOP-.02-H]); p.changeDynamics(tb, -1, lateralFriction=1.6)
SL = (TL+OV)/2; sl = box([SL, .45, H/2], 0, [-SL, 0, TOP-H/2]); p.changeDynamics(sl, -1, lateralFriction=1.0)
def comp(parts, m, pos, com=None):
    a = dict(shapeTypes=[], radii=[], lengths=[], halfExtents=[], collisionFramePositions=[]); z0 = com
    for r, h, z in parts: a['shapeTypes'].append(p.GEOM_CYLINDER); a['radii'].append(r); a['lengths'].append(h); a['halfExtents'].append([0, 0, 0]); a['collisionFramePositions'].append([0, 0, z+h/2-z0])
    c = p.createCollisionShapeArray(**a); b = p.createMultiBody(m, c, basePosition=[pos[0], pos[1], TOP+pos[2]+z0+.0005]); p.changeDynamics(b, -1, lateralFriction=MU, rollingFriction=.0006, spinningFriction=.0006, restitution=.08, linearDamping=0, angularDamping=.02); return b
B = []; add = lambda n, parts, m, x, y, z, com: B.append((n, comp(parts, m, (x, y, z), com), com))
for x in (-.42, -1.2, -1.98):
    for s in (1, -1):
        y = s*.27; add('plate', [(.085, .006, 0), (.135, .014, .006)], .55, x, y, 0, .010); add('bowl', [(.045, .006, 0), (.078, .045, .006)], .30, x, y, .020, .026)
        add('glass', [(.036, .004, 0), (.006, .085, .004), (.040, .10, .089)], .28, x+.19, y-s*.10, 0, .092)
add('cake', [(.075, .010, 0), (.018, .08, .010), (.155, .012, .090), (.130, .13, .102)], 1.7, -1.2, 0, 0, .13)
add('teapot', [(.060, .010, 0), (.085, .11, .010), (.04, .03, .12)], 1.1, -.78, 0.02, 0, .06); add('candle', [(.065, .012, 0), (.013, .20, .012), (.012, .17, .212)], .9, -1.62, -.02, 0, .10); add('candle', [(.065, .012, 0), (.013, .20, .012), (.012, .17, .212)], .9, -.40, .0, 0, .10)
add('fruit', [(.06, .01, 0), (.13, .08, .01)], 1.0, -2.05, 0, 0, .05)
ids = [b for _, b, _ in B]; id2 = {b: i for i, b in enumerate(ids)}; tt = []; R = []; hits = []; last = {}; seen = set()
for k in range(500): p.stepSimulation()                    # settle
for b in ids: p.resetBaseVelocity(b, [0, 0, 0], [0, 0, 0])
n = int(DUR*hz); gone = False
for k in range(n):
    s = k*dt-.1; x = f(s) if s > 0 else 0.; v = (f(s+dt)-f(s))/dt if s > 0 else 0.
    if s > off+.02 and not gone: gone = True; p.resetBasePositionAndOrientation(sl, [0, 0, -5], [0, 0, 0, 1]); p.resetBaseVelocity(sl, [0, 0, 0])
    if not gone: p.resetBasePositionAndOrientation(sl, [-SL+x, 0, TOP-H/2], [0, 0, 0, 1]); p.resetBaseVelocity(sl, [v, 0, 0])
    if k % 5 == 0: tt.append(round(s, 4)); R.append([[*q[0], *q[1]] for q in map(p.getBasePositionAndOrientation, ids)])
    p.stepSimulation()
    for b in ids:
        for c in p.getContactPoints(b):
            F = c[9]
            if F*dt > .05 and s-last.get(b, -9) > .08: last[b] = s; hits.append([round(s, 3), id2[b], 'floor' if c[2] == g else 'table' if c[2] in (tb, sl) else 'dish', round(F*dt, 3)])
R = np.array(R); print(tag, 'cloth out after', round(off, 3), R.shape)
for i, (nm, _, com) in enumerate(B): a, b = R[0, i], R[-1, i]; w = 1-2*(b[3]**2+b[4]**2); print(nm, i, 'start x', a[0].round(2), 'moved', (b[:2]-a[:2]).round(3), 'z', b[2].round(2), 'upright', w.round(2))
print(len(hits), [h for h in hits if h[2] == 'floor'][:14])
json.dump(dict(names=[n for n, *_ in B], com=[c for *_, c in B], t=tt, off=round(off, 4), T0=float(T0), R=[round(float(x), 4) for x in R.ravel()], hits=hits), open(f'data/{tag}_dishes.json', 'w'), separators=(',', ':'))
