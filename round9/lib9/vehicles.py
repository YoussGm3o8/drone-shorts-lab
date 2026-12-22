"""Render rigs for the round 9 vehicles, sized from their SITL models. Body frame FLU (x forward, y left, z up),
origin at the c.g. Each builder returns a saved rig.Rig; part names are what the shorts animate."""
import math
import numpy as np
import trimesh
from trimesh import creation as C
from sim import mat
from qplane import loft
from aplane import part
from rig import Rig, box, cyl, sphere, ellipsoid, disc, torus, xf, blade, _rx, _ry, _rz

WHITE = (0.95, 0.95, 0.96); DARK = (0.08, 0.085, 0.10); ORANGE = (1.0, 0.38, 0.05); STEEL = (0.62, 0.64, 0.68)
def M(col, r=0.4, m=0.0, s=0.5): return mat(col, rough=r, metal=m, spec=s)
def blur(col=(0.12, 0.12, 0.13), tr=0.62): return (col, tr)

def heli():
    """SITL 'heli': a ~1.5 m class trad heli (SIM_Helicopter), 2-blade main rotor, tail rotor on a boom."""
    r = Rig('heli', dict(body=M((0.86, 0.10, 0.10), 0.25, 0.1, 0.8), white=M(WHITE, 0.3), dark=M(DARK, 0.5, 0.3), glass=M((0.03, 0.04, 0.06), 0.05, 0.3, 1.0),
                         steel=M(STEEL, 0.35, 0.8), blade=M((0.12, 0.12, 0.13), 0.4), tip=M(ORANGE, 0.4), blur=blur((0.1, 0.1, 0.11), 0.7)))
    xs = np.array([0.55, 0.52, 0.45, 0.32, 0.15, -0.05, -0.20, -0.28]); hw = np.array([0.0, 0.06, 0.09, 0.11, 0.115, 0.10, 0.07, 0.04])
    hh = np.array([0.0, 0.07, 0.11, 0.14, 0.15, 0.13, 0.09, 0.05]); zc = np.array([-0.02, -0.02, -0.01, 0.0, 0.01, 0.02, 0.04, 0.06])
    body = [loft(xs, hw, hh, zc)]
    glass = [loft(np.array([0.54, 0.50, 0.42, 0.30, 0.22]), np.array([0.0, 0.055, 0.085, 0.09, 0.0]), np.array([0.0, 0.05, 0.08, 0.07, 0.0]), np.array([0.01, 0.02, 0.04, 0.07, 0.09]))]
    boom = [cyl((-0.25, 0, 0.07), (-1.05, 0, 0.10), 0.022, 16)]
    fin = [part([(z, -1.02 - 0.10 * z / 0.22, 0.16 - 0.04 * z / 0.22, 0.02) for z in np.linspace(-0.08, 0.22, 4)], 0, 1, 0.1, vertical=True)]
    stab = [part([(y, -0.86, 0.10, 0.09) for y in np.linspace(-0.14, 0.14, 3)], 0, 1, 0.1)]
    skid = []
    for s in (-1, 1):
        skid += [cyl((0.30, s * 0.16, -0.24), (-0.30, s * 0.16, -0.24), 0.010, 12), cyl((0.30, s * 0.16, -0.24), (0.36, s * 0.16, -0.20), 0.010, 12),
                 cyl((0.15, s * 0.07, -0.12), (0.15, s * 0.16, -0.24), 0.008, 10), cyl((-0.15, s * 0.07, -0.10), (-0.15, s * 0.16, -0.24), 0.008, 10)]
    mast = [cyl((0, 0, 0.12), (0, 0, 0.24), 0.012, 12)]
    r.add('base', dict(body=body + stab, white=fin, glass=glass, steel=boom + skid + mast))
    R = 0.78
    rot = [xf(blade(0.06, R, 0.055, 0.05, 0.006), _rz(a)[:3, :3]) for a in (0, math.pi)]
    tips = [xf(blade(R - 0.08, R, 0.0505, 0.05, 0.0065), _rz(a)[:3, :3]) for a in (0, math.pi)]
    hub = [disc(0.035, 0.03, (0, 0, 0)), box(0.12, 0.02, 0.02)]
    r.add('rotor', dict(blade=rot, tip=tips, dark=hub), pivot=(0, 0, 0.25), axis=(0, 0, 1))
    for m_ in rot + tips + hub: m_.apply_translation([0, 0, 0.25])
    r.add('rdisc', dict(blur=[disc(R, 0.004, (0, 0, 0.25), sec=72)]), pivot=(0, 0, 0.25), axis=(0, 0, 1), cast=False)
    tr = [xf(blade(0.01, 0.15, 0.03, 0.025, 0.004), _rx(math.pi / 2)[:3, :3] @ _rz(a)[:3, :3] @ np.eye(3)) for a in (0, math.pi)]
    trm = [trimesh.util.concatenate(tr)]; trm[0].apply_transform(_rx(-math.pi / 2)); trm[0].apply_transform(_rz(0))
    # tail rotor disc spins about body y, on the left of the fin
    tb = [blade(0.01, 0.15, 0.03, 0.025, 0.004), xf(blade(0.01, 0.15, 0.03, 0.025, 0.004), _rz(math.pi)[:3, :3])]
    tb = [xf(b, _rx(math.pi / 2)[:3, :3], (-1.08, 0.05, 0.12)) for b in tb]
    r.add('trotor', dict(blade=tb), pivot=(-1.08, 0.05, 0.12), axis=(0, 1, 0))
    return r.save()

