"""turntable check of the ArduMorph aerobatic plane model (render only)."""
import sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import kit, scenery as S, aplane
from kit import Shot
from scipy.spatial.transform import Rotation as Rot
plane = aplane.AeroPlane('ap_red')
sh = kit.Short('aero_check', 'day', hfov=0.7, scene='', ground_xml=S.ground(S.make_tex('lake.png'), size=400, uv=20))
P0 = np.array([0, 0, 20.0])
def orb(az, el, r=3.2):
    def f(ts):
        n = len(ts); a, e = np.radians(az), np.radians(el)
        return np.tile(P0 + r * np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)]), (n, 1)), np.tile(P0, (n, 1))
    return f
views = [(200, 15), (90, 5), (160, -25), (270, -40), (20, 30), (135, 60)]
for az, el in views: sh.add(Shot([(0, 0.1, 1)], orb(az, el), name=f'v{az}'))
ts = sh.all_ts(); n = len(ts)
d = {'ail': np.full(n, 10.0), 'elev': np.full(n, 10.0), 'rud': np.full(n, 12.0)}
ents = plane.entries('p0', np.tile(P0, (n, 1)), Rot.from_quat(np.tile([0, 0, 0, 1.0], (n, 1))), d, np.zeros(n))
sh.render(plane.models('p0'), ents)
def draw(i, sh): return sh.base(i, haze=0.2)
kit.contact(sh, draw, [sh.starts()[k] + 1 for k in range(len(views))])
