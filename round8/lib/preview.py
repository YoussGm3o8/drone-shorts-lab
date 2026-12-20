"""Stills of a visual model for checking looks: python lib/preview.py <kind> <style> [out.png]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.spatial.transform import Rotation as Rot
import render as R, looks, sim

def still(models, poses, cams, name='preview', scene='', hfov=0.9, ground=None, sun=None, ambient=None):
    """poses: dict name -> (pos, quat wxyz); cams: list of (cam_pos, target). One frame per camera."""
    n = len(cams)
    ents = {k: (np.repeat(np.atleast_2d(p), n, 0), np.repeat(np.atleast_2d(q), n, 0)) for k, (p, q) in poses.items()}
    ents['cam'] = (np.array([c for c, _ in cams], float), np.array([R.look_at(c, t) for c, t in cams]))
    w = R.render_world(scene, models, cam_hfov=hfov, ground=ground, sun=sun)
    if ambient: w = w.replace('<ambient>0.55 0.58 0.62 1</ambient>', f'<ambient>{ambient}</ambient>')
    return R.render(name, w, ents, n, lead=0.4)

if __name__ == '__main__':
    kind, style = sys.argv[1], sys.argv[2]
    mr = looks.Multirotor(kind, style, legs='legs' in sys.argv)
    ms = mr.models('d0')
    ts = np.zeros(1); z = 1.2
    P = np.array([[0, 0, z]]); Rb = Rot.from_euler('ZYX', [[0.4, 0, 0]])
    e = mr.entries(None, None, 'd0', ts, spinning=[('stopped' not in sys.argv)], base=(P, Rb))
    poses = {k: (v[0][0], v[1][0]) for k, v in e.items()}
    L = mr.L * 4.2
    cams = [((L * 1.2, -L * 0.9, z + L * 0.55), (0, 0, z)), ((L * 1.4, L * 0.25, z + L * 0.15), (0, 0, z)), ((-L * 0.8, -L * 1.1, z + L * 1.0), (0, 0, z))]
    fr = still(ms, poses, [c for c in cams for _ in range(3)], name=f'prev_{kind}_{style}', hfov=0.55)[1::3]
    from PIL import Image
    ims = [Image.open(f).convert('RGB').crop((0, 420, 1080, 1500)).resize((540, 540)) for f in fr]
    out = Image.new('RGB', (540 * len(ims), 540)); [out.paste(im, (540 * i, 0)) for i, im in enumerate(ims)]
    out.save(sys.argv[3] if len(sys.argv) > 3 and sys.argv[3].endswith('.png') else f'/tmp/prev_{kind}_{style}.png'); print('ok')