def sailboat():
    """SITL 'sailboat' (SIM_Sailboat, 1 m^2 sail): a 1.4 m model yacht. Boom/sail turn on the mast, rudder at the stern."""
    r = Rig('sailboat', dict(hull=M((0.96, 0.96, 0.95), 0.2, 0.0, 0.9), stripe=M((0.05, 0.2, 0.55), 0.3), deck=M((0.75, 0.6, 0.42), 0.6),
                             dark=M(DARK, 0.5, 0.4), sail=M((0.97, 0.96, 0.92), 0.7), sailc=M(ORANGE, 0.6), steel=M(STEEL, 0.3, 0.8)))
    xs = np.array([0.72, 0.68, 0.55, 0.30, 0.0, -0.30, -0.55, -0.68]); hw = np.array([0.0, 0.05, 0.11, 0.17, 0.19, 0.18, 0.15, 0.12])
    hh = np.array([0.0, 0.06, 0.08, 0.09, 0.095, 0.09, 0.07, 0.05]); zc = np.array([0.05, 0.04, 0.03, 0.02, 0.02, 0.025, 0.03, 0.04])
    hull = loft(xs, hw, hh, zc)
    keel = [part([(z, 0.06 + 0.03 * z / 0.4, 0.12, 0.0) for z in np.linspace(-0.45, -0.05, 3)], 0, 1, 0.12, vertical=True),
            ellipsoid(0.16, 0.035, 0.035, (0.02, 0, -0.47))]
    deck = [box(1.15, 0.30, 0.01, -0.02, 0, 0.115)]
    stripe = [box(1.2, 0.395, 0.012, -0.02, 0, 0.085)]
    mast = [cyl((0.18, 0, 0.1), (0.18, 0, 2.05), 0.011, 12), cyl((0.70, 0, 0.11), (0.18, 0, 1.85), 0.002, 6),
            cyl((0.18, 0.17, 0.11), (0.18, 0, 1.85), 0.0015, 6), cyl((0.18, -0.17, 0.11), (0.18, 0, 1.85), 0.0015, 6)]
    jib = trimesh.Trimesh([[0.68, 0, 0.14], [0.21, 0, 1.75], [0.24, -0.04, 0.16]], [[0, 1, 2], [0, 2, 1]])
    r.add('base', dict(hull=[hull], stripe=stripe, deck=deck, dark=keel, steel=mast, sail=[jib]))
    # mainsail: luff on the mast from 0.16 to 1.98 m, foot along the boom (0.62 m), slight roach
    pts = [[0, 0, 0.16], [0, 0, 1.98], [-0.12, 0, 1.6], [-0.34, 0, 1.0], [-0.60, 0, 0.18]]
    V = np.array(pts); F = [[0, 1, 2], [0, 2, 3], [0, 3, 4]]
    sail = trimesh.Trimesh(V, F + [[a, c, b] for a, b, c in F]); sail.apply_translation([0.18, 0, 0])
    boom = [cyl((0.18, 0, 0.16), (-0.44, 0, 0.16), 0.009, 10)]
    num = [box(0.12, 0.004, 0.12, -0.05, 0, 1.35)]
    r.add('sail', dict(sail=[sail], steel=boom, sailc=num), pivot=(0.18, 0, 0.16), axis=(0, 0, 1))
    rud = [part([(z, -0.66, 0.09, 0.0) for z in np.linspace(-0.22, 0.0, 3)], 0, 1, 0.1, vertical=True)]
    r.add('rudder', dict(dark=rud), pivot=(-0.64, 0, 0), axis=(0, 0, 1))
    return r.save()

def blimp():
    """SITL 'Blimp' (Michelle Rossouw): a 0.5 m round envelope with four flapping fins (back, front, right, left)."""
    r = Rig('blimp', dict(env=M((0.93, 0.94, 0.97), 0.15, 0.0, 1.0), band=M((0.10, 0.65, 0.75), 0.3), dark=M(DARK, 0.5, 0.3),
                          fin=((0.95, 0.5, 0.1), 0.25), led=M((0.2, 1.0, 0.6), 0.2, 0, 1.0)))
    env = ellipsoid(0.30, 0.25, 0.24, sub=4)
    band = [torus(0.251, 0.006, (0, 0, 0)), torus(0.252, 0.006, (0, 0, 0), axis='x')]
    gond = [box(0.09, 0.06, 0.04, 0, 0, -0.26), cyl((0, 0, -0.24), (0, 0, -0.235), 0.02)]
    r.add('base', dict(env=[env], band=band, dark=gond, led=[sphere(0.008, (0.045, 0, -0.26))]))
    def paddle(L=0.16, w=0.10):
        V = np.array([[0, -0.01, 0], [0, 0.01, 0], [-L, w / 2, 0], [-L * 1.08, 0, 0], [-L, -w / 2, 0]]); F = [[0, 1, 2], [0, 2, 3], [0, 3, 4]]
        return trimesh.Trimesh(V, F + [[a, c, b] for a, b, c in F])
    # fin 0 back (wags about z), 1 front (wags about z, points forward), 2 right / 3 left (flap about x)
    r.add('fin0', dict(fin=[xf(paddle(), None, (-0.30, 0, -0.10))], dark=[cyl((-0.30, 0, -0.13), (-0.30, 0, -0.07), 0.006)]), pivot=(-0.30, 0, -0.10), axis=(0, 0, 1))
    r.add('fin1', dict(fin=[xf(paddle(), _rz(math.pi)[:3, :3], (0.30, 0, -0.10))], dark=[cyl((0.30, 0, -0.13), (0.30, 0, -0.07), 0.006)]), pivot=(0.30, 0, -0.10), axis=(0, 0, 1))
    r.add('fin2', dict(fin=[xf(paddle(), _rz(math.pi / 2)[:3, :3], (0, -0.26, -0.10))], dark=[cyl((0, -0.26, -0.13), (0, -0.26, -0.07), 0.006)]), pivot=(0, -0.26, -0.10), axis=(1, 0, 0))
    r.add('fin3', dict(fin=[xf(paddle(), _rz(-math.pi / 2)[:3, :3], (0, 0.26, -0.10))], dark=[cyl((0, 0.26, -0.13), (0, 0.26, -0.07), 0.006)]), pivot=(0, 0.26, -0.10), axis=(1, 0, 0))
    return r.save()

