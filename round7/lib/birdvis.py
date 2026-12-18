"""Low-poly bird visuals for the render (body, neck, head, beak, two flapping wings).
The recorded physics body is a sphere of radius r; the visual is scaled to match it."""
import math
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from sim import mat, W
MESH = W/'assets/mesh'

KINDS = {   # body colour, wing colour, head colour, beak colour, flap Hz
    'sparrow': ((0.55, 0.40, 0.26), (0.42, 0.30, 0.20), (0.45, 0.33, 0.22), (0.25, 0.2, 0.15), 14.0),
    'pigeon':  ((0.58, 0.60, 0.66), (0.48, 0.50, 0.56), (0.38, 0.42, 0.50), (0.2, 0.2, 0.22), 7.0),
    'goose':   ((0.52, 0.45, 0.38), (0.42, 0.36, 0.30), (0.05, 0.05, 0.05), (0.08, 0.08, 0.08), 3.2),
}

def models(name, kind, r):
    body, wingc, head, beak, _ = KINDS[kind]
    L, Wd, Hh = 3.6 * r, 1.9 * r, 1.7 * r
    nl = 2.6 * r if kind == 'goose' else 0.6 * r; a = 0.55        # neck length, lean forward
    n0 = np.array([0.36 * L, 0, 0.12 * Hh]); n1 = n0 + nl * np.array([math.sin(a), 0, math.cos(a)])
    nc = (n0 + n1) / 2; hd = n1 + np.array([0.15 * r, 0, 0.1 * r])
    M = lambda f: f'{MESH}/{f}'
    dx = -(0.5 * L - 1.2 * r)   # visual body front lines up with the physics sphere front
    b = (f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>'
         f'<visual name="body"><pose>{dx} 0 0 0 0 0</pose><geometry><mesh><uri>{M("bird_body.obj")}</uri><scale>{L} {Wd} {Hh}</scale></mesh></geometry>{mat(body, rough=0.85)}</visual>'
         f'<visual name="tail"><pose>{dx-0.5*L} 0 {0.05*r} 0 -0.15 0</pose><geometry><mesh><uri>{M("bird_wing.obj")}</uri><scale>{0.9*r} {0.5*r} 1</scale></mesh></geometry>{mat(wingc)}</visual>'
         f'<visual name="tail2"><pose>{dx-0.5*L} 0 {0.05*r} 0 -0.15 0</pose><geometry><mesh><uri>{M("bird_wing.obj")}</uri><scale>{0.9*r} {-0.5*r} 1</scale></mesh></geometry>{mat(wingc)}</visual>'
         f'<visual name="neck"><pose>{dx+nc[0]} 0 {nc[2]} 0 {a} 0</pose><geometry><cylinder><radius>{0.3*r}</radius><length>{nl + 0.4*r}</length></cylinder></geometry>{mat(head)}</visual>'
         f'<visual name="head"><pose>{dx+hd[0]} 0 {hd[2]} 0 0 0</pose><geometry><ellipsoid><radii>{0.55*r} {0.38*r} {0.4*r}</radii></ellipsoid></geometry>{mat(head)}</visual>'
         f'<visual name="beak"><pose>{dx+hd[0] + 0.65*r} 0 {hd[2] - 0.05*r} 0 1.5708 0</pose><geometry><cylinder><radius>{0.12*r}</radius><length>{0.55*r}</length></cylinder></geometry>{mat(beak)}</visual>'
         f'<visual name="eyeL"><pose>{dx+hd[0] + 0.3*r} {0.3*r} {hd[2] + 0.12*r} 0 0 0</pose><geometry><sphere><radius>{0.07*r}</radius></sphere></geometry>{mat((0.02,0.02,0.02), rough=0.2, spec=0.8)}</visual>'
         f'<visual name="eyeR"><pose>{dx+hd[0] + 0.3*r} {-0.3*r} {hd[2] + 0.12*r} 0 0 0</pose><geometry><sphere><radius>{0.07*r}</radius></sphere></geometry>{mat((0.02,0.02,0.02), rough=0.2, spec=0.8)}</visual>')
    if kind == 'goose':
        b += (f'<visual name="chin"><pose>{dx+hd[0]} 0 {hd[2] - 0.1*r} 0 0 0</pose>'
              f'<geometry><ellipsoid><radii>{0.42*r} {0.4*r} {0.26*r}</radii></ellipsoid></geometry>{mat((0.95, 0.95, 0.93))}</visual>')
    b += '</link></model>'
    span = {'sparrow': 2.4, 'pigeon': 3.2, 'goose': 4.2}[kind] * r
    def wing(side):
        s = 1 if side == 'l' else -1
        return (f'<model name="{name}_w{side}"><static>false</static><link name="l"><gravity>false</gravity>'
                f'<visual name="w"><pose>{dx} 0 0 0 0 0</pose><geometry><mesh><uri>{M("bird_wing.obj")}</uri><scale>{1.3*r} {s*span} 1</scale></mesh></geometry>{mat(wingc, rough=0.9)}</visual>'
                f'</link></model>')
    return [b, wing('l'), wing('r')]

def entries(name, kind, r, P, Q, ts, t_hit, heading=0.0):
    """P, Q: recorded sphere pos and quat (wxyz) per frame. Before t_hit the bird faces `heading` and flaps;
    after it the sphere's own rotation is applied on top and the wings go limp."""
    hz = KINDS[kind][4]
    qh = Rot.from_euler('z', heading)
    body_q = []; wl = []; wr = []
    for i, t in enumerate(ts):
        q = Q[i]; rq = Rot.from_quat([q[1], q[2], q[3], q[0]]) * qh
        if t < t_hit:
            ang = 0.1 + 0.55 * math.sin(2 * math.pi * hz * t)
        else:
            dt = t - t_hit; ang = -0.6 + 0.5 * math.exp(-dt * 3) * math.sin(25 * dt)
        body_q.append(rq)
        wl.append(rq * Rot.from_euler('x', -ang)); wr.append(rq * Rot.from_euler('x', ang))
    def wxyz(rs): a = np.array([x.as_quat() for x in rs]); return a[:, [3, 0, 1, 2]]
    off = np.array([rq.apply([0.3 * r, 0, 0.35 * r]) for rq in body_q])
    return {name: (P, wxyz(body_q)), f'{name}_wl': (P + off, wxyz(wl)), f'{name}_wr': (P + off, wxyz(wr))}
