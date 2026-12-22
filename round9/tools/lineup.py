"""Model check: every round 9 rig in a row on the ground, a slow dolly past them."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
import r9, numpy as np, kit, vehicles as V
from scipy.spatial.transform import Rotation as Rot
from kit import Shot
sh = kit.Short('r9_lineup', 'day', hfov=0.8)
X = {'heli': 0, 'sailboat': 3, 'blimp': 6, 'balancebot': 8, 'tailsitter': 10, 'rov': 12.5, 'rover': 14.5}
Z = {'heli': 0.25, 'sailboat': 0.5, 'blimp': 0.6, 'balancebot': 0.05, 'tailsitter': 0.6, 'rov': 0.15, 'rover': 0.0}
def cam(ts):
    n = len(ts); s = np.linspace(0, 1, n); x = -1 + 16 * s
    return np.c_[x, -4.5 + 0 * s, 1.6 + 0 * s], np.c_[x + 0.5, np.zeros(n), 0.4 + 0 * s]
sh.add(Shot([(0, 10, 1.0)], cam))
ts = sh.all_ts(); n = len(ts); models = []; ents = {}
for k, f in V.BUILDERS.items():
    r = f(); models += r.models(k)
    P = np.tile([X[k], 0, Z[k]], (n, 1)); Rb = Rot.from_euler('z', np.full((n, 1), -0.6))
    ang = {p: ts * 20 for p in r.parts if p not in ('base', 'sail', 'rudder') and not p.startswith('fin')}
    ang.update({p: 0.4 * np.sin(ts * 6) for p in r.parts if p.startswith('fin')}); ang['sail'] = np.full(n, 0.5)
    ents.update(r.entries(k, P, Rb, ang))
sh.render(models, ents)
def draw(i, sh): return sh.base(i)
kit.contact(sh, draw, frames=[0, 60, 120, 180, 240, 290], path='/tmp/lineup.jpg', cols=3, wd=420)