def balancebot():
    """SITL 'balancebot' (Ebin, GSoC 2018): 3 kg pendulum, c.g. 0.10 m above the axle, 0.05 m wheels, 0.15 m track."""
    r = Rig('balancebot', dict(body=M((0.12, 0.13, 0.15), 0.35, 0.3, 0.6), panel=M((1.0, 0.78, 0.1), 0.35), tire=M((0.05, 0.05, 0.05), 0.85),
                               rim=M((0.8, 0.82, 0.85), 0.3, 0.9), eye=M((0.3, 0.9, 1.0), 0.1, 0, 1.0), pcb=M((0.05, 0.35, 0.15), 0.5)))
    # origin at the axle (the sim's pendulum pivot); body up to 0.24 m (commented height in SIM_BalanceBot)
    r.add('base', dict(body=[box(0.06, 0.12, 0.25, 0, 0, 0.135), box(0.07, 0.13, 0.012, 0, 0, 0.26)],
                       panel=[box(0.002, 0.10, 0.12, 0.031, 0, 0.17)], eye=[sphere(0.009, (0.034, 0.025, 0.215)), sphere(0.009, (0.034, -0.025, 0.215))],
                       pcb=[box(0.05, 0.10, 0.004, 0, 0, 0.27)]))
    for nm, y in (('wl', 0.075), ('wr', -0.075)):
        tire = torus(0.040, 0.011, (0, y, 0), axis='y'); rim = disc(0.034, 0.016, (0, y, 0), axis='y', sec=32)
        spokes = [xf(box(0.06, 0.018, 0.006), _ry(a)[:3, :3], (0, y + np.sign(y) * 0.009, 0)) for a in (0, math.pi / 3, 2 * math.pi / 3)]
        r.add(nm, dict(tire=[tire], rim=[rim], body=spokes), pivot=(0, y, 0), axis=(0, 1, 0))
    return r.save()

def tailsitter():
    """SITL 'quadplane-copter_tailsitter': flying wing with four motors and no control surfaces. Drawn as a 1.1 m wing,
    motors above and below the wing at +-0.32 m span. Body frame is the plane's (x out of the nose)."""
    r = Rig('tailsitter', dict(wing=M((0.93, 0.93, 0.95), 0.3, 0.0, 0.7), accent=M((0.10, 0.55, 0.95), 0.35), dark=M(DARK, 0.45, 0.4),
                               motor=M((0.75, 0.2, 0.1), 0.3, 0.7), blur=blur(), blade=M((0.1, 0.1, 0.11), 0.4)))
    b2 = 0.55
    wing = part([(y, 0.10 - 0.18 * abs(y) / b2, 0.34 - 0.14 * abs(y) / b2, 0.0) for y in np.linspace(-b2, b2, 9)], 0, 1, 0.13)
    fins = [part([(z, -0.18 - 0.08 * z / 0.12, 0.14, 0.0) for z in np.linspace(0, 0.12, 3)], 0, 1, 0.08, vertical=True)]
    f2 = [xf(f, None, (0, s * b2 * 0.98, 0)) for f in fins for s in (-1, 1)]
    pod = loft(np.array([0.16, 0.13, 0.05, -0.08, -0.16]), np.array([0.0, 0.03, 0.045, 0.04, 0.0]), np.array([0.0, 0.03, 0.04, 0.035, 0.0]), np.zeros(5))
    mots = []; pods = []
    for sy in (-1, 1):
        for sz in (-1, 1):
            y = sy * 0.32; z = sz * 0.15
            pods.append(cyl((0.04, y, 0), (0.04, y, z), 0.008))
            mots.append(cyl((0.06, y, z), (0.12, y, z), 0.016, 18))
    r.add('base', dict(wing=[wing], accent=f2 + [pod], dark=pods, motor=mots))
    for k, (sy, sz) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
        c = (0.125, sy * 0.32, sz * 0.15)
        r.add(f'disc{k}', dict(blur=[disc(0.11, 0.003, c, axis='x', sec=48)]), pivot=c, axis=(1, 0, 0), cast=False)
    return r.save()

def rov():
    """SITL 'vectored' sub: a BlueROV2-style frame (0.46 x 0.34 x 0.25 m), 4 vectored + 2 vertical thrusters, sonar under."""
    r = Rig('rov', dict(frame=M((0.07, 0.07, 0.08), 0.5, 0.2), foam=M((0.1, 0.35, 0.95), 0.6), tube=M((0.75, 0.78, 0.8), 0.15, 0.2, 0.9),
                        thr=M((0.12, 0.12, 0.13), 0.4, 0.5), lamp=M((1.0, 0.95, 0.8), 0.1, 0, 1.0), sonar=M(ORANGE, 0.4), tether=M((1.0, 0.85, 0.1), 0.6)))
    frame = [box(0.46, 0.012, 0.22, 0, s * 0.17, 0) for s in (-1, 1)]
    foam = [box(0.42, 0.13, 0.06, 0, s * 0.10, 0.10) for s in (-1, 1)]
    tube = [cyl((0.20, 0, 0), (-0.18, 0, 0), 0.05, 24)]
    dome = [sphere(0.05, (0.20, 0, 0))]
    thr = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            thr.append(torus(0.045, 0.012, (sx * 0.17, sy * 0.11, -0.04), axis='z'))
    thr += [torus(0.045, 0.012, (0, s * 0.21, 0.06), axis='z') for s in (-1, 1)]
    lamps = [disc(0.02, 0.01, (0.23, s * 0.12, -0.06), axis='x') for s in (-1, 1)]
    son = [disc(0.03, 0.04, (0.0, 0, -0.12))]
    r.add('base', dict(frame=frame, foam=foam, tube=tube, thr=thr, lamp=lamps, sonar=son, foam_=[]) if False else dict(frame=frame, foam=foam, tube=tube + dome, thr=thr, lamp=lamps, sonar=son))
    return r.save()

def rover(tag='rover', col=(0.95, 0.75, 0.05), led=(0.2, 0.9, 1.0)):
    """SITL 'rover': a small 4-wheel ground robot, wheels spin with speed."""
    r = Rig(tag, dict(body=M(col, 0.35, 0.1, 0.7), dark=M(DARK, 0.5, 0.3), tire=M((0.05, 0.05, 0.05), 0.85),
                          rim=M((0.7, 0.72, 0.75), 0.3, 0.9), lidar=M((0.2, 0.2, 0.22), 0.2, 0.6, 0.9), led=M(led, 0.1, 0, 1.0)))
    r.add('base', dict(body=[box(0.50, 0.30, 0.10, 0, 0, 0.12), box(0.22, 0.22, 0.05, -0.05, 0, 0.195)], dark=[box(0.52, 0.32, 0.02, 0, 0, 0.075)],
                       lidar=[disc(0.045, 0.05, (0.12, 0, 0.21))], led=[box(0.01, 0.20, 0.012, 0.25, 0, 0.13)]))
    for k, (x, y) in enumerate(((0.17, 0.18), (0.17, -0.18), (-0.17, 0.18), (-0.17, -0.18))):
        r.add(f'w{k}', dict(tire=[torus(0.055, 0.025, (x, y, 0.08), axis='y')], rim=[disc(0.045, 0.04, (x, y, 0.08), axis='y', sec=24)],
                             dark=[box(0.07, 0.042, 0.012, x, y, 0.08)]), pivot=(x, y, 0.08), axis=(0, 1, 0))
    return r.save()

def sprayer():
    """SITL 'quad' carrying AC_Sprayer: drawn as a ~1.4 m agricultural quad (PLUS frame, as SITL flies it) with a tank and a 1.6 m spray boom.
    The SITL quad's physics are generic; the look is a stand-in, labelled on screen."""
    r = Rig('sprayer', dict(body=M((0.92, 0.93, 0.95), 0.3, 0.0, 0.7), green=M((0.18, 0.62, 0.22), 0.35), dark=M(DARK, 0.45, 0.4),
                            tank=((0.85, 0.9, 0.95), 0.35), liquid=M((0.25, 0.75, 0.95), 0.2, 0, 0.9), motor=M((0.2, 0.2, 0.22), 0.3, 0.8),
                            blade=M((0.1, 0.1, 0.11), 0.4), blur=blur((0.1, 0.1, 0.11), 0.72), nozzle=M(ORANGE, 0.35), steel=M(STEEL, 0.35, 0.8)))
    A = 0.70                                                        # motor distance from centre
    body = [ellipsoid(0.24, 0.20, 0.08, (0, 0, 0.05), sub=3)]
    green = [box(0.30, 0.22, 0.012, 0, 0, 0.12), box(0.06, 0.24, 0.03, 0.22, 0, 0.04)]
    arms = []; motors = []
    for k, a in enumerate((0, 90, 180, 270)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        arms += [cyl((0.15 * c, 0.15 * s, 0.05), (A * c, A * s, 0.05), 0.022, 14)]
        motors += [disc(0.045, 0.06, (A * c, A * s, 0.09)), disc(0.035, 0.04, (A * c, A * s, -0.0))]
    tank = [disc(0.15, 0.20, (0, 0, -0.10), sec=32)]
    liquid = [disc(0.145, 0.12, (0, 0, -0.14), sec=32)]
    legs = []
    for sy in (-1, 1):
        legs += [cyl((0.10, sy * 0.15, -0.02), (0.14, sy * 0.30, -0.42), 0.012, 10), cyl((-0.10, sy * 0.15, -0.02), (-0.14, sy * 0.30, -0.42), 0.012, 10),
                 cyl((0.30, sy * 0.30, -0.42), (-0.30, sy * 0.30, -0.42), 0.014, 10)]
    boom = [cyl((0.05, -0.80, -0.26), (0.05, 0.80, -0.26), 0.012, 10), cyl((0.05, 0, -0.20), (0.05, 0, -0.26), 0.012, 8)]
    noz = [cyl((0.05, y, -0.27), (0.05, y, -0.31), 0.012, 8) for y in np.linspace(-0.78, 0.78, 7)]
    r.add('base', dict(body=body, green=green, dark=arms, motor=motors, tank=tank, liquid=liquid, steel=legs + boom, nozzle=noz))
    for k, a in enumerate((0, 90, 180, 270)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); P = (A * c, A * s, 0.13)
        bl = [xf(blade(0.03, 0.36, 0.06, 0.035, 0.006, 0.25), _rz(b)[:3, :3], P) for b in (0, math.pi)]
        r.add(f'p{k}', dict(blade=bl, motor=[disc(0.02, 0.03, P)]), pivot=P, axis=(0, 0, 1))
        r.add(f'd{k}', dict(blur=[disc(0.37, 0.004, P, sec=48)]), pivot=P, axis=(0, 0, 1), cast=False)
    return r.save()

BUILDERS = dict(heli=heli, sailboat=sailboat, blimp=blimp, balancebot=balancebot, tailsitter=tailsitter, rov=rov, rover=rover, sprayer=sprayer)

def E(col, emis, spec=0.3):
    """an always-lit material (lamps): the three.js page reads <emissive>; Gazebo does too."""
    c = ' '.join(f'{x:.3f}' for x in col); e = ' '.join(f'{x:.3f}' for x in emis)
    return f'<material><ambient>{c} 1</ambient><diffuse>{c} 1</diffuse><specular>{spec} {spec} {spec} 1</specular><emissive>{e} 1</emissive></material>'

def heli_toy():
    """Same size as SITL 'heli' (0.78 m blades, hub 0.25 m over the c.g.), drawn as a chunky toy: big bubble canopy,
    tapered boom with stripes, upturned skids, a rotor head whose two blades are separate parts so the shorts can
    show the real blade pitch (SIM_Helicopter: pitch_deg = 50 * mean(swash 0..1) - 25)."""
    RED_ = (0.93, 0.16, 0.12); YEL_ = (1.0, 0.78, 0.10); BLU = (0.10, 0.36, 0.70)
    r = Rig('heli_toy', dict(body=M(RED_, 0.25, 0.0, 0.8), white=M(WHITE, 0.3, 0.0, 0.6), yel=M(YEL_, 0.3, 0.0, 0.6), glass=M(BLU, 0.05, 0.0, 1.0),
                             dark=M((0.18, 0.19, 0.22), 0.5, 0.2), steel=M((0.78, 0.80, 0.84), 0.3, 0.6, 0.7), blade=M((0.97, 0.97, 0.98), 0.35, 0.0, 0.6),
                             tip=M(ORANGE, 0.35), disc1=((0.86, 0.90, 0.97), 0.84), disc2=((0.86, 0.90, 0.97), 0.66),
                             lamp=E((1.0, 0.95, 0.75), (1.0, 0.9, 0.6)), beacon=E((1.0, 0.2, 0.2), (0.9, 0.1, 0.1))))
    xs = np.array([0.60, 0.57, 0.50, 0.38, 0.20, 0.0, -0.16, -0.26]); hw = np.array([0.0, 0.07, 0.115, 0.145, 0.155, 0.14, 0.10, 0.055])
    hh = np.array([0.0, 0.08, 0.13, 0.17, 0.185, 0.17, 0.12, 0.065]); zc = np.array([-0.03, -0.03, -0.02, -0.01, 0.0, 0.015, 0.035, 0.06])
    body = [loft(xs, hw, hh, zc, n=36)]
    glass = [ellipsoid(0.20, 0.118, 0.135, (0.37, 0, 0.045), sub=4)]
    hump = [ellipsoid(0.17, 0.085, 0.07, (-0.02, 0, 0.165), sub=3)]
    bxs = np.array([-0.18, -0.45, -0.75, -1.02, -1.08]); br = np.array([0.055, 0.044, 0.034, 0.026, 0.02])
    boom = [loft(bxs, br, br, np.array([0.06, 0.07, 0.085, 0.10, 0.105]), n=24)]
    rings = [torus(0.047, 0.009, (-0.42, 0, 0.069), axis='x'), torus(0.040, 0.008, (-0.62, 0, 0.078), axis='x'), torus(0.031, 0.007, (-0.86, 0, 0.09), axis='x')]
    fin = [part([(z, -1.00 - 0.13 * (z + 0.1) / 0.38, 0.22 - 0.09 * (z + 0.1) / 0.38, 0.0) for z in np.linspace(-0.10, 0.28, 5)], 0, 1, 0.12, vertical=True)]
    fintip = [ellipsoid(0.072, 0.02, 0.026, (-1.065, 0, 0.29))]   # caps the fin's top edge (x -1.13..-1.00 at z 0.28)
    stab = [part([(y, -0.84, 0.11, 0.095) for y in np.linspace(-0.17, 0.17, 3)], 0, 1, 0.12)]
    stabtips = [ellipsoid(0.06, 0.02, 0.016, (-0.79, s * 0.175, 0.095)) for s in (-1, 1)]
    skid = []; struts = []
    for s in (-1, 1):
        y = s * 0.19; skid.append(cyl((-0.32, y, -0.25), (0.28, y, -0.25), 0.016, 14))
        pts = [(0.28 + 0.12 * math.sin(a), y, -0.25 + 0.12 * (1 - math.cos(a))) for a in np.linspace(0, math.radians(80), 6)]
        skid += [cyl(pts[k], pts[k + 1], 0.016, 14) for k in range(5)] + [sphere(0.016, (-0.32, y, -0.25), 2)]
        struts += [cyl((0.16, s * 0.08, -0.13), (0.17, y, -0.25), 0.012, 10), cyl((-0.14, s * 0.07, -0.10), (-0.16, y, -0.25), 0.012, 10)]
    mast = [cyl((0, 0, 0.18), (0, 0, 0.25), 0.014, 14)]
    swash = [disc(0.055, 0.014, (0, 0, 0.205)), disc(0.035, 0.02, (0, 0, 0.19))]
    lamp = [sphere(0.026, (0.52, 0, -0.10), 2)]; beacon = [sphere(0.018, (-0.08, 0, 0.235), 2)]
    r.add('base', dict(body=body + fin, white=boom + stab, yel=rings + stabtips, glass=glass, steel=skid + mast + swash,
                       dark=struts + hump, lamp=lamp, beacon=beacon))
    HZ = 0.25; R = 0.78
    hub = [disc(0.042, 0.04, (0, 0, HZ)), box(0.15, 0.04, 0.034, 0, 0, HZ), cyl((0.06, 0.03, HZ - 0.03), (0.06, 0.03, HZ - 0.07), 0.005, 6), cyl((-0.06, -0.03, HZ - 0.03), (-0.06, -0.03, HZ - 0.07), 0.005, 6)]
    cap = [sphere(0.03, (0, 0, HZ + 0.025), 2)]
    r.add('rotor', dict(dark=hub, yel=cap), pivot=(0, 0, HZ), axis=(0, 0, 1))
    for nm, a in (('bladeA', 0.0), ('bladeB', 0.0)):
        bl = xf(blade(0.075, R - 0.11, 0.064, 0.056, 0.010), _rz(a)[:3, :3], (0, 0, HZ)); tp = xf(blade(R - 0.11, R, 0.056, 0.052, 0.0105), _rz(a)[:3, :3], (0, 0, HZ))
        r.add(nm, dict(blade=[bl], tip=[tp]), pivot=(0, 0, HZ), axis=(0, 0, 1))
    r.add('disc1', dict(disc1=[disc(R, 0.004, (0, 0, HZ), sec=72)]), pivot=(0, 0, HZ), cast=False)
    r.add('disc2', dict(disc2=[disc(R, 0.004, (0, 0, HZ + 0.003), sec=72)]), pivot=(0, 0, HZ), cast=False)
    TP = (-1.12, 0.055, 0.13)
    tb = [blade(0.012, 0.16, 0.034, 0.028, 0.006), xf(blade(0.012, 0.16, 0.034, 0.028, 0.006), _rz(math.pi)[:3, :3])]
    tb = [xf(b, _rx(math.pi / 2)[:3, :3], TP) for b in tb]
    r.add('trotor', dict(blade=tb, yel=[disc(0.022, 0.03, TP, axis='y')]), pivot=TP, axis=(0, 1, 0))
    return r.save()

def apparent(true, speed, c0=14.0):
    """per-frame turn to draw, from the true per-frame turn (rad): exact while small, then compressed (log) so a fast
    rotor still reads as turning, slow motion still reads slower, and a spin-down still reads as slowing."""
    c = np.radians(c0) * np.sqrt(np.clip(speed, 0.05, 1.0)); t = np.maximum(true, 0)
    return np.where(t <= c, t, c * (1 + 0.5 * np.log(np.maximum(t, 1e-9) / c))), t / c

def heli_toy_entries(r, dst, P, Rb, ts, speed, rpm, pitch_deg):
    """poses for heli_toy. speed: sim seconds per screen second (slow motion < 1). Blade turn per frame comes from the
    logged rpm (see apparent); translucent discs stand in for motion blur when the true turn is large. Blade pitch
    comes from the logged swash servos."""
    from scipy.spatial.transform import Rotation as Rot
    n = len(ts); dt = np.asarray(speed, float) / 30.0; true = rpm / 60.0 * 2 * math.pi * dt
    speed = np.asarray(speed, float); d, ratio = apparent(true, speed); spin = np.cumsum(d)
    dt_, _ = apparent(true * 4.6, speed); tspin = np.cumsum(dt_)
    e = r.entries(dst, P, Rb, ang={'rotor': spin, 'trotor': tspin}, hide={'disc1': (ratio < 3.0) | (speed < 0.6), 'disc2': (ratio < 8.0) | (speed < 0.6)})   # slow motion: crisp blades, like a fast shutter
    hub = P + Rb.apply(np.broadcast_to([0, 0, 0.25], (n, 3)))
    for nm, off in (('bladeA', 0.0), ('bladeB', math.pi)):
        Rq = Rb * Rot.from_rotvec(np.c_[np.zeros(n), np.zeros(n), spin + off]) * Rot.from_rotvec(np.c_[np.radians(pitch_deg), np.zeros(n), np.zeros(n)])
        q = Rq.as_quat(); e[f'{dst}__{nm}'] = (hub, np.c_[q[:, 3], q[:, :3]])
    return e, spin, ratio

def heli_wii():
    """Second toy heli, built from signed distance fields so every join is a soft fillet (the first one was stacked
    primitives and looked it). Same size and part names as heli_toy, so heli_toy_entries drives it: hub 0.25 m over
    the c.g., 0.78 m blades as separate parts (real blade pitch), tail rotor about +y."""
    import sdfmesh as S
    RED_ = (0.95, 0.20, 0.16); YEL_ = (1.0, 0.80, 0.16); CREAM = (0.98, 0.96, 0.92); GLASS = (0.42, 0.74, 1.0)
    r = Rig('heli_wii', dict(body=M(RED_, 0.22, 0.0, 0.9), white=M(CREAM, 0.3, 0.0, 0.6), yel=M(YEL_, 0.28, 0.0, 0.7),
                             glass=M(GLASS, 0.04, 0.0, 1.0), frame=M((0.22, 0.24, 0.30), 0.35, 0.0, 0.6), dark=M((0.20, 0.21, 0.25), 0.45, 0.2),
                             steel=M((0.80, 0.82, 0.86), 0.25, 0.5, 0.8), blade=M((0.97, 0.97, 0.99), 0.3, 0.0, 0.7), tip=M((1.0, 0.45, 0.10), 0.3),
                             disc1=((0.86, 0.90, 0.97), 0.84), disc2=((0.86, 0.90, 0.97), 0.66),
                             lamp=E((1.0, 0.95, 0.75), (1.0, 0.9, 0.6)), beacon=E((1.0, 0.25, 0.2), (0.9, 0.12, 0.1))))
    CAB_C, CAB_R = (0.17, 0.0, 0.0), (0.40, 0.17, 0.19)
    FIN = [(-0.96, 0.10), (-1.08, 0.37), (-1.20, 0.38), (-1.17, 0.08), (-1.15, -0.07), (-1.07, -0.07)]
    STAB = [(-0.78, -0.03), (-0.85, -0.21), (-0.93, -0.21), (-0.93, 0.21), (-0.85, 0.21), (-0.78, 0.03)]
    def hull(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        d = S.ellipsoid(p, CAB_C, CAB_R)
        d = S.smin(d, S.ellipsoid(p, (-0.06, 0, 0.12), (0.25, 0.115, 0.095)), 0.06)          # engine fairing
        d = S.smin(d, S.round_cone(p, (-0.18, 0, 0.06), (-1.08, 0, 0.115), 0.078, 0.028), 0.08)
        d = S.smin(d, S.slab(S.poly2d(x, z, FIN), y, 0.018, 0.012), 0.045)
        d = S.smin(d, S.slab(S.poly2d(x, y, STAB), z - 0.10, 0.012, 0.010), 0.03)
        return d
    LO, HI = (-1.27, -0.27, -0.26), (0.63, 0.27, 0.43)
    red = S.mesh(hull, LO, HI, 0.0065)
    def decal(region, lift=0.0025):
        """paint as geometry: the hull blown up by a hair, cut by a region. Clean straight edges, no triangle jaggies."""
        return S.mesh(lambda p: np.maximum(hull(p) - lift, region(p)), LO, HI, 0.0065)
    X = lambda p: p[..., 0]; Y = lambda p: p[..., 1]; Z = lambda p: p[..., 2]
    cream = decal(lambda p: np.maximum(Z(p) + 0.045, -0.30 - X(p)))                                   # cream belly
    yel = decal(lambda p: np.minimum.reduce([np.maximum(X(p) + 0.95, 0.305 - Z(p)),                  # fin cap
                                             np.maximum(0.17 - np.abs(Y(p)), np.abs(Z(p) - 0.10) - 0.04),   # stab tips
                                             np.abs(X(p) + 0.50) - 0.022, np.abs(X(p) + 0.68) - 0.018,        # boom bands
                                             np.maximum(np.abs(Y(p)) - 0.012, np.maximum(-0.30 - X(p), X(p) + 0.05))]),  # spine stripe
                lift=0.004)
    CS = ((0.40, 0, 0.26), 0.33)   # windscreen: dips to the chin at the nose, stays high along the sides
    def canopy(p):
        d = S.ellipsoid(p, CAB_C, (CAB_R[0] + 0.005, CAB_R[1] + 0.005, CAB_R[2] + 0.005))
        return np.maximum(d, S.sphere(p, *CS))
    glass = S.mesh(canopy, (0.0, -0.2, -0.06), (0.6, 0.2, 0.23), 0.0045, smooth=2)
    def rim(p):
        d = S.ellipsoid(p, CAB_C, (CAB_R[0] + 0.009, CAB_R[1] + 0.009, CAB_R[2] + 0.009))
        return np.maximum(d, np.abs(S.sphere(p, *CS)) - 0.008)
    frame = S.mesh(rim, (0.0, -0.2, -0.06), (0.6, 0.2, 0.23), 0.0045, smooth=2)
    def skids(p):
        d = np.inf
        for s in (-1, 1):
            y = s * 0.20; pts = [(-0.32, y, -0.255), (0.24, y, -0.255)]
            pts += [(0.24 + 0.11 * np.sin(a), y, -0.255 + 0.11 * (1 - np.cos(a))) for a in np.linspace(0.3, 1.45, 4)]
            for a, b in zip(pts[:-1], pts[1:]): d = np.minimum(d, S.capsule(p, a, b, 0.017))
            d = np.minimum(d, S.capsule(p, (0.14, y, -0.255), (0.12, s * 0.085, -0.13), 0.013))
            d = np.minimum(d, S.capsule(p, (-0.17, y, -0.255), (-0.15, s * 0.075, -0.12), 0.013))
        return d
    steel = S.mesh(skids, (-0.37, -0.25, -0.30), (0.40, 0.25, -0.10), 0.004)
    def head(p):
        d = S.capsule(p, (0, 0, 0.17), (0, 0, 0.235), 0.02)
        d = np.minimum(d, S.round_box(p, (0, 0, 0.205), (0.05, 0.05, 0.012), 0.008))      # swashplate
        return d
    mast = S.mesh(head, (-0.07, -0.07, 0.15), (0.07, 0.07, 0.26), 0.003, faces=2500)
    lamp = [S.mesh(lambda p: S.ellipsoid(p, (0.50, 0, -0.115), (0.03, 0.045, 0.022)), (0.45, -0.06, -0.15), (0.55, 0.06, -0.08), 0.003, faces=800)]
    beacon = [S.mesh(lambda p: S.ellipsoid(p, (-0.10, 0, 0.215), (0.022, 0.022, 0.018)), (-0.14, -0.03, 0.18), (-0.06, 0.03, 0.25), 0.003, faces=600)]
    r.add('base', dict(body=[red], white=[cream], yel=[yel], glass=[glass], frame=[frame], steel=[steel], dark=[mast], lamp=lamp, beacon=beacon))
    HZ = 0.25; R = 0.78
    hub = S.mesh(lambda p: S.smin(S.round_box(p, (0, 0, HZ), (0.075, 0.026, 0.02), 0.012), S.capsule(p, (0, 0, HZ - 0.02), (0, 0, HZ + 0.01), 0.03), 0.02),
                 (-0.1, -0.05, HZ - 0.06), (0.1, 0.05, HZ + 0.05), 0.003)
    cap = S.mesh(lambda p: S.ellipsoid(p, (0, 0, HZ + 0.03), (0.032, 0.032, 0.026)), (-0.04, -0.04, HZ), (0.04, 0.04, HZ + 0.06), 0.003, faces=800)
    r.add('rotor', dict(dark=[hub], yel=[cap]), pivot=(0, 0, HZ), axis=(0, 0, 1))
    def paddle(p):    # along +x from the hub, rounded tip, slight taper and a thicker root grip
        x, y, z = p[..., 0], p[..., 1], p[..., 2] - HZ
        d2 = np.sqrt(np.maximum(x - (R - 0.035), 0) ** 2 + 0 * y) + 0
        d = S.slab(np.maximum(np.abs(y) - (0.036 - 0.006 * np.clip((x - 0.1) / (R - 0.1), 0, 1)), np.maximum(0.08 - x, x - R)), z, 0.0055, 0.004)
        d = np.maximum(d, np.hypot(np.maximum(x - (R - 0.036), 0), y) - 0.036)       # round the tip
        return np.minimum(d, S.round_box(p, (0.075, 0, HZ), (0.035, 0.02, 0.011), 0.008))
    bl = S.mesh(paddle, (0.03, -0.05, HZ - 0.02), (R + 0.01, 0.05, HZ + 0.02), 0.0025, smooth=3)
    b_white = bl; b_tip = S.mesh(lambda p: np.maximum(paddle(p) - 0.0012, (R - 0.12) - p[..., 0]), (R - 0.14, -0.05, HZ - 0.02), (R + 0.01, 0.05, HZ + 0.02), 0.0025, smooth=3)
    for nm in ('bladeA', 'bladeB'):
        r.add(nm, dict(blade=[b_white], tip=[b_tip]), pivot=(0, 0, HZ), axis=(0, 0, 1))
    r.add('disc1', dict(disc1=[disc(R, 0.004, (0, 0, HZ), sec=72)]), pivot=(0, 0, HZ), cast=False)
    r.add('disc2', dict(disc2=[disc(R, 0.004, (0, 0, HZ + 0.003), sec=72)]), pivot=(0, 0, HZ), cast=False)
    TP = np.array([-1.125, 0.045, 0.17])
    def trot(p):
        q = p - TP; x, y, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.capsule(q, (0, -0.03, 0), (0, 0.024, 0), 0.017)
        bl_ = S.slab(np.maximum(np.abs(x) - 0.019, np.abs(z) - 0.15), y - 0.012, 0.0055, 0.004)
        bl_ = np.maximum(bl_, np.hypot(x, np.maximum(np.abs(z) - 0.131, 0)) - 0.019)
        return S.smin(d, bl_, 0.008)
    lo_, hi_ = TP + (-0.04, -0.045, -0.17), TP + (0.04, 0.045, 0.17)
    tr = S.mesh(trot, lo_, hi_, 0.002, smooth=2)
    tr_t = S.mesh(lambda p: np.maximum(trot(p) - 0.0015, 0.105 - np.abs(p[..., 2] - TP[2])), lo_, hi_, 0.002, smooth=2)
    r.add('trotor', dict(blade=[tr], tip=[tr_t]), pivot=tuple(TP), axis=(0, 1, 0))
    return r.save()
